"""Main entry point for NEXATHLETE AI — AI-Powered Sports Talent Assessment & Routing Platform."""

from __future__ import annotations

import streamlit as st

from auth.login import render_login_page
from components.cards import inject_global_css
from components.sidebar import render_role_sidebar
from dashboards.coach_dashboard import render_coach_dashboard
from dashboards.recruiter_dashboard import render_recruiter_dashboard
from dashboards.student_dashboard import render_student_dashboard
from data.sample_data import seed_database
from database.db import get_user_by_id, init_db
from database.models import ASSETS_DIR, ROLE_COLORS


def _configure_page() -> None:
    logo_path = ASSETS_DIR / "logo" / "nexathlete_logo.jpg"
    st.set_page_config(
        page_title="NEXATHLETE AI — Sports Talent Platform",
        page_icon=str(logo_path) if logo_path.exists() else "⚡",
        layout="wide",
        initial_sidebar_state="expanded",
    )


@st.cache_resource
def _bootstrap_database() -> bool:
    """Initialize SQLite schema and idempotently seed demo accounts once per server start."""
    init_db()
    seed_database()
    return True


def main() -> None:
    _configure_page()
    _bootstrap_database()

    user = st.session_state.get("user")
    is_authenticated = bool(st.session_state.get("authenticated") and user)

    if not is_authenticated:
        inject_global_css(accent="#00D4FF")
        # Hide sidebar completely on the common login screen
        st.markdown(
            """
            <style>
                section[data-testid="stSidebar"] { display: none !important; }
                button[data-testid="stSidebarCollapseButton"] { display: none !important; }
            </style>
            """,
            unsafe_allow_html=True,
        )
        render_login_page()
        return

    # Re-validate user session directly against SQLite to guard against stale/tampered state
    db_user = get_user_by_id(int(user["id"]))
    if not db_user or not db_user.get("is_active"):
        st.session_state.clear()
        st.error("Your session expired or your account is no longer active. Please sign in again.")
        render_login_page()
        return

    st.session_state["user"] = db_user
    role = db_user["role"]
    accent = db_user.get("theme_accent") or ROLE_COLORS.get(role, "#00D4FF")
    inject_global_css(accent=accent)

    active_page = render_role_sidebar(db_user)

    # Strict role-based dashboard isolation
    if role == "student":
        render_student_dashboard(db_user, active_page)
    elif role == "coach":
        render_coach_dashboard(db_user, active_page)
    elif role == "recruiter":
        render_recruiter_dashboard(db_user, active_page)
    else:
        st.session_state.clear()
        st.error("Unauthorized role detected. Please sign in again.")
        render_login_page()


if __name__ == "__main__":
    main()
