"""Account Settings, Password Update, and Recovery Configuration page."""

from __future__ import annotations

from typing import Dict

import streamlit as st

from auth.security import validate_email, validate_password_strength
from components.cards import render_page_header
from database.db import (
    change_user_password,
    get_user_by_id,
    update_security_qa,
    update_user_settings,
)
from database.models import SECURITY_QUESTIONS


def render_settings_page(user: Dict) -> None:
    fresh_user = get_user_by_id(user["id"]) or user
    render_page_header(
        "Account & Platform Settings",
        "Manage notification preferences, security credentials, and account recovery options.",
        badge_text=f"ROLE: {fresh_user['role'].upper()}",
        badge_class="nex-badge-blue",
    )

    tab_pref, tab_sec, tab_info = st.tabs(["⚙️ Preferences", "🔐 Security & Password", "ℹ️ Session & Account"])

    with tab_pref:
        with st.form("prefs_form"):
            c1, c2 = st.columns(2)
            full_name = c1.text_input("Display Name", value=fresh_user.get("full_name") or "")
            email = c2.text_input("Email Address", value=fresh_user.get("email") or "")
            accent_opts = {
                "Electric Blue": "#00D4FF",
                "Neon Green": "#00FF87",
                "Cyber Indigo": "#818CF8",
                "Solar Amber": "#FFB800",
            }
            current_accent = fresh_user.get("theme_accent") or "#00D4FF"
            cur_name = next((k for k, v in accent_opts.items() if v == current_accent), "Electric Blue")
            accent_label = st.selectbox("Dashboard Accent Color", list(accent_opts.keys()), index=list(accent_opts.keys()).index(cur_name))
            notif = st.toggle("Enable In-App Notifications", value=bool(fresh_user.get("notifications_enabled", 1)))
            email_alerts = st.toggle("Enable Assessment & Invite Alerts", value=bool(fresh_user.get("email_alerts", 1)))
            save_pref = st.form_submit_button("💾 Save Preferences", type="primary")

        if save_pref:
            if not validate_email(email):
                st.error("Please enter a valid email address.")
            elif not full_name.strip():
                st.error("Display name cannot be empty.")
            else:
                ok, msg = update_user_settings(
                    user_id=user["id"],
                    full_name=full_name,
                    email=email,
                    notifications_enabled=notif,
                    email_alerts=email_alerts,
                    theme_accent=accent_opts[accent_label],
                )
                if ok:
                    st.session_state["user"]["full_name"] = full_name.strip()
                    st.session_state["user"]["email"] = email.strip().lower()
                    st.session_state["user"]["theme_accent"] = accent_opts[accent_label]
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    with tab_sec:
        st.markdown("#### Change Password")
        with st.form("change_pw_form"):
            cur_pw = st.text_input("Current Password", type="password")
            new_pw = st.text_input("New Password", type="password")
            conf_pw = st.text_input("Confirm New Password", type="password")
            btn_pw = st.form_submit_button("Update Password", type="primary")

        if btn_pw:
            if new_pw != conf_pw:
                st.error("New passwords do not match.")
            else:
                strong, msg = validate_password_strength(new_pw)
                if not strong:
                    st.error(msg)
                else:
                    ok, upd_msg = change_user_password(user["id"], cur_pw, new_pw)
                    if ok:
                        st.success(upd_msg)
                    else:
                        st.error(upd_msg)

        st.markdown("---")
        st.markdown("#### Update Forgot-Password Recovery Question")
        with st.form("recovery_qa_form"):
            cur_q = fresh_user.get("reset_question")
            q_idx = SECURITY_QUESTIONS.index(cur_q) if cur_q in SECURITY_QUESTIONS else 0
            q_sel = st.selectbox("Security Question", SECURITY_QUESTIONS, index=q_idx)
            q_ans = st.text_input("New Security Answer", type="password")
            btn_qa = st.form_submit_button("Save Recovery Question")

        if btn_qa:
            ok, qa_msg = update_security_qa(user["id"], q_sel, q_ans)
            if ok:
                st.success(qa_msg)
            else:
                st.error(qa_msg)

    with tab_info:
        st.markdown(
            f"""
            <div class="nex-card">
                <p><strong>Username:</strong> <code>{fresh_user.get('username')}</code></p>
                <p><strong>Role:</strong> <code>{fresh_user.get('role').title()}</code></p>
                <p><strong>Account Created:</strong> {fresh_user.get('created_at')}</p>
                <p><strong>Last Login:</strong> {fresh_user.get('last_login') or 'Current Session'}</p>
                <p><strong>Security Hashing:</strong> PBKDF2-HMAC-SHA256 (260,000 iterations + per-user salt)</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
