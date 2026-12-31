"""User registration form and validation backed by SQLite."""

from __future__ import annotations

import streamlit as st

from auth.security import validate_email, validate_password_strength, validate_username
from database.db import create_user, update_student_profile
from database.models import SECURITY_QUESTIONS, SPORTS


def render_registration_form() -> None:
    """Render the Create Account flow with role selection and password hashing."""
    st.markdown("### Create Your NEXATHLETE AI Account")
    st.caption("All passwords and security recovery answers are salted & hashed in SQLite.")

    with st.form("register_account_form", clear_on_submit=False):
        c1, c2 = st.columns(2)
        full_name = c1.text_input("Full Name *", placeholder="e.g., Rohan Verma")
        role_label = c2.selectbox("Register As *", ["Student", "Coach", "Recruiter"])

        username = c1.text_input("Username *", placeholder="3-32 chars (letters, digits, _ . -)")
        email = c2.text_input("Email Address *", placeholder="name@example.com")

        show_pw = st.checkbox("Show passwords", key="reg_show_pw")
        pw_type = "default" if show_pw else "password"
        password = c1.text_input("Password *", type=pw_type, placeholder="Min 8 chars, upper, lower, digit, symbol")
        confirm = c2.text_input("Confirm Password *", type=pw_type, placeholder="Re-enter password")

        primary_sport = st.selectbox("Primary Sport (used for Student profiles)", SPORTS)
        sec_q = st.selectbox("Forgot-Password Security Question *", SECURITY_QUESTIONS)
        sec_a = st.text_input("Security Answer *", type="password", placeholder="Remember this to recover your account")

        submitted = st.form_submit_button("Create Account", type="primary", use_container_width=True)

    if submitted:
        if not full_name.strip():
            st.error("Full name is required.")
            return
        if not validate_username(username):
            st.error("Username must be 3–32 characters using letters, numbers, `_`, `.`, or `-`.")
            return
        if not validate_email(email):
            st.error("Please enter a valid email address.")
            return
        if password != confirm:
            st.error("Passwords do not match.")
            return
        strong, msg = validate_password_strength(password)
        if not strong:
            st.error(msg)
            return
        if not sec_a.strip():
            st.error("Please provide a security answer for account recovery.")
            return

        role = role_label.lower()
        ok, message, user_id = create_user(
            username=username,
            email=email,
            password=password,
            role=role,
            full_name=full_name,
            reset_question=sec_q,
            reset_answer=sec_a,
        )
        if not ok:
            st.error(message)
            return

        if role == "student" and user_id:
            update_student_profile(
                user_id,
                {"selected_sport": primary_sport, "eligibility_status": "Eligible"},
            )

        st.success(f"{message} Registered as **{role_label}** (`{username}`). Switch to **Sign In** to log in!")
