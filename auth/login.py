"""Common professional login page with role-based auth, registration, and forgot password."""

from __future__ import annotations

import streamlit as st

from auth.register import render_registration_form
from auth.security import validate_password_strength
from components.cards import encode_image_base64
from database.db import (
    authenticate_user,
    get_user_for_reset,
    reset_password_with_security_answer,
)
from database.models import ASSETS_DIR


def _render_forgot_password() -> None:
    st.markdown("### Reset Your Password")
    st.caption("Verify your registered security question stored in SQLite to set a new password.")

    ident = st.text_input("Registered Username or Email", key="fp_ident", placeholder="e.g., student1 or user@email.com")
    if st.button("Find Account", key="fp_find_btn"):
        user = get_user_for_reset(ident)
        if not user:
            st.error("No account found matching that username or email.")
            st.session_state.pop("fp_user", None)
        else:
            st.session_state["fp_user"] = user

    fp_user = st.session_state.get("fp_user")
    if fp_user:
        if not fp_user.get("reset_question"):
            st.warning("This account has no recovery question configured.")
            return
        st.info(f"**Security Question:** {fp_user['reset_question']}")
        with st.form("fp_reset_form"):
            answer = st.text_input("Your Answer", type="password")
            show_new = st.checkbox("Show new password", key="fp_show_pw")
            pw_type = "default" if show_new else "password"
            new_pw = st.text_input("New Password", type=pw_type)
            confirm_pw = st.text_input("Confirm New Password", type=pw_type)
            do_reset = st.form_submit_button("Reset Password", type="primary", use_container_width=True)

        if do_reset:
            if new_pw != confirm_pw:
                st.error("New passwords do not match.")
                return
            strong, msg = validate_password_strength(new_pw)
            if not strong:
                st.error(msg)
                return
            ok, res_msg = reset_password_with_security_answer(fp_user["username"], answer, new_pw)
            if ok:
                st.success(res_msg)
                st.session_state.pop("fp_user", None)
            else:
                st.error(res_msg)


def render_login_page() -> None:
    """Render the unified dark sports-themed NEXATHLETE AI authentication page."""
    logo_jpg = ASSETS_DIR / "logo" / "nexathlete_logo.jpg"
    hero_jpg = ASSETS_DIR / "images" / "hero_sports.jpg"
    hero_svg = ASSETS_DIR / "images" / "hero_sports.svg"

    st.markdown(
        """
        <style>
            .auth-panel {
                background: linear-gradient(155deg, rgba(10, 20, 42, 0.94), rgba(5, 11, 24, 0.97));
                border: 1px solid rgba(0, 212, 255, 0.24);
                border-radius: 20px;
                padding: 24px 26px;
                box-shadow: 0 20px 50px rgba(0, 0, 0, 0.52);
            }
            .auth-feature {
                background: rgba(14, 29, 58, 0.6);
                border: 1px solid rgba(0, 255, 135, 0.18);
                border-radius: 12px;
                padding: 12px 14px;
                margin-bottom: 10px;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.15, 0.95], gap="large")

    # Left: Sports AI Showcase Hero
    with left:
        brand_c1, brand_c2 = st.columns([0.14, 0.86])
        with brand_c1:
            if logo_jpg.exists():
                st.image(str(logo_jpg), width=68)
        with brand_c2:
            st.markdown(
                """
                <div style="padding-top:4px;">
                    <div style="font-size:2.2rem;font-weight:900;line-height:1.05;
                                background:linear-gradient(90deg,#FFFFFF 0%,#00D4FF 52%,#00FF87 100%);
                                -webkit-background-clip:text;-webkit-text-fill-color:transparent;">
                        NEXATHLETE AI
                    </div>
                    <div style="font-size:0.86rem;color:#94A3B8;letter-spacing:0.14em;font-weight:600;margin-top:4px;">
                        AI-POWERED SPORTS TALENT ASSESSMENT & ROUTING PLATFORM
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
        if hero_jpg.exists():
            st.image(str(hero_jpg), use_container_width=True)
        elif hero_svg.exists():
            b64 = encode_image_base64(hero_svg)
            if b64:
                st.markdown(f'<img src="data:image/svg+xml;base64,{b64}" style="width:100%;border-radius:16px;"/>', unsafe_allow_html=True)

        f1, f2, f3 = st.columns(3)
        with f1:
            st.markdown(
                """<div class="auth-feature">
                    <div style="color:#00D4FF;font-weight:800;font-size:0.82rem;">POSE AI VISION</div>
                    <div style="color:#CBD5E1;font-size:0.78rem;margin-top:3px;">OpenCV & MediaPipe 33-point biomechanical tracking.</div>
                </div>""",
                unsafe_allow_html=True,
            )
        with f2:
            st.markdown(
                """<div class="auth-feature">
                    <div style="color:#00FF87;font-weight:800;font-size:0.82rem;">COACH COMMAND</div>
                    <div style="color:#CBD5E1;font-size:0.78rem;margin-top:3px;">Approvals, squad analytics & training plans.</div>
                </div>""",
                unsafe_allow_html=True,
            )
        with f3:
            st.markdown(
                """<div class="auth-feature">
                    <div style="color:#A5B4FC;font-weight:800;font-size:0.82rem;">TALENT ROUTING</div>
                    <div style="color:#CBD5E1;font-size:0.78rem;margin-top:3px;">Discovery filters, shortlists & trial invites.</div>
                </div>""",
                unsafe_allow_html=True,
            )

    # Right: Unified Login / Register / Forgot Password Panel
    with right:
        st.markdown('<div class="auth-panel">', unsafe_allow_html=True)
        tab_login, tab_reg, tab_forgot = st.tabs(["🔐 Sign In", "✨ Create Account", "🔑 Forgot Password"])

        with tab_login:
            st.markdown("### Welcome Back")
            st.caption("Select your role and sign in with your database-verified credentials.")

            selected_role = st.radio(
                "Select Role",
                options=["Student", "Coach", "Recruiter"],
                horizontal=True,
                key="login_role_select",
            )
            identifier = st.text_input("Username or Email", placeholder="e.g., student1", key="login_ident")
            show_password = st.checkbox("Show Password", value=False, key="login_show_pw")
            password = st.text_input(
                "Password",
                type="default" if show_password else "password",
                placeholder="Enter your password",
                key="login_password",
            )

            login_clicked = st.button("Login to Dashboard →", type="primary", use_container_width=True, key="login_submit")
            if login_clicked:
                ok, message, user_data = authenticate_user(
                    identifier=identifier,
                    password=password,
                    expected_role=selected_role.lower(),
                )
                if ok and user_data:
                    st.session_state["authenticated"] = True
                    st.session_state["user"] = user_data
                    st.session_state["role"] = user_data["role"]
                    st.session_state[f"nav_page_{user_data['role']}"] = "Dashboard"
                    st.success(f"Welcome, {user_data['full_name']}! Redirecting to {user_data['role'].title()} Dashboard...")
                    st.rerun()
                else:
                    st.error(message)

            with st.expander("📋 Demo Login Accounts (Stored Hashed in SQLite)"):
                st.markdown(
                    """
                    | Role | Username | Password |
                    |---|---|---|
                    | **Student** | `student1` | `Student@123` |
                    | **Coach** | `coach1` | `Coach@123` |
                    | **Recruiter** | `recruiter1` | `Recruiter@123` |
                    """
                )
                st.caption("Demo accounts are authenticated directly against PBKDF2-SHA256 hashes in SQLite.")

        with tab_reg:
            render_registration_form()

        with tab_forgot:
            _render_forgot_password()

        st.markdown("</div>", unsafe_allow_html=True)
