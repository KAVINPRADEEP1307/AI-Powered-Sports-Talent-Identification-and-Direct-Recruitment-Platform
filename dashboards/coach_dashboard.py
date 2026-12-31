"""Independent Coach Command Center Dashboard for NEXATHLETE AI."""

from __future__ import annotations

from typing import Dict

import pandas as pd
import streamlit as st

from components.cards import (
    render_kpi_card,
    render_page_header,
    render_source_badge,
    render_status_badge,
)
from components.charts import (
    athlete_radar_chart,
    performance_trend_chart,
    sport_distribution_chart,
    top_talent_bar_chart,
)
from database.db import (
    add_coach_feedback,
    get_all_assessments,
    get_coach_feedback_history,
    get_student_assessments,
    list_athletes,
    review_assessment,
)
from database.models import SPORTS
from modules.assessment import render_assessment_module
from modules.recruitment import build_comparison_dataframe, compute_sport_stats
from pages.profile import render_profile_page
from pages.reports import render_reports_page
from pages.settings import render_settings_page


def render_coach_dashboard(user: Dict, page: str) -> None:
    """Route strictly within the Coach role portal."""
    if user.get("role") != "coach":
        st.error("Unauthorized access: Coach portal requires a Coach account.")
        return

    coach_id = user["id"]

    if page == "My Profile":
        render_profile_page(user)
        return
    if page == "Reports":
        render_reports_page(user)
        return
    if page == "Settings":
        render_settings_page(user)
        return

    athletes = list_athletes()
    all_assessments = get_all_assessments()
    pending = [a for a in all_assessments if a["status"] == "pending"]
    active_athletes = [a for a in athletes if int(a.get("total_assessments") or 0) > 0]
    top_athletes = [a for a in athletes if float(a.get("latest_score") or 0) >= 82.0]

    # ------------------------------------------------------------------
    # DASHBOARD HOME (Command Center layout — distinct from Student/Recruiter)
    # ------------------------------------------------------------------
    if page == "Dashboard":
        render_page_header(
            f"Coach Command Center — {user['full_name']}",
            "Monitor squad readiness, approve pending assessment requests, prescribe drills, and surface elite talent.",
            badge_text=f"COACH PORTAL • {len(pending)} PENDING REVIEWS",
            badge_class="nex-badge-green",
        )

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("Total Athletes", str(len(athletes)), "Registered roster", accent="#00FF87")
        with k2:
            render_kpi_card("Pending Requests", str(len(pending)), "Awaiting your review", accent="#FFB800", sub_color="#FBBF24")
        with k3:
            render_kpi_card("Active Athletes", str(len(active_athletes)), "With logged assessments", accent="#00D4FF")
        with k4:
            render_kpi_card("Top Performers (≥82)", str(len(top_athletes)), "National / Elite track", accent="#818CF8", sub_color="#A5B4FC")

        # Priority Pending Review Strip + Recent Activity
        col_queue, col_rank = st.columns([1.25, 1], gap="medium")
        with col_queue:
            st.markdown("#### ⏳ Pending Assessment Queue")
            if pending:
                for item in pending[:4]:
                    st.markdown(
                        f"""
                        <div class="nex-card" style="padding:12px 15px;border-left:4px solid #FFB800;">
                            <div style="display:flex;justify-content:space-between;align-items:center;">
                                <strong>{item['student_name']} ({item['sport']})</strong>
                                {render_source_badge(item.get('source_label', 'Demo'), bool(item.get('is_demo')))}
                            </div>
                            <div style="color:#94A3B8;font-size:0.82rem;margin-top:4px;">
                                Score: <strong style="color:#00FF87;">{item['overall_score']:.1f}</strong> • Fitness: {item['fitness_score']:.1f} • {str(item['created_at'])[:16]}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    qa1, qa2 = st.columns(2)
                    if qa1.button("✅ Approve", key=f"dash_app_{item['id']}", use_container_width=True):
                        review_assessment(item["id"], coach_id, "approved", "Quick-approved from Coach Dashboard.")
                        st.success(f"Approved assessment #{item['id']}.")
                        st.rerun()
                    if qa2.button("❌ Reject", key=f"dash_rej_{item['id']}", use_container_width=True):
                        review_assessment(item["id"], coach_id, "rejected", "Please retake with clearer framing.")
                        st.warning(f"Rejected assessment #{item['id']}.")
                        st.rerun()
            else:
                st.success("All athlete assessment requests are reviewed! Zero pending items.")

        with col_rank:
            st.plotly_chart(top_talent_bar_chart(athletes, "Top-Performing Athletes Leaderboard"), use_container_width=True)

        c_left, c_right = st.columns([1.05, 1.15])
        with c_left:
            st.plotly_chart(sport_distribution_chart(compute_sport_stats(athletes), "Squad Distribution by Sport"), use_container_width=True)
        with c_right:
            st.markdown("#### Recent Athlete Activity Feed")
            if all_assessments:
                act_df = pd.DataFrame([
                    {
                        "Athlete": a["student_name"],
                        "Sport": a["sport"],
                        "Score": a["overall_score"],
                        "Status": a["status"].title(),
                        "Source": "Demo" if a.get("is_demo") else "AI",
                        "Date": str(a["created_at"])[:16],
                    }
                    for a in all_assessments[:8]
                ])
                st.dataframe(act_df, use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # ATHLETE MANAGEMENT
    # ------------------------------------------------------------------
    elif page == "Athlete Management":
        render_page_header(
            "Athlete Management",
            "Search registered athletes, filter by sport/age/location, and inspect individual profiles & assessment reports.",
            badge_text="ROSTER DIRECTORY",
            badge_class="nex-badge-green",
        )
        fc1, fc2, fc3, fc4 = st.columns([1.5, 1, 1, 1])
        search_q = fc1.text_input("Search by Name", placeholder="e.g., Aarav, Diya...")
        sport_f = fc2.selectbox("Sport", ["All"] + SPORTS, key="cm_sport")
        loc_f = fc3.text_input("Location", placeholder="e.g., Bengaluru")
        age_range = fc4.slider("Age Range", 12, 40, (14, 30), key="cm_age")

        filtered = list_athletes(
            search=search_q,
            sport=sport_f,
            location=loc_f,
            min_age=age_range[0],
            max_age=age_range[1],
        )
        st.caption(f"Showing **{len(filtered)}** athlete(s).")

        if not filtered:
            st.info("No athletes match these filter criteria.")
            return

        df_roster = build_comparison_dataframe(filtered)
        st.dataframe(df_roster[["Athlete", "Sport", "Age", "Location", "Overall Score", "Fitness", "Eligibility", "Source"]], use_container_width=True, hide_index=True)

        st.markdown("#### Open Individual Athlete Profile")
        sel_map = {f"{a['full_name']} • {a['selected_sport']} ({a['latest_score']:.1f})": a for a in filtered}
        chosen = sel_map[st.selectbox("Select Athlete", list(sel_map.keys()), key="cm_open_athlete")]
        ath_hist = get_student_assessments(chosen["user_id"])

        pc1, pc2 = st.columns([1, 1.35])
        with pc1:
            st.markdown(
                f"""
                <div class="nex-card">
                    <h3 style="margin:0;">{chosen['full_name']}</h3>
                    <div style="color:#00FF87;font-weight:600;margin-bottom:8px;">
                        {chosen['selected_sport']} • {chosen.get('position') or 'Athlete'} • {chosen.get('experience_level')}
                    </div>
                    <p style="margin:3px 0;"><strong>Age / Gender:</strong> {chosen.get('age') or '-'} / {chosen.get('gender') or '-'}</p>
                    <p style="margin:3px 0;"><strong>Location:</strong> {chosen.get('location') or '-'}</p>
                    <p style="margin:3px 0;"><strong>Height / Weight:</strong> {chosen.get('height_cm') or '-'} cm / {chosen.get('weight_kg') or '-'} kg</p>
                    <p style="margin:3px 0;"><strong>Eligibility:</strong> {render_status_badge(chosen.get('eligibility_status', 'Eligible'))}</p>
                    <p style="margin:8px 0 0 0;color:#CBD5E1;font-size:0.88rem;"><strong>Achievements:</strong> {chosen.get('achievements') or 'None listed'}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with pc2:
            if ath_hist:
                st.plotly_chart(performance_trend_chart(ath_hist, f"{chosen['full_name']} — Progress Trend"), use_container_width=True)
            else:
                st.info("No assessments recorded for this athlete yet.")

    # ------------------------------------------------------------------
    # ATHLETE ASSESSMENT (Review Queue + Run Assessment)
    # ------------------------------------------------------------------
    elif page == "Athlete Assessment":
        render_page_header(
            "Athlete Assessment & Approvals",
            "Approve or reject submitted athlete evaluations, or run a new AI camera / video / demo assessment.",
            badge_text="VERIFICATION & CAPTURE",
            badge_class="nex-badge-green",
        )
        tab_rev, tab_new = st.tabs(["✅ Review Assessment Requests", "🎥 Run New Athlete Assessment"])

        with tab_rev:
            st_filter = st.selectbox("Status Filter", ["pending", "All", "approved", "completed", "rejected"], key="ca_status")
            items = get_all_assessments(status=st_filter)
            if not items:
                st.info(f"No assessments with status '{st_filter}'.")
            else:
                for item in items:
                    with st.expander(f"#{item['id']} — {item['student_name']} | {item['sport']} | Score {item['overall_score']:.1f} | {item['status'].upper()}"):
                        st.markdown(
                            f"{render_source_badge(item.get('source_label', 'Demo'), bool(item.get('is_demo')))} &nbsp; {render_status_badge(item['status'])}",
                            unsafe_allow_html=True,
                        )
                        mc = st.columns(4)
                        mc[0].metric("Sprint 30m", f"{item['sprint_time_s']:.2f}s")
                        mc[1].metric("Top Speed", f"{item['speed_mps']:.2f} m/s")
                        mc[2].metric("Jump", f"{item['jump_height_cm']:.1f} cm")
                        mc[3].metric("Posture", f"{item['posture_score']:.1f}")
                        st.caption(f"Notes: {item.get('notes') or 'None'}")

                        rev_note = st.text_input("Coach Review Note", key=f"rev_note_{item['id']}")
                        b1, b2 = st.columns(2)
                        if b1.button("Approve", type="primary", key=f"rev_app_{item['id']}", use_container_width=True):
                            review_assessment(item["id"], coach_id, "approved", rev_note)
                            st.success("Assessment approved!")
                            st.rerun()
                        if b2.button("Reject", key=f"rev_rej_{item['id']}", use_container_width=True):
                            review_assessment(item["id"], coach_id, "rejected", rev_note)
                            st.warning("Assessment rejected.")
                            st.rerun()

        with tab_new:
            if athletes:
                render_assessment_module(
                    student_id=athletes[0]["user_id"],
                    actor_role="coach",
                    coach_id=coach_id,
                    athlete_options=athletes,
                )
            else:
                st.info("No registered athletes available to assess.")

    # ------------------------------------------------------------------
    # PERFORMANCE MONITORING & COMPARISON
    # ------------------------------------------------------------------
    elif page == "Performance Monitoring":
        render_page_header(
            "Performance Monitoring & Comparison",
            "Compare multiple athletes side-by-side to identify strengths, weaknesses, and breakout performers.",
            badge_text="COMPARISON MATRIX",
            badge_class="nex-badge-blue",
        )
        if not athletes:
            st.info("No athlete data available.")
            return

        name_map = {f"{a['full_name']} ({a['selected_sport']} • {a['latest_score']:.1f})": a for a in athletes}
        default_sel = list(name_map.keys())[:3]
        picked_labels = st.multiselect("Select 2–5 Athletes to Compare", list(name_map.keys()), default=default_sel, max_selections=5)

        if picked_labels:
            picked = [name_map[lbl] for lbl in picked_labels]
            st.dataframe(build_comparison_dataframe(picked), use_container_width=True, hide_index=True)

            radar_data = {}
            for a in picked:
                hist = get_student_assessments(a["user_id"])
                if hist:
                    h0 = hist[0]
                    radar_data[a["full_name"]] = {
                        "Speed": h0.get("speed_index") or 0,
                        "Power": h0.get("power_index") or 0,
                        "Agility": h0.get("agility_index") or 0,
                        "Reaction": h0.get("reaction_index") or 0,
                        "Posture": h0.get("posture_index") or 0,
                        "Endurance": h0.get("endurance_index") or 0,
                    }
            if radar_data:
                st.plotly_chart(athlete_radar_chart(radar_data, "Multi-Athlete Pillar Comparison"), use_container_width=True)

    # ------------------------------------------------------------------
    # FEEDBACK
    # ------------------------------------------------------------------
    elif page == "Feedback":
        render_page_header(
            "Athlete Feedback Studio",
            "Send personalized performance feedback linked to an athlete's latest evaluation.",
            badge_text="DIRECT FEEDBACK",
            badge_class="nex-badge-green",
        )
        if not athletes:
            st.info("No athletes registered.")
            return

        opt_map = {f"{a['full_name']} ({a['selected_sport']})": a["user_id"] for a in athletes}
        with st.form("coach_feedback_form"):
            chosen_lbl = st.selectbox("Target Athlete", list(opt_map.keys()))
            c1, c2, c3 = st.columns(3)
            focus = c1.text_input("Focus Area", placeholder="e.g., Sprint Mechanics")
            rating = c2.slider("Performance Rating", 1, 5, 4)
            priority = c3.selectbox("Priority", ["Low", "Medium", "High"], index=1)
            title = st.text_input("Feedback Headline *", placeholder="e.g., Sharp improvement in reaction time")
            comments = st.text_area("Detailed Coaching Notes *", height=120)
            drills = st.text_input("Suggested Drills", placeholder="e.g., Wicket runs, single-leg bounds")
            submit_fb = st.form_submit_button("📨 Send Feedback to Athlete", type="primary", use_container_width=True)

        if submit_fb:
            if not title.strip() or not comments.strip():
                st.error("Please enter both a headline and detailed coaching notes.")
            else:
                target_id = opt_map[chosen_lbl]
                ath_as = get_student_assessments(target_id)
                latest_aid = ath_as[0]["id"] if ath_as else None
                add_coach_feedback(
                    coach_id=coach_id,
                    student_id=target_id,
                    assessment_id=latest_aid,
                    feedback_type="feedback",
                    title=title,
                    comments=comments,
                    training_focus=focus,
                    rating=rating,
                    priority=priority,
                    drill_recommendations=drills,
                )
                st.success(f"Feedback delivered to {chosen_lbl} and saved in SQLite.")

        st.markdown("#### Previously Sent Feedback")
        history = get_coach_feedback_history(coach_id=coach_id, feedback_type="feedback")
        if history:
            st.dataframe(
                pd.DataFrame(history)[["student_name", "selected_sport", "title", "training_focus", "rating", "priority", "created_at"]],
                use_container_width=True,
                hide_index=True,
            )

    # ------------------------------------------------------------------
    # TRAINING RECOMMENDATIONS
    # ------------------------------------------------------------------
    elif page == "Training Recommendations":
        render_page_header(
            "Training Recommendations & Plans",
            "Assign structured multi-week conditioning blocks and corrective drills directly to athletes.",
            badge_text="TRAINING BUILDER",
            badge_class="nex-badge-purple",
        )
        if not athletes:
            st.info("No athletes registered.")
            return

        opt_map = {f"{a['full_name']} ({a['selected_sport']})": a["user_id"] for a in athletes}
        with st.form("training_plan_form"):
            chosen_lbl = st.selectbox("Assign Plan To", list(opt_map.keys()))
            c1, c2 = st.columns(2)
            focus = c1.selectbox("Primary Training Block", [
                "Speed & Acceleration",
                "Vertical Power & Plyometrics",
                "Agility & Deceleration",
                "Reaction & Cognition",
                "Posture & Injury Prevention",
                "Aerobic Endurance",
            ])
            priority = c2.selectbox("Priority Level", ["High", "Medium", "Low"], index=0)
            title = st.text_input("Plan Title *", placeholder="e.g., 4-Week Explosive Power Progression")
            comments = st.text_area("Block Structure & Goals *", height=110)
            drills = st.text_area("Prescribed Drills & Sets *", placeholder="e.g., Box jumps 4x5, Sled pushes 5x15m, Core planks 3x45s")
            submit_tp = st.form_submit_button("Assign Training Plan", type="primary", use_container_width=True)

        if submit_tp:
            if not title.strip() or not comments.strip():
                st.error("Plan title and block structure are required.")
            else:
                add_coach_feedback(
                    coach_id=coach_id,
                    student_id=opt_map[chosen_lbl],
                    feedback_type="training_plan",
                    title=title,
                    comments=comments,
                    training_focus=focus,
                    rating=5,
                    priority=priority,
                    drill_recommendations=drills,
                )
                st.success(f"Training plan assigned to {chosen_lbl}!")

        plans = get_coach_feedback_history(coach_id=coach_id, feedback_type="training_plan")
        if plans:
            st.markdown("#### Active Training Plans")
            for p in plans:
                st.markdown(
                    f"""
                    <div class="nex-card" style="padding:13px 16px;">
                        <strong style="color:#A5B4FC;">{p['title']}</strong> — <span>{p['student_name']} ({p.get('selected_sport')})</span>
                        <div style="color:#94A3B8;font-size:0.8rem;">Focus: {p.get('training_focus')} • Priority: {p.get('priority')} • {str(p['created_at'])[:10]}</div>
                        <div style="color:#E2E8F0;margin-top:4px;font-size:0.88rem;">{p['comments']}</div>
                        <div style="color:#00FF87;margin-top:4px;font-size:0.83rem;"><strong>Drills:</strong> {p.get('drill_recommendations') or '-'}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
