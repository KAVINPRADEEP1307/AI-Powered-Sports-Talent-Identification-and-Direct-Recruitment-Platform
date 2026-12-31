"""Independent Recruiter Scouting & Talent Routing Dashboard for NEXATHLETE AI."""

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
    recruitment_funnel_chart,
    sport_distribution_chart,
    top_talent_bar_chart,
)
from database.db import (
    create_recruitment_request,
    get_recruitment_requests_for_recruiter,
    get_role_profile,
    get_shortlisted_athletes,
    get_student_assessments,
    get_student_feedback,
    is_athlete_shortlisted,
    list_athletes,
    remove_shortlisted_athlete,
    respond_recruitment_request,
    shortlist_athlete,
)
from database.models import ELIGIBILITY_STATUSES, SPORTS
from modules.recruitment import (
    build_comparison_dataframe,
    compute_sport_stats,
    filter_top_talent,
)
from pages.profile import render_profile_page
from pages.reports import render_reports_page
from pages.settings import render_settings_page


def render_recruiter_dashboard(user: Dict, page: str) -> None:
    """Route strictly within the Recruiter role portal."""
    if user.get("role") != "recruiter":
        st.error("Unauthorized access: Recruiter portal requires a Recruiter account.")
        return

    recruiter_id = user["id"]

    if page == "My Profile":
        render_profile_page(user)
        return
    if page == "Performance Reports":
        render_reports_page(user)
        return
    if page == "Settings":
        render_settings_page(user)
        return

    rec_profile = get_role_profile(recruiter_id, "recruiter")
    all_athletes = list_athletes()
    shortlisted = get_shortlisted_athletes(recruiter_id)
    requests = get_recruitment_requests_for_recruiter(recruiter_id)
    min_thresh = float(rec_profile.get("min_score_threshold") or 78.0)
    top_talent = filter_top_talent(all_athletes, threshold=min_thresh)
    eligible_pool = [a for a in all_athletes if a.get("eligibility_status") == "Eligible"]
    accepted_count = sum(1 for r in requests if r["status"] == "accepted")

    # ------------------------------------------------------------------
    # DASHBOARD HOME (Scouting Terminal layout — distinct from Student/Coach)
    # ------------------------------------------------------------------
    if page == "Dashboard":
        org = rec_profile.get("organization") or "Talent Scouting Division"
        render_page_header(
            f"Scouting Terminal — {org}",
            f"Welcome, {user['full_name']} • Discover verified athletes, shortlist prospects, and route trial invitations.",
            badge_text=f"RECRUITER PORTAL • TARGET ≥ {min_thresh:.0f}",
            badge_class="nex-badge-purple",
        )

        k1, k2, k3, k4, k5 = st.columns(5)
        with k1:
            render_kpi_card("Available Athletes", str(len(all_athletes)), f"{len(eligible_pool)} eligible", accent="#818CF8", sub_color="#A5B4FC")
        with k2:
            render_kpi_card("Top Talent", str(len(top_talent)), f"Score ≥ {min_thresh:.0f}", accent="#00FF87")
        with k3:
            render_kpi_card("Shortlisted", str(len(shortlisted)), "In your pipeline", accent="#00D4FF")
        with k4:
            render_kpi_card("Invites Sent", str(len(requests)), f"{sum(1 for r in requests if r['status']=='pending')} pending", accent="#FFB800", sub_color="#FBBF24")
        with k5:
            render_kpi_card("Accepted Trials", str(accepted_count), "Confirmed athletes", accent="#00FF87")

        c_left, c_right = st.columns([1.2, 1], gap="medium")
        with c_left:
            st.plotly_chart(sport_distribution_chart(compute_sport_stats(all_athletes), "Sport-Wise Athlete Statistics"), use_container_width=True)
        with c_right:
            st.plotly_chart(
                recruitment_funnel_chart(len(all_athletes), len(eligible_pool), len(shortlisted), len(requests), accepted_count),
                use_container_width=True,
            )

        b_left, b_right = st.columns([1.15, 1])
        with b_left:
            st.plotly_chart(top_talent_bar_chart(top_talent or all_athletes, "Highest-Ranked Available Prospects"), use_container_width=True)
        with b_right:
            st.markdown("#### Recent Recruitment Activity")
            if requests:
                for r in requests[:5]:
                    st.markdown(
                        f"""
                        <div class="nex-card" style="padding:11px 14px;margin-bottom:9px;">
                            <div style="display:flex;justify-content:space-between;align-items:center;">
                                <strong>{r['student_name']} ({r['sport']})</strong>
                                {render_status_badge(r['status'])}
                            </div>
                            <div style="color:#94A3B8;font-size:0.8rem;margin-top:3px;">
                                {r['program_name']} • {str(r['created_at'])[:10]}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
            else:
                st.info("No invitations sent yet. Visit **Discover Athletes** to start recruiting.")

    # ------------------------------------------------------------------
    # DISCOVER ATHLETES
    # ------------------------------------------------------------------
    elif page == "Discover Athletes":
        render_page_header(
            "Discover Athletes",
            "Filter across sport, age, location, performance score, and eligibility to identify best-fit prospects.",
            badge_text="TALENT DISCOVERY ENGINE",
            badge_class="nex-badge-purple",
        )

        f1, f2, f3 = st.columns([1.4, 1, 1])
        q = f1.text_input("Search Athlete Name / Position", placeholder="e.g., Winger, Aarav...")
        sport = f2.selectbox("Sport", ["All"] + SPORTS, key="rec_disc_sport")
        elig = f3.selectbox("Eligibility", ["All"] + ELIGIBILITY_STATUSES, key="rec_disc_elig")

        f4, f5, f6 = st.columns(3)
        loc = f4.text_input("Location", placeholder="e.g., Mumbai, Kochi...")
        age_rng = f5.slider("Age Range", 12, 40, (15, 28), key="rec_disc_age")
        min_score = f6.slider("Min Performance Score", 0.0, 95.0, 0.0, 1.0, key="rec_disc_score")

        matches = list_athletes(
            search=q,
            sport=sport,
            location=loc,
            min_age=age_rng[0],
            max_age=age_rng[1],
            min_score=min_score,
            eligibility=elig,
        )
        st.caption(f"Found **{len(matches)}** matching athlete(s).")

        if not matches:
            st.info("No athletes match the current filters. Try widening score or location filters.")
            return

        for ath in matches:
            already = is_athlete_shortlisted(recruiter_id, ath["user_id"])
            with st.container():
                st.markdown(
                    f"""
                    <div class="nex-card">
                        <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:10px;">
                            <div>
                                <div style="font-size:1.12rem;font-weight:800;color:#FFFFFF;">
                                    {ath['full_name']}
                                    <span style="font-size:0.82rem;color:#A5B4FC;font-weight:600;margin-left:6px;">
                                        {ath['selected_sport']} • {ath.get('position') or 'Athlete'}
                                    </span>
                                </div>
                                <div style="color:#94A3B8;font-size:0.84rem;margin-top:3px;">
                                    Age {ath.get('age') or '-'} • {ath.get('location') or 'N/A'} • {ath.get('experience_level')}
                                    &nbsp;|&nbsp; Speed: <strong>{ath['latest_speed']:.2f} m/s</strong>
                                    &nbsp;|&nbsp; Jump: <strong>{ath['latest_jump']:.1f} cm</strong>
                                    &nbsp;|&nbsp; Agility: <strong>{ath['latest_agility']:.1f}</strong>
                                </div>
                            </div>
                            <div style="text-align:right;">
                                <div style="font-size:1.55rem;font-weight:900;color:#00FF87;line-height:1;">{ath['latest_score']:.1f}</div>
                                <div style="margin-top:4px;">{render_status_badge(ath.get('eligibility_status', 'Eligible'))} {render_source_badge(ath.get('latest_source', 'Demo'), bool(ath.get('latest_is_demo')))}</div>
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                act1, act2, act3 = st.columns([1, 1, 1.4])
                if already:
                    if act1.button("Remove Shortlist", key=f"disc_unshort_{ath['user_id']}", use_container_width=True):
                        remove_shortlisted_athlete(recruiter_id, ath["user_id"])
                        st.info(f"Removed {ath['full_name']} from shortlist.")
                        st.rerun()
                else:
                    if act1.button("📌 Shortlist Athlete", type="primary", key=f"disc_short_{ath['user_id']}", use_container_width=True):
                        shortlist_athlete(recruiter_id, ath["user_id"], tags=f"{ath['selected_sport']}, Discovered", priority="Medium")
                        st.success(f"Shortlisted {ath['full_name']}!")
                        st.rerun()

                if act2.button("🗂️ View Full Dossier", key=f"disc_view_{ath['user_id']}", use_container_width=True):
                    st.session_state["rec_selected_athlete_id"] = ath["user_id"]
                    st.session_state["nav_page_recruiter"] = "Athlete Profiles"
                    st.rerun()

                with act3.popover("📨 Quick Send Invite"):
                    prog = st.text_input("Program / Trial Name", value="Apex Pro Talent Combine 2027", key=f"qi_prog_{ath['user_id']}")
                    pos = st.text_input("Position / Role", value=ath.get("position") or "Prospect", key=f"qi_pos_{ath['user_id']}")
                    tier = st.selectbox("Scholarship Tier", ["Standard Trial", "Partial Scholarship", "Full Residence Scholarship"], key=f"qi_tier_{ath['user_id']}")
                    msg = st.text_area("Message", value=f"Hi {ath['full_name']}, we are impressed with your AI assessment score ({ath['latest_score']:.1f}) and invite you to trial.", key=f"qi_msg_{ath['user_id']}")
                    if st.button("Send Invitation", type="primary", key=f"qi_send_{ath['user_id']}"):
                        create_recruitment_request(recruiter_id, ath["user_id"], ath["selected_sport"], prog, pos, msg, tier)
                        st.success(f"Invitation sent to {ath['full_name']}!")

    # ------------------------------------------------------------------
    # TOP TALENT
    # ------------------------------------------------------------------
    elif page == "Top Talent":
        render_page_header(
            "Top Talent Leaderboard & Comparison",
            "Benchmark your highest-ranked prospects side-by-side across key athletic pillars.",
            badge_text="ELITE SCOUT BOARD",
            badge_class="nex-badge-green",
        )
        cutoff = st.slider("Top Talent Score Cutoff", 60.0, 95.0, min_thresh, 1.0)
        elites = filter_top_talent(all_athletes, threshold=cutoff)
        if not elites:
            st.info("No athletes exceed this cutoff. Lower the threshold to inspect more prospects.")
            return

        st.plotly_chart(top_talent_bar_chart(elites, f"Top Talent Ranking (Score ≥ {cutoff:.0f})"), use_container_width=True)
        st.dataframe(build_comparison_dataframe(elites), use_container_width=True, hide_index=True)

        if len(elites) >= 2:
            sel_map = {f"{a['full_name']} ({a['selected_sport']})": a for a in elites}
            picks = st.multiselect("Overlay Athlete Radars (up to 4)", list(sel_map.keys()), default=list(sel_map.keys())[:3], max_selections=4)
            radar = {}
            for p in picks:
                ath = sel_map[p]
                hist = get_student_assessments(ath["user_id"])
                if hist:
                    h0 = hist[0]
                    radar[ath["full_name"]] = {
                        "Speed": h0.get("speed_index") or 0,
                        "Power": h0.get("power_index") or 0,
                        "Agility": h0.get("agility_index") or 0,
                        "Reaction": h0.get("reaction_index") or 0,
                        "Posture": h0.get("posture_index") or 0,
                        "Endurance": h0.get("endurance_index") or 0,
                    }
            if radar:
                st.plotly_chart(athlete_radar_chart(radar, "Top Talent Head-to-Head Radar"), use_container_width=True)

    # ------------------------------------------------------------------
    # ATHLETE PROFILES (Full Dossier)
    # ------------------------------------------------------------------
    elif page == "Athlete Profiles":
        render_page_header(
            "Complete Athlete Dossiers",
            "Inspect AI assessment results, joint angle telemetry, coach evaluations, and scouting actions.",
            badge_text="ATHLETE DOSSIER",
            badge_class="nex-badge-blue",
        )
        if not all_athletes:
            st.info("No athletes registered.")
            return

        id_map = {a["user_id"]: f"{a['full_name']} ({a['selected_sport']} • {a['latest_score']:.1f})" for a in all_athletes}
        keys = list(id_map.keys())
        default_id = st.session_state.get("rec_selected_athlete_id")
        idx = keys.index(default_id) if default_id in keys else 0
        chosen_id = st.selectbox("Choose Athlete Profile", keys, index=idx, format_func=lambda k: id_map[k])
        st.session_state["rec_selected_athlete_id"] = chosen_id

        ath = next(a for a in all_athletes if a["user_id"] == chosen_id)
        assessments = get_student_assessments(chosen_id)
        feedbacks = get_student_feedback(chosen_id)

        col_bio, col_act = st.columns([1.4, 0.9])
        with col_bio:
            st.markdown(
                f"""
                <div class="nex-card">
                    <div style="display:flex;justify-content:space-between;align-items:center;">
                        <h2 style="margin:0;">{ath['full_name']}</h2>
                        <span style="font-size:1.8rem;font-weight:900;color:#00FF87;">{ath['latest_score']:.1f}</span>
                    </div>
                    <div style="color:#38BDF8;font-weight:600;margin:4px 0 10px 0;">
                        {ath['selected_sport']} • {ath.get('position') or 'Athlete'} • {ath.get('experience_level')}
                    </div>
                    <p style="margin:3px 0;"><strong>Age / Gender:</strong> {ath.get('age') or '-'} / {ath.get('gender') or '-'} &nbsp;|&nbsp; <strong>Location:</strong> {ath.get('location') or '-'}</p>
                    <p style="margin:3px 0;"><strong>Height / Weight:</strong> {ath.get('height_cm') or '-'} cm / {ath.get('weight_kg') or '-'} kg &nbsp;|&nbsp; <strong>Eligibility:</strong> {ath.get('eligibility_status')}</p>
                    <p style="margin:8px 0 4px 0;"><strong>Achievements:</strong> {ath.get('achievements') or 'None listed'}</p>
                    <p style="margin:0;color:#CBD5E1;font-size:0.9rem;">{ath.get('bio') or ''}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with col_act:
            shortlisted_flag = is_athlete_shortlisted(recruiter_id, chosen_id)
            with st.form("dossier_shortlist_form"):
                st.markdown("#### Shortlist Controls")
                prio = st.selectbox("Priority", ["High", "Medium", "Low"], index=0)
                tags = st.text_input("Tags", value=f"{ath['selected_sport']}, Priority")
                notes = st.text_area("Scouting Notes", height=70)
                if st.form_submit_button("💾 Save to Shortlist", type="primary", use_container_width=True):
                    shortlist_athlete(recruiter_id, chosen_id, tags=tags, notes=notes, priority=prio)
                    st.success("Shortlist updated!")
                    st.rerun()
            if shortlisted_flag:
                if st.button("🗑️ Remove from Shortlist", use_container_width=True):
                    remove_shortlisted_athlete(recruiter_id, chosen_id)
                    st.info("Removed from shortlist.")
                    st.rerun()

        if assessments:
            c1, c2 = st.columns(2)
            with c1:
                st.plotly_chart(performance_trend_chart(assessments, "Historical Score Trajectory"), use_container_width=True)
            with c2:
                st.plotly_chart(joint_angles_chart(assessments[0].get("joint_angles", {})), use_container_width=True)
            st.markdown("#### Latest AI Assessment Details")
            latest = assessments[0]
            st.markdown(f"{render_source_badge(latest.get('source_label', 'Demo'), bool(latest.get('is_demo')))} — {latest.get('ai_summary')}", unsafe_allow_html=True)
            st.dataframe(
                pd.DataFrame([
                    {
                        "Date": str(a["created_at"])[:16],
                        "Source": "Demo" if a.get("is_demo") else "AI",
                        "Status": a["status"].title(),
                        "Overall": a["overall_score"],
                        "Speed (m/s)": a["speed_mps"],
                        "Jump (cm)": a["jump_height_cm"],
                        "Agility": a["agility_score"],
                        "Reaction (ms)": a["reaction_time_ms"],
                        "Posture": a["posture_score"],
                        "Fitness": a["fitness_score"],
                    }
                    for a in assessments
                ]),
                use_container_width=True,
                hide_index=True,
            )
        if feedbacks:
            st.markdown("#### Verified Coach Endorsements & Feedback")
            for fb in feedbacks[:3]:
                st.markdown(f"- **{fb['title']}** ({fb['coach_name']} • {'★'*int(fb.get('rating') or 4)}): {fb['comments']}")

    # ------------------------------------------------------------------
    # SHORTLISTED ATHLETES
    # ------------------------------------------------------------------
    elif page == "Shortlisted Athletes":
        render_page_header(
            "Shortlisted Athletes",
            "Manage your saved prospects, update scouting priorities, or route trial invitations.",
            badge_text=f"{len(shortlisted)} SHORTLISTED",
            badge_class="nex-badge-purple",
        )
        if not shortlisted:
            st.info("Your shortlist is empty. Head to **Discover Athletes** to save promising talent.")
            return

        for s in shortlisted:
            st.markdown(
                f"""
                <div class="nex-card">
                    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;">
                        <div>
                            <strong style="font-size:1.08rem;color:#FFFFFF;">{s['full_name']}</strong>
                            <span class="nex-badge nex-badge-amber" style="margin-left:8px;">{s['priority']} PRIORITY</span>
                            <div style="color:#94A3B8;font-size:0.84rem;margin-top:3px;">
                                {s.get('selected_sport')} • Age {s.get('age') or '-'} • {s.get('location') or '-'} • Tags: {s.get('tags') or '-'}
                            </div>
                        </div>
                        <div style="font-size:1.4rem;font-weight:800;color:#00FF87;">{float(s.get('latest_score') or 0):.1f}</div>
                    </div>
                    <div style="color:#CBD5E1;font-size:0.86rem;margin-top:6px;">{s.get('notes') or 'No scouting notes.'}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            c1, c2, c3 = st.columns(3)
            if c1.button("View Dossier", key=f"sl_view_{s['user_id']}", use_container_width=True):
                st.session_state["rec_selected_athlete_id"] = s["user_id"]
                st.session_state["nav_page_recruiter"] = "Athlete Profiles"
                st.rerun()
            if c2.button("Send Trial Invite", type="primary", key=f"sl_inv_{s['user_id']}", use_container_width=True):
                create_recruitment_request(
                    recruiter_id, s["user_id"], s.get("selected_sport") or "Athletics",
                    "Priority Shortlist Trial Camp", s.get("position") or "Prospect",
                    f"You have been prioritized on our shortlist. We invite you to our next trial evaluation.",
                    "Full Trial + Scholarship Review",
                )
                st.success(f"Sent trial invite to {s['full_name']}!")
                st.rerun()
            if c3.button("Remove", key=f"sl_rem_{s['user_id']}", use_container_width=True):
                remove_shortlisted_athlete(recruiter_id, s["user_id"])
                st.info(f"Removed {s['full_name']}.")
                st.rerun()

    # ------------------------------------------------------------------
    # RECRUITMENT REQUESTS
    # ------------------------------------------------------------------
    elif page == "Recruitment Requests":
        render_page_header(
            "Recruitment Requests & Pipeline Tracker",
            "Dispatch new trial invitations and track athlete responses in real time.",
            badge_text="INVITATION TRACKER",
            badge_class="nex-badge-blue",
        )
        with st.expander("➕ Send New Recruitment Invitation", expanded=False):
            if all_athletes:
                opt_map = {f"{a['full_name']} ({a['selected_sport']} • {a['latest_score']:.1f})": a for a in all_athletes}
                with st.form("new_recruit_req_form"):
                    ath_lbl = st.selectbox("Select Athlete", list(opt_map.keys()))
                    c1, c2 = st.columns(2)
                    prog = c1.text_input("Program / Camp Name *", placeholder="e.g., National U-21 Residency Trials")
                    pos = c2.text_input("Position Offered", placeholder="e.g., Striker / Fast Bowler")
                    tier = st.selectbox("Scholarship / Offer Tier", ["Standard Trial", "Full Trial + Scholarship Review", "Partial Scholarship", "Full Residence Scholarship"])
                    msg = st.text_area("Personal Invitation Message *", height=90)
                    if st.form_submit_button("Send Recruitment Invitation", type="primary", use_container_width=True):
                        if not prog.strip() or not msg.strip():
                            st.error("Program name and message are required.")
                        else:
                            target = opt_map[ath_lbl]
                            create_recruitment_request(recruiter_id, target["user_id"], target["selected_sport"], prog, pos, msg, tier)
                            st.success(f"Invitation sent to {target['full_name']}!")
                            st.rerun()

        status_f = st.selectbox("Filter Status", ["All", "pending", "accepted", "declined", "withdrawn"], key="rr_status")
        filtered_reqs = get_recruitment_requests_for_recruiter(recruiter_id, status=status_f)
        if not filtered_reqs:
            st.info("No recruitment invitations found for this status.")
            return

        for req in filtered_reqs:
            st.markdown(
                f"""
                <div class="nex-card">
                    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;">
                        <div>
                            <strong style="font-size:1.05rem;color:#FFFFFF;">{req['student_name']} — {req['program_name']}</strong>
                            <div style="color:#94A3B8;font-size:0.83rem;">
                                {req['sport']} • {req.get('position_offered') or 'General'} • Score: {float(req.get('latest_score') or 0):.1f} • {req.get('scholarship_tier')}
                            </div>
                        </div>
                        {render_status_badge(req['status'])}
                    </div>
                    <div style="color:#CBD5E1;font-size:0.88rem;margin-top:6px;">{req.get('message') or ''}</div>
                    {f"<div style='color:#00FF87;font-size:0.83rem;margin-top:5px;'><strong>Athlete Response:</strong> {req['student_response']}</div>" if req.get('student_response') else ""}
                </div>
                """,
                unsafe_allow_html=True,
            )
            if req["status"] == "pending":
                if st.button("Withdraw Invitation", key=f"rr_wd_{req['id']}"):
                    respond_recruitment_request(req["id"], "withdrawn", "Withdrawn by recruiter.")
                    st.info("Invitation withdrawn.")
                    st.rerun()
