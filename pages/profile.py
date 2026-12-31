"""Role-aware Profile Management page for Student, Coach, and Recruiter."""

from __future__ import annotations

from pathlib import Path
from typing import Dict

import streamlit as st

from auth.security import sanitize_filename
from components.cards import render_page_header, render_status_badge
from database.db import (
    get_role_profile,
    update_coach_profile,
    update_recruiter_profile,
    update_student_profile,
)
from database.models import (
    ELIGIBILITY_STATUSES,
    EXPERIENCE_LEVELS,
    SPORTS,
    UPLOADS_DIR,
)


def _save_profile_photo(user_id: int, uploaded_file) -> str:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = sanitize_filename(uploaded_file.name)
    target = UPLOADS_DIR / f"user_{user_id}_{safe_name}"
    target.write_bytes(uploaded_file.getvalue())
    return str(target)


def _render_avatar(profile: Dict, full_name: str, accent: str) -> None:
    photo = profile.get("photo_path")
    if photo and Path(photo).exists():
        st.image(photo, width=148)
    else:
        initials = "".join([part[0].upper() for part in (full_name or "U").split()[:2]]) or "NA"
        st.markdown(
            f"""
            <div style="width:128px;height:128px;border-radius:50%;
                        background:linear-gradient(135deg,{accent}44,#0F172A);
                        border:2px solid {accent};display:flex;align-items:center;
                        justify-content:center;font-size:2.4rem;font-weight:800;color:#FFFFFF;
                        margin-bottom:10px;">
                {initials}
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_profile_page(user: Dict) -> None:
    role = user["role"]
    user_id = user["id"]
    profile = get_role_profile(user_id, role)

    if role == "student":
        render_page_header(
            "My Athlete Profile",
            "Keep your physical, sport, and achievement details updated to unlock accurate AI benchmarks and recruiter discovery.",
            badge_text=f"Profile Completion: {int(profile.get('profile_completion') or 0)}%",
            badge_class="nex-badge-blue",
        )
        col_pic, col_form = st.columns([0.32, 0.68], gap="large")
        with col_pic:
            _render_avatar(profile, profile.get("full_name", user["full_name"]), "#00D4FF")
            st.markdown(render_status_badge(profile.get("eligibility_status") or "Eligible"), unsafe_allow_html=True)
            st.progress(int(profile.get("profile_completion") or 0) / 100.0)
            st.caption(f"Completion: **{int(profile.get('profile_completion') or 0)}%**")
            if profile.get("height_cm") and profile.get("weight_kg"):
                h_m = float(profile["height_cm"]) / 100.0
                bmi = float(profile["weight_kg"]) / (h_m * h_m)
                st.metric("Athlete BMI", f"{bmi:.1f}")
            new_photo = st.file_uploader("Upload Profile Photo", type=["jpg", "jpeg", "png"], key="stu_photo_up")

        with col_form:
            with st.form("student_profile_form"):
                c1, c2 = st.columns(2)
                full_name = c1.text_input("Full Name", value=profile.get("full_name") or user["full_name"])
                age = c2.number_input("Age", min_value=10, max_value=50, value=int(profile.get("age") or 18))

                gender_opts = ["Male", "Female", "Non-binary", "Prefer not to say"]
                g_idx = gender_opts.index(profile["gender"]) if profile.get("gender") in gender_opts else 0
                gender = c1.selectbox("Gender", gender_opts, index=g_idx)
                location = c2.text_input("Location (City / State)", value=profile.get("location") or "")

                height_cm = c1.number_input("Height (cm)", 120.0, 235.0, float(profile.get("height_cm") or 175.0), 0.5)
                weight_kg = c2.number_input("Weight (kg)", 30.0, 150.0, float(profile.get("weight_kg") or 68.0), 0.5)

                s_idx = SPORTS.index(profile["selected_sport"]) if profile.get("selected_sport") in SPORTS else 0
                selected_sport = c1.selectbox("Selected Sport", SPORTS, index=s_idx)

                e_idx = EXPERIENCE_LEVELS.index(profile["experience_level"]) if profile.get("experience_level") in EXPERIENCE_LEVELS else 1
                experience_level = c2.selectbox("Experience Level", EXPERIENCE_LEVELS, index=e_idx)

                position = c1.text_input("Preferred Position / Event", value=profile.get("position") or "")
                el_idx = ELIGIBILITY_STATUSES.index(profile["eligibility_status"]) if profile.get("eligibility_status") in ELIGIBILITY_STATUSES else 0
                eligibility_status = c2.selectbox("Recruitment Eligibility", ELIGIBILITY_STATUSES, index=el_idx)

                achievements = st.text_area("Achievements & Awards", value=profile.get("achievements") or "", height=90)
                bio = st.text_area("Short Athletic Bio", value=profile.get("bio") or "", height=80)
                save_btn = st.form_submit_button("💾 Save Athlete Profile", type="primary", use_container_width=True)

            if save_btn:
                photo_path = profile.get("photo_path")
                if new_photo is not None:
                    photo_path = _save_profile_photo(user_id, new_photo)
                pct = update_student_profile(
                    user_id,
                    {
                        "age": age,
                        "gender": gender,
                        "location": location.strip(),
                        "height_cm": height_cm,
                        "weight_kg": weight_kg,
                        "selected_sport": selected_sport,
                        "experience_level": experience_level,
                        "position": position.strip(),
                        "achievements": achievements.strip(),
                        "bio": bio.strip(),
                        "photo_path": photo_path,
                        "eligibility_status": eligibility_status,
                    },
                    full_name=full_name,
                )
                st.session_state["user"]["full_name"] = full_name.strip()
                st.success(f"Profile saved to SQLite! Completion is now **{pct}%**.")
                st.rerun()

    elif role == "coach":
        render_page_header(
            "Coach Profile",
            "Manage your specialization, certifications, and academy affiliation visible to athletes.",
            badge_text="COACH CREDENTIALS",
            badge_class="nex-badge-green",
        )
        col_pic, col_form = st.columns([0.3, 0.7], gap="large")
        with col_pic:
            _render_avatar(profile, profile.get("full_name", user["full_name"]), "#00FF87")
            new_photo = st.file_uploader("Upload Coach Photo", type=["jpg", "jpeg", "png"], key="coach_photo_up")
        with col_form:
            with st.form("coach_profile_form"):
                c1, c2 = st.columns(2)
                full_name = c1.text_input("Full Name", value=profile.get("full_name") or user["full_name"])
                age = c2.number_input("Age", 20, 75, int(profile.get("age") or 35))
                gender_opts = ["Male", "Female", "Non-binary", "Prefer not to say"]
                g_idx = gender_opts.index(profile["gender"]) if profile.get("gender") in gender_opts else 0
                gender = c1.selectbox("Gender", gender_opts, index=g_idx)
                location = c2.text_input("Location", value=profile.get("location") or "")
                s_idx = SPORTS.index(profile["specialization_sport"]) if profile.get("specialization_sport") in SPORTS else 0
                spec_sport = c1.selectbox("Specialization Sport", SPORTS, index=s_idx)
                exp_yrs = c2.number_input("Years of Experience", 0, 50, int(profile.get("experience_years") or 5))
                org = st.text_input("Academy / Organization", value=profile.get("organization") or "")
                certs = st.text_input("Certifications", value=profile.get("certifications") or "")
                bio = st.text_area("Coaching Philosophy & Bio", value=profile.get("bio") or "", height=100)
                save_btn = st.form_submit_button("💾 Save Coach Profile", type="primary", use_container_width=True)

            if save_btn:
                photo_path = profile.get("photo_path")
                if new_photo is not None:
                    photo_path = _save_profile_photo(user_id, new_photo)
                update_coach_profile(
                    user_id,
                    {
                        "age": age,
                        "gender": gender,
                        "location": location.strip(),
                        "specialization_sport": spec_sport,
                        "experience_years": exp_yrs,
                        "organization": org.strip(),
                        "certifications": certs.strip(),
                        "bio": bio.strip(),
                        "photo_path": photo_path,
                    },
                    full_name=full_name,
                )
                st.session_state["user"]["full_name"] = full_name.strip()
                st.success("Coach profile updated in SQLite.")
                st.rerun()

    else:
        render_page_header(
            "Recruiter Profile",
            "Configure your scouting organization, target sports, and minimum score threshold.",
            badge_text="RECRUITER IDENTITY",
            badge_class="nex-badge-purple",
        )
        col_pic, col_form = st.columns([0.3, 0.7], gap="large")
        with col_pic:
            _render_avatar(profile, profile.get("full_name", user["full_name"]), "#818CF8")
            new_photo = st.file_uploader("Upload Recruiter Photo", type=["jpg", "jpeg", "png"], key="rec_photo_up")
        with col_form:
            with st.form("recruiter_profile_form"):
                c1, c2 = st.columns(2)
                full_name = c1.text_input("Full Name", value=profile.get("full_name") or user["full_name"])
                designation = c2.text_input("Designation / Role", value=profile.get("designation") or "")
                org = c1.text_input("Organization / Club", value=profile.get("organization") or "")
                location = c2.text_input("Headquarters Location", value=profile.get("location") or "")
                sports_focus = c1.text_input("Sports Focus", value=profile.get("sports_focus") or "Football, Athletics")
                min_score = c2.slider("Target Min Performance Score", 40.0, 95.0, float(profile.get("min_score_threshold") or 75.0), 1.0)
                phone = st.text_input("Contact Phone", value=profile.get("contact_phone") or "")
                bio = st.text_area("Scouting Focus & Bio", value=profile.get("bio") or "", height=100)
                save_btn = st.form_submit_button("💾 Save Recruiter Profile", type="primary", use_container_width=True)

            if save_btn:
                photo_path = profile.get("photo_path")
                if new_photo is not None:
                    photo_path = _save_profile_photo(user_id, new_photo)
                update_recruiter_profile(
                    user_id,
                    {
                        "designation": designation.strip(),
                        "organization": org.strip(),
                        "location": location.strip(),
                        "sports_focus": sports_focus.strip(),
                        "min_score_threshold": min_score,
                        "contact_phone": phone.strip(),
                        "bio": bio.strip(),
                        "photo_path": photo_path,
                    },
                    full_name=full_name,
                )
                st.session_state["user"]["full_name"] = full_name.strip()
                st.success("Recruiter profile updated in SQLite.")
                st.rerun()
