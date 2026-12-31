"""Role-aware Performance & Recruitment Reports page with CSV export."""

from __future__ import annotations

from typing import Dict

import pandas as pd
import streamlit as st

from components.cards import render_kpi_card, render_page_header
from components.charts import (
    performance_trend_chart,
    sport_distribution_chart,
    top_talent_bar_chart,
)
from database.db import (
    get_all_assessments,
    get_recruitment_requests_for_recruiter,
    get_shortlisted_athletes,
    get_student_assessments,
    list_athletes,
)
from database.models import SPORTS
from modules.recruitment import compute_sport_stats


def render_reports_page(user: Dict) -> None:
    role = user["role"]

    if role == "student":
        render_page_header(
            "My Performance Reports",
            "Review and download your personal sports assessment history (AI-measured and demo records clearly labeled).",
            badge_text="PERSONAL REPORT EXPORT",
            badge_class="nex-badge-blue",
        )
        assessments = get_student_assessments(user["id"])
        if not assessments:
            st.info("No assessments recorded yet. Complete your first Sports Assessment to generate reports.")
            return

        df = pd.DataFrame([
            {
                "ID": a["id"],
                "Date": str(a["created_at"])[:16],
                "Sport": a["sport"],
                "Source": "Demo Simulation" if a.get("is_demo") else a.get("source_label"),
                "Status": a["status"].title(),
                "Overall": a["overall_score"],
                "Sprint (s)": a["sprint_time_s"],
                "Speed (m/s)": a["speed_mps"],
                "Jump (cm)": a["jump_height_cm"],
                "Agility": a["agility_score"],
                "Reaction (ms)": a["reaction_time_ms"],
                "Posture": a["posture_score"],
                "Fitness": a["fitness_score"],
                "Talent Tier": a.get("talent_tier") or "-",
            }
            for a in assessments
        ])
        st.plotly_chart(performance_trend_chart(assessments, "Your Multi-Metric Progress Report"), use_container_width=True)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button(
            "⬇️ Download My Performance Report (CSV)",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name=f"nexathlete_report_{user['username']}.csv",
            mime="text/csv",
            type="primary",
        )

    elif role == "coach":
        render_page_header(
            "Coach Analytics & Squad Reports",
            "Filter assessments by sport and status, inspect cohort trends, and export coach reports.",
            badge_text="COACH REPORTING SUITE",
            badge_class="nex-badge-green",
        )
        c1, c2 = st.columns(2)
        sport_filter = c1.selectbox("Filter by Sport", ["All"] + SPORTS, key="rep_coach_sport")
        status_filter = c2.selectbox("Filter by Status", ["All", "pending", "approved", "completed", "rejected"], key="rep_coach_status")

        athletes = list_athletes(sport=sport_filter)
        assessments = get_all_assessments(status=status_filter, sport=sport_filter)

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("Athletes in Scope", str(len(athletes)), sport_filter, accent="#00FF87")
        with k2:
            render_kpi_card("Assessments", str(len(assessments)), f"Status: {status_filter}", accent="#00D4FF")
        with k3:
            avg_score = sum(a["overall_score"] for a in assessments) / len(assessments) if assessments else 0.0
            render_kpi_card("Average Score", f"{avg_score:.1f}", "Out of 100", accent="#818CF8")
        with k4:
            real_ai = sum(1 for a in assessments if not a.get("is_demo"))
            render_kpi_card("AI-Measured", str(real_ai), f"{len(assessments) - real_ai} demo simulations", accent="#FFB800", sub_color="#FBBF24")

        col_l, col_r = st.columns(2)
        with col_l:
            st.plotly_chart(sport_distribution_chart(compute_sport_stats(athletes)), use_container_width=True)
        with col_r:
            st.plotly_chart(top_talent_bar_chart(athletes, "Squad Score Ranking"), use_container_width=True)

        if assessments:
            df = pd.DataFrame([
                {
                    "ID": a["id"],
                    "Athlete": a["student_name"],
                    "Sport": a["sport"],
                    "Date": str(a["created_at"])[:16],
                    "Status": a["status"].title(),
                    "Source": "Demo Simulation" if a.get("is_demo") else a.get("source_label"),
                    "Overall": a["overall_score"],
                    "Speed (m/s)": a["speed_mps"],
                    "Jump (cm)": a["jump_height_cm"],
                    "Agility": a["agility_score"],
                    "Posture": a["posture_score"],
                    "Fitness": a["fitness_score"],
                    "Coach": a.get("coach_name") or "-",
                }
                for a in assessments
            ])
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.download_button(
                "⬇️ Export Squad Assessments (CSV)",
                data=df.to_csv(index=False).encode("utf-8"),
                file_name=f"nexathlete_coach_report_{sport_filter.lower()}.csv",
                mime="text/csv",
                type="primary",
            )
        else:
            st.info("No assessments match the selected filters.")

    else:
        render_page_header(
            "Recruiter Performance & Pipeline Reports",
            "Analyze talent pool quality, shortlisted prospects, and recruitment conversion metrics.",
            badge_text="SCOUTING REPORTS",
            badge_class="nex-badge-purple",
        )
        athletes = list_athletes()
        shortlisted = get_shortlisted_athletes(user["id"])
        requests = get_recruitment_requests_for_recruiter(user["id"])

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("Available Talent", str(len(athletes)), "Across 6 sports", accent="#818CF8")
        with k2:
            render_kpi_card("Shortlisted", str(len(shortlisted)), "Saved prospects", accent="#00D4FF")
        with k3:
            render_kpi_card("Invites Sent", str(len(requests)), "Active pipeline", accent="#00FF87")
        with k4:
            accepted = sum(1 for r in requests if r["status"] == "accepted")
            render_kpi_card("Accepted Invites", str(accepted), "Ready for trials", accent="#FFB800", sub_color="#FBBF24")

        st.plotly_chart(sport_distribution_chart(compute_sport_stats(athletes), "Talent Distribution & Avg Score by Sport"), use_container_width=True)

        tab_pool, tab_short, tab_req = st.tabs(["Talent Pool CSV", "Shortlist CSV", "Recruitment Requests CSV"])
        with tab_pool:
            df_pool = pd.DataFrame([
                {
                    "Name": a["full_name"],
                    "Sport": a["selected_sport"],
                    "Age": a.get("age"),
                    "Location": a.get("location"),
                    "Eligibility": a.get("eligibility_status"),
                    "Overall Score": a.get("latest_score"),
                    "Fitness": a.get("latest_fitness"),
                    "Tier": a.get("talent_tier") or "-",
                    "Source": a.get("latest_source"),
                }
                for a in athletes
            ])
            st.dataframe(df_pool, use_container_width=True, hide_index=True)
            st.download_button("⬇️ Download Talent Pool Report", df_pool.to_csv(index=False).encode("utf-8"), "nexathlete_talent_pool.csv", "text/csv")

        with tab_short:
            if shortlisted:
                df_s = pd.DataFrame(shortlisted)[["full_name", "selected_sport", "age", "location", "priority", "latest_score", "tags", "notes"]]
                st.dataframe(df_s, use_container_width=True, hide_index=True)
                st.download_button("⬇️ Download Shortlist CSV", df_s.to_csv(index=False).encode("utf-8"), "nexathlete_shortlist.csv", "text/csv")
            else:
                st.info("No athletes shortlisted yet.")

        with tab_req:
            if requests:
                df_r = pd.DataFrame(requests)[["student_name", "sport", "program_name", "position_offered", "scholarship_tier", "status", "created_at"]]
                st.dataframe(df_r, use_container_width=True, hide_index=True)
                st.download_button("⬇️ Download Invites CSV", df_r.to_csv(index=False).encode("utf-8"), "nexathlete_recruitment_requests.csv", "text/csv")
            else:
                st.info("No recruitment invitations sent yet.")
