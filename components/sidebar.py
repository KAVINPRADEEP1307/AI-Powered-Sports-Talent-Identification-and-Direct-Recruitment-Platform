"""Role-specific sidebar navigation component for NEXATHLETE AI."""

from __future__ import annotations

from typing import Dict, List

import streamlit as st

from database.models import ASSETS_DIR, ROLE_COLORS, ROLE_LABELS

ROLE_MENUS: Dict[str, List[str]] = {
    "student": [
        "Dashboard",
        "My Profile",
        "Sports Assessment",
        "My Performance",
        "AI Analysis",
        "Coach Feedback",
        "Recruitment Opportunities",
        "Settings",
    ],
    "coach": [
        "Dashboard",
        "My Profile",
        "Athlete Management",
        "Athlete Assessment",
        "Performance Monitoring",
        "Feedback",
        "Training Recommendations",
        "Reports",
        "Settings",
    ],
    "recruiter": [
        "Dashboard",
        "My Profile",
        "Discover Athletes",
        "Top Talent",
        "Athlete Profiles",
        "Shortlisted Athletes",
        "Recruitment Requests",
        "Performance Reports",
        "Settings",
    ],
}

MENU_ICONS = {
    "Dashboard": "📊",
    "My Profile": "👤",
    "Sports Assessment": "🎯",
    "My Performance": "📈",
    "AI Analysis": "🤖",
    "Coach Feedback": "💬",
    "Recruitment Opportunities": "🏆",
    "Athlete Management": "👥",
    "Athlete Assessment": "🎥",
    "Performance Monitoring": "📡",
    "Feedback": "📝",
    "Training Recommendations": "🏋️",
    "Reports": "📑",
    "Discover Athletes": "🔎",
    "Top Talent": "⭐",
    "Athlete Profiles": "🗂️",
    "Shortlisted Athletes": "📌",
    "Recruitment Requests": "📨",
    "Performance Reports": "📑",
    "Settings": "⚙️",
}


def logout_user() -> None:
    """Clear authenticated session state cleanly and rerun to login."""
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.rerun()


def render_role_sidebar(user: Dict) -> str:
    """Render sidebar customized for the logged-in user's role and return active page name."""
    role = user["role"]
    accent = ROLE_COLORS.get(role, "#00D4FF")
    role_label = ROLE_LABELS.get(role, role.title())
    menu = ROLE_MENUS[role]

    logo_jpg = ASSETS_DIR / "logo" / "nexathlete_logo.jpg"
    logo_svg = ASSETS_DIR / "logo" / "nexathlete_logo.svg"

    with st.sidebar:
        top_c1, top_c2 = st.columns([0.34, 0.66])
        with top_c1:
            if logo_jpg.exists():
                st.image(str(logo_jpg), width=52)
            elif logo_svg.exists():
                st.image(str(logo_svg), width=52)
        with top_c2:
            st.markdown(
                f"""
                <div style="padding-top:4px;">
                    <div style="font-size:1.05rem;font-weight:800;color:#FFFFFF;line-height:1.1;">NEXATHLETE <span style="color:{accent};">AI</span></div>
                    <div style="font-size:0.68rem;color:#94A3B8;letter-spacing:0.08em;margin-top:2px;">TALENT PLATFORM</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown(
            f"""
            <div style="background:rgba(15,29,56,0.68);border:1px solid {accent}55;border-radius:12px;
                        padding:11px 13px;margin:12px 0 14px 0;">
                <div style="font-size:0.68rem;font-weight:700;color:{accent};text-transform:uppercase;letter-spacing:0.1em;">
                    {role_label} Portal
                </div>
                <div style="font-size:0.96rem;font-weight:700;color:#F8FAFC;margin-top:2px;">
                    {user['full_name']}
                </div>
                <div style="font-size:0.76rem;color:#94A3B8;">@{user['username']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        nav_key = f"nav_page_{role}"
        if nav_key not in st.session_state or st.session_state[nav_key] not in menu:
            st.session_state[nav_key] = "Dashboard"

        selected = st.radio(
            "Navigation",
            options=menu,
            index=menu.index(st.session_state[nav_key]),
            format_func=lambda item: f"{MENU_ICONS.get(item, '•')}  {item}",
            label_visibility="collapsed",
            key=nav_key,
        )

        st.markdown("<hr style='border-color:rgba(148,163,184,0.16);margin:14px 0;'/>", unsafe_allow_html=True)
        if st.button("🚪 Logout", use_container_width=True, key=f"logout_{role}"):
            logout_user()

        st.markdown(
            """
            <div style="font-size:0.7rem;color:#64748B;text-align:center;margin-top:14px;">
                NEXATHLETE AI • Role-Secured Session
            </div>
            """,
            unsafe_allow_html=True,
        )

    return selected
