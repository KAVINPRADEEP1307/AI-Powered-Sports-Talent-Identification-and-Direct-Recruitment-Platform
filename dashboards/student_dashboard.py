"""Independent Student Dashboard for NEXATHLETE AI."""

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
    joint_angles_chart,
    performance_trend_chart,
    score_gauge_chart,
)
from database.db import (
    get_recruitment_requests_for_student,
    get_role_profile,
    get_student_assessments,
    get_student_feedback,
    respond_recruitment_request,
)
from database.models import SPORT_BENCHMARKS
from modules.assessment import render_assessment_module
from modules.performance import calculate_trend_delta, compute_performance_bundle
from pages.profile import render_profile_page
from pages.reports import render_reports_page
from pages.settings import render_settings_page


def render_student_dashboard(user: Dict, page: str) -> None:
    """Route strictly within the Student role portal."""
    if user.get("role") != "student":
        st.error("Unauthorized access: Student portal requires a Student account.")
        return

    student_id = user["id"]

    if page == "My Profile":
        render_profile_page(user)
        return
    if page == "Settings":
        render_settings_page(user)
        return

    profile = get_role_profile(student_id, "student")
    assessments = get_student_assessments(student_id)
    latest = assessments[0] if assessments else None
    sport = profile.get("selected_sport") or "Unassigned"
    completion = int(profile.get("profile_completion") or 0)

    # ------------------------------------------------------------------
    # DASHBOARD HOME
    # ------------------------------------------------------------------
    if page == "Dashboard":
        render_page_header(
            f"Welcome back, {user['full_name']}!",
            f"Your personal AI athlete hub • Sport: {sport} • Track assessments, coach feedback, and scouting invites.",
            badge_text=f"STUDENT ATHLETE • {profile.get('eligibility_status', 'Eligible').upper()}",
            badge_class="nex-badge-blue",
        )

        # KPI Row
        c1, c2, c3, c4, c5 = st.columns(5)
        with c1:
            render_kpi_card("Profile Completion", f"{completion}%", "Complete for scouting" if completion < 100 else "Scout Ready", accent="#00D4FF")
        with c2:
            render_kpi_card("Selected Sport", sport, profile.get("experience_level") or "Set level", accent="#818CF8", sub_color="#A5B4FC")
        with c3:
            render_kpi_card("Total Assessments", str(len(assessments)), f"{sum(1 for a in assessments if not a.get('is_demo'))} AI-measured", accent="#00FF87")
        with c4:
            delta = calculate_trend_delta(assessments)
            score_str = f"{latest['overall_score']:.1f}" if latest else "—"
            delta_str = f"{'+' if delta >= 0 else ''}{delta:.1f} vs prev" if len(assessments) >= 2 else "First score"
            render_kpi_card("Latest Score", score_str, delta_str, accent="#00D4FF", sub_color="#00FF87" if delta >= 0 else "#F87171")
        with c5:
            fit_status = latest.get("fitness_status", "No Data") if latest else "No Data"
            fit_score = f"Fitness: {latest['fitness_score']:.0f}/100" if latest else "Run assessment"
            render_kpi_card("Fitness Status", fit_status, fit_score, accent="#FFB800", sub_color="#FBBF24")

        if latest:
            st.markdown(
                f"Latest measurement source: {render_source_badge(latest.get('source_label', 'Demo Simulation'), bool(latest.get('is_demo')))} "
                f"&nbsp; {render_status_badge(latest.get('status', 'pending'))}",
                unsafe_allow_html=True,
            )

        col_chart, col_gauge = st.columns([1.65, 0.95], gap="medium")
        with col_chart:
            if assessments:
                st.plotly_chart(performance_trend_chart(assessments, "Your Performance Progress Over Time"), use_container_width=True)
            else:
                st.info("No assessments logged yet. Navigate to **Sports Assessment** to record your first AI or demo test.")
        with col_gauge:
            val = float(latest["overall_score"]) if latest else 0.0
            st.plotly_chart(score_gauge_chart(val, "Current Talent Index", accent="#00D4FF"), use_container_width=True)
            if latest:
                st.caption(f"Talent Tier: **{latest.get('talent_tier', 'Emerging Talent')}**")

        col_hist, col_rec = st.columns([1.25, 1], gap="medium")
        with col_hist:
            st.markdown("#### Recent Assessment History")
            if assessments:
                df_h = pd.DataFrame([
                    {
                        "Date": str(a["created_at"])[:10],
                        "Sport": a["sport"],
                        "Score": a["overall_score"],
                        "Fitness": a["fitness_score"],
                        "Status": a["status"].title(),
                        "Type": "Demo" if a.get("is_demo") else "AI",
                    }
                    for a in assessments[:6]
                ])
                st.dataframe(df_h, use_container_width=True, hide_index=True)
            else:
                st.caption("History will appear after your first evaluation.")

        with col_rec:
            st.markdown("#### AI Performance Recommendations")
            recs = latest.get("recommendations", []) if latest else []
            if recs:
                for rec in recs[:4]:
                    prio_cls = {"High": "nex-badge-amber", "Medium": "nex-badge-blue", "Low": "nex-badge-green"}.get(rec.get("priority", "Medium"), "nex-badge-blue")
                    st.markdown(
                        f"""
                        <div class="nex-card" style="padding:12px 14px;margin-bottom:10px;">
                            <div style="display:flex;justify-content:space-between;align-items:center;">
                                <strong style="color:#F8FAFC;font-size:0.9rem;">{rec.get('area')}</strong>
                                <span class="nex-badge {prio_cls}">{rec.get('priority')}</span>
                            </div>
                            <div style="color:#CBD5E1;font-size:0.83rem;margin-top:5px;">{rec.get('tip')}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
            else:
                st.info("Complete an assessment to unlock personalized AI coaching tips.")

    # ------------------------------------------------------------------
    # SPORTS ASSESSMENT
    # ------------------------------------------------------------------
    elif page == "Sports Assessment":
        render_page_header(
            "AI Sports Assessment",
            "Analyze sprint, speed, jump, agility, reaction time, posture, and fitness with camera AI, video upload, or demo mode.",
            badge_text="ASSESSMENT LAB",
            badge_class="nex-badge-green",
        )
        render_assessment_module(student_id=student_id, actor_role="student")

    # ------------------------------------------------------------------
    # MY PERFORMANCE
    # ------------------------------------------------------------------
    elif page == "My Performance":
        render_reports_page(user)
        if latest:
            st.markdown("---")
            bench = SPORT_BENCHMARKS.get(latest["sport"], SPORT_BENCHMARKS["Athletics"])
            bench_bundle = compute_performance_bundle(
                sport=latest["sport"],
                sprint_time_s=bench["sprint_time_s"],
                speed_mps=bench["speed_mps"],
                jump_height_cm=bench["jump_height_cm"],
                agility_score=bench["agility_score"],
                reaction_time_ms=bench["reaction_time_ms"],
                posture_score=bench["posture_score"],
                fitness_score=bench["fitness_score"],
            )
            radar_map = {
                "You (Latest)": {
                    "Speed": latest.get("speed_index") or 0,
                    "Power": latest.get("power_index") or 0,
                    "Agility": latest.get("agility_index") or 0,
                    "Reaction": latest.get("reaction_index") or 0,
                    "Posture": latest.get("posture_index") or 0,
                    "Endurance": latest.get("endurance_index") or 0,
                },
                f"{latest['sport']} Benchmark": {
                    "Speed": bench_bundle["speed_index"],
                    "Power": bench_bundle["power_index"],
                    "Agility": bench_bundle["agility_index"],
                    "Reaction": bench_bundle["reaction_index"],
                    "Posture": bench_bundle["posture_index"],
                    "Endurance": bench_bundle["endurance_index"],
                },
            }
            st.plotly_chart(athlete_radar_chart(radar_map, f"You vs {latest['sport']} Benchmark"), use_container_width=True)

    # ------------------------------------------------------------------
    # AI ANALYSIS
    # ------------------------------------------------------------------
    elif page == "AI Analysis":
        render_page_header(
            "AI Biomechanics & Talent Analysis",
            "Deep dive into your tracked joint angles, movement symmetry, and benchmark gaps.",
            badge_text="BIOMECHANICS ENGINE",
            badge_class="nex-badge-blue",
        )
        if not assessments:
            st.info("No assessments available yet. Run an assessment under **Sports Assessment** first.")
            return

        labels = {f"#{a['id']} • {a['sport']} ({str(a['created_at'])[:10]}) — {a['overall_score']}/100": a for a in assessments}
        chosen = st.selectbox("Select Assessment to Inspect", list(labels.keys()))
        item = labels[chosen]

        st.markdown(
            f"{render_source_badge(item.get('source_label', 'Demo Simulation'), bool(item.get('is_demo')))} &nbsp; {render_status_badge(item.get('status', 'pending'))}",
            unsafe_allow_html=True,
        )
        st.markdown(f"<div class='nex-card'><strong>AI Summary:</strong> {item.get('ai_summary') or 'No summary available.'}</div>", unsafe_allow_html=True)

        c1, c2 = st.columns(2)
        with c1:
            if item.get("joint_angles"):
                st.plotly_chart(joint_angles_chart(item["joint_angles"]), use_container_width=True)
            else:
                st.info("No joint angle telemetry recorded for this assessment.")
        with c2:
            st.markdown("#### Detailed Athletic Breakdown")
            metrics_df = pd.DataFrame([
                {"Metric": "30m Sprint Time", "Value": f"{item['sprint_time_s']:.2f} s"},
                {"Metric": "Top Speed", "Value": f"{item['speed_mps']:.2f} m/s"},
                {"Metric": "Vertical Jump", "Value": f"{item['jump_height_cm']:.1f} cm"},
                {"Metric": "Agility Score", "Value": f"{item['agility_score']:.1f} / 100"},
                {"Metric": "Reaction Time", "Value": f"{item['reaction_time_ms']:.0f} ms"},
                {"Metric": "Body Posture", "Value": f"{item['posture_score']:.1f} / 100"},
                {"Metric": "Fitness Index", "Value": f"{item['fitness_score']:.1f} / 100"},
                {"Metric": "Overall Score", "Value": f"{item['overall_score']:.1f} / 100"},
            ])
            st.dataframe(metrics_df, use_container_width=True, hide_index=True)

        st.markdown("#### Actionable Training Insights")
        for rec in item.get("recommendations", []):
            st.markdown(
                f"""
                <div class="nex-card" style="padding:13px 16px;">
                    <strong style="color:#00FF87;">{rec.get('area')}</strong>
                    <span class="nex-badge nex-badge-amber" style="margin-left:8px;">{rec.get('priority')}</span>
                    <div style="color:#CBD5E1;margin-top:5px;">{rec.get('tip')}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # ------------------------------------------------------------------
    # COACH FEEDBACK
    # ------------------------------------------------------------------
    elif page == "Coach Feedback":
        render_page_header(
            "Coach Feedback & Training Plans",
            "Read verified evaluations, drill prescriptions, and ratings from your coaches.",
            badge_text="COACHING FEED",
            badge_class="nex-badge-green",
        )
        filter_t = st.radio("Filter", ["All", "feedback", "training_plan"], horizontal=True, format_func=lambda x: {"All": "All Updates", "feedback": "Performance Feedback", "training_plan": "Training Plans"}[x])
        items = get_student_feedback(student_id, feedback_type=filter_t)
        if not items:
            st.info("No coach feedback yet. Check back after your coach reviews your assessments.")
            return

        for fb in items:
            stars = "★" * int(fb.get("rating") or 0) + "☆" * (5 - int(fb.get("rating") or 0))
            badge_lbl = "TRAINING PLAN" if fb["feedback_type"] == "training_plan" else "FEEDBACK"
            badge_cls = "nex-badge-purple" if fb["feedback_type"] == "training_plan" else "nex-badge-green"
            st.markdown(
                f"""
                <div class="nex-card">
                    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
                        <div>
                            <span class="nex-badge {badge_cls}">{badge_lbl}</span>
                            <strong style="font-size:1.05rem;color:#FFFFFF;margin-left:8px;">{fb['title']}</strong>
                        </div>
                        <div style="color:#FBBF24;font-weight:700;">{stars}</div>
                    </div>
                    <div style="color:#94A3B8;font-size:0.8rem;margin:6px 0;">
                        By <strong>{fb['coach_name']}</strong> • Focus: {fb.get('training_focus') or 'General'} • Priority: {fb.get('priority')} • {str(fb['created_at'])[:16]}
                    </div>
                    <div style="color:#E2E8F0;margin-top:6px;">{fb['comments']}</div>
                    {f"<div style='margin-top:8px;padding:8px 12px;border-radius:8px;background:rgba(0,212,255,0.08);border-left:3px solid #00D4FF;color:#CBD5E1;font-size:0.86rem;'><strong>Drills:</strong> {fb['drill_recommendations']}</div>" if fb.get('drill_recommendations') else ""}
                </div>
                """,
                unsafe_allow_html=True,
            )

    # ------------------------------------------------------------------
    # RECRUITMENT OPPORTUNITIES
    # ------------------------------------------------------------------
    elif page == "Recruitment Opportunities":
        render_page_header(
            "Recruitment Opportunities",
            "Review academy invitations and trial offers routed to your athlete profile.",
            badge_text="TALENT ROUTING",
            badge_class="nex-badge-purple",
        )
        invites = get_recruitment_requests_for_student(student_id)
        if not invites:
            st.info("No recruitment invitations yet. Keep improving your assessment scores and profile completion!")
            return

        for req in invites:
            st.markdown(
                f"""
                <div class="nex-card">
                    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;">
                        <div>
                            <strong style="font-size:1.08rem;color:#FFFFFF;">{req['program_name']}</strong>
                            <div style="color:#94A3B8;font-size:0.83rem;">
                                {req.get('organization') or 'Sports Academy'} • {req['recruiter_name']} ({req.get('designation') or 'Scout'}) • {req['sport']}
                            </div>
                        </div>
                        {render_status_badge(req['status'])}
                    </div>
                    <div style="margin-top:8px;color:#E2E8F0;font-size:0.9rem;">
                        <strong>Role / Position:</strong> {req.get('position_offered') or 'General Trial'} &nbsp;|&nbsp;
                        <strong>Tier:</strong> {req.get('scholarship_tier')}
                    </div>
                    <div style="margin-top:6px;color:#CBD5E1;font-size:0.88rem;">{req.get('message') or ''}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if req["status"] == "pending":
                with st.expander(f"Respond to Invitation #{req['id']}"):
                    note = st.text_input("Optional message to recruiter", key=f"stu_resp_note_{req['id']}")
                    col_a, col_d = st.columns(2)
                    if col_a.button("✅ Accept Invitation", type="primary", key=f"stu_acc_{req['id']}", use_container_width=True):
                        respond_recruitment_request(req["id"], "accepted", note or "Accepted — excited to attend!")
                        st.success("Invitation accepted!")
                        st.rerun()
                    if col_d.button("Decline", key=f"stu_dec_{req['id']}", use_container_width=True):
                        respond_recruitment_request(req["id"], "declined", note or "Unable to attend at this time.")
                        st.info("Invitation declined.")
                        st.rerun()
            elif req.get("student_response"):
                st.caption(f"Your response: *{req['student_response']}*")
