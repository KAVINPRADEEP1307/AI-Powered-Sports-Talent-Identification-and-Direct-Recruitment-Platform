"""Interactive AI Sports Assessment workflow (Camera, Video Upload, and Demo Mode)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import pandas as pd
import plotly.express as px
import streamlit as st

from database.db import create_assessment_with_result, get_role_profile
from database.models import SPORTS
from modules.performance import compute_performance_bundle, generate_demo_metrics
from modules.pose_detection import (
    analyze_image_bytes,
    analyze_video_bytes,
    get_ai_backend_status,
    render_pose_diagram_placeholder,
)


def _render_result_banner(source_label: str, is_demo: bool) -> None:
    if is_demo:
        st.markdown(
            f"""
            <div style="background:rgba(255,184,0,0.12);border:1px solid #FFB800;border-radius:12px;
                        padding:10px 16px;margin:8px 0 14px 0;">
                <strong style="color:#FFB800;">🟠 {source_label.upper()}</strong>
                <span style="color:#E2E8F0;margin-left:8px;font-size:0.9rem;">
                    These figures are simulated/estimated for demonstration and are clearly separated from real AI camera measurements.
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"""
            <div style="background:rgba(0,255,135,0.11);border:1px solid #00FF87;border-radius:12px;
                        padding:10px 16px;margin:8px 0 14px 0;">
                <strong style="color:#00FF87;">🟢 {source_label.upper()}</strong>
                <span style="color:#E2E8F0;margin-left:8px;font-size:0.9rem;">
                    Real body pose landmarks and joint angles extracted directly via OpenCV + MediaPipe.
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_assessment_module(
    student_id: int,
    actor_role: str = "student",
    coach_id: Optional[int] = None,
    athlete_options: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """Render the full AI Sports Assessment interface for students or coaches."""
    backend = get_ai_backend_status()
    st.markdown(
        f"""
        <div class="nex-card" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;">
            <div>
                <div style="font-size:0.78rem;color:#94A3B8;text-transform:uppercase;letter-spacing:1px;">Vision AI Runtime</div>
                <div style="font-size:1.05rem;font-weight:700;color:#F1F5F9;">{backend['label']}</div>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
                <span class="nex-badge {'nex-badge-green' if backend['cv2'] else 'nex-badge-amber'}">
                    OpenCV: {'READY' if backend['cv2'] else 'MISSING'}
                </span>
                <span class="nex-badge {'nex-badge-green' if backend['mediapipe_solutions'] else 'nex-badge-amber'}">
                    MediaPipe Pose: {'READY' if backend['mediapipe_solutions'] else 'FALLBACK'}
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    target_student_id = student_id
    if actor_role == "coach" and athlete_options:
        option_map = {
            f"{a['full_name']} ({a['selected_sport']} • {a.get('location') or 'N/A'})": a["user_id"]
            for a in athlete_options
        }
        chosen_label = st.selectbox("Select Athlete to Assess", list(option_map.keys()))
        target_student_id = option_map[chosen_label]

    student_profile = get_role_profile(target_student_id, "student")
    default_sport = student_profile.get("selected_sport") if student_profile.get("selected_sport") in SPORTS else SPORTS[0]
    default_level = student_profile.get("experience_level") or "State Level"

    tab_cam, tab_upload, tab_demo = st.tabs([
        "📷 Live Camera Pose Analysis",
        "🎬 Upload Video / Photo (AI)",
        "🧪 Demo Assessment Mode",
    ])

    # ------------------------------------------------------------------
    # TAB 1: Camera Snapshot Pose Capture
    # ------------------------------------------------------------------
    with tab_cam:
        st.caption("Capture a live full-body pose frame using your webcam for real-time joint angle and posture evaluation.")
        col_c1, col_c2 = st.columns([1.2, 1])
        with col_c1:
            cam_photo = st.camera_input("Capture Athlete Frame", key=f"cam_{actor_role}_{target_student_id}")
        with col_c2:
            cam_sport = st.selectbox("Assessment Sport", SPORTS, index=SPORTS.index(default_sport), key="cam_sport")
            cam_sprint = st.number_input("Sprint 30m Time (s)", 3.2, 7.0, 4.15, 0.05, key="cam_sprint")
            cam_speed = st.number_input("Top Speed (m/s)", 4.5, 11.0, 7.8, 0.1, key="cam_speed")
            cam_jump = st.number_input("Vertical Jump (cm)", 20.0, 110.0, 60.0, 1.0, key="cam_jump")
            cam_agility = st.slider("Agility Drill Score", 40, 100, 82, key="cam_agility")
            cam_react = st.number_input("Reaction Time (ms)", 130, 400, 205, 5, key="cam_react")
            cam_fitness = st.slider("Fitness / Stamina Score", 40, 100, 84, key="cam_fitness")

        if cam_photo is not None:
            analysis = analyze_image_bytes(cam_photo.getvalue())
            _render_result_banner(analysis["source_label"], analysis["is_demo"])
            if analysis.get("annotated_rgb") is not None:
                st.image(analysis["annotated_rgb"], caption=analysis["source_label"], use_container_width=True)
            for obs in analysis.get("observations", []):
                st.markdown(f"- {obs}")

            if analysis.get("joint_angles"):
                st.json(analysis["joint_angles"])

            posture_val = float(analysis.get("metrics", {}).get("posture_score") or 80.0)
            if st.button("💾 Save Camera Assessment to Database", type="primary", key="save_cam_btn"):
                bundle = compute_performance_bundle(
                    sport=cam_sport,
                    sprint_time_s=cam_sprint,
                    speed_mps=cam_speed,
                    jump_height_cm=cam_jump,
                    agility_score=cam_agility,
                    reaction_time_ms=cam_react,
                    posture_score=posture_val,
                    fitness_score=cam_fitness,
                    is_demo=analysis["is_demo"],
                )
                status = "completed" if actor_role == "coach" else "pending"
                aid = create_assessment_with_result(
                    {
                        "student_id": target_student_id,
                        "coach_id": coach_id,
                        "sport": cam_sport,
                        "assessment_type": "ai_camera" if not analysis["is_demo"] else "demo",
                        "sprint_time_s": cam_sprint,
                        "speed_mps": cam_speed,
                        "jump_height_cm": cam_jump,
                        "agility_score": cam_agility,
                        "reaction_time_ms": cam_react,
                        "posture_score": posture_val,
                        "fitness_score": cam_fitness,
                        "overall_score": bundle["overall_score"],
                        "status": status,
                        "is_demo": analysis["is_demo"],
                        "source_label": analysis["source_label"],
                        "joint_angles": analysis.get("joint_angles", {}),
                        "notes": "Live webcam frame pose analysis.",
                    },
                    bundle,
                )
                st.success(f"Assessment #{aid} saved! Overall Score: **{bundle['overall_score']}/100** ({analysis['source_label']}).")

    # ------------------------------------------------------------------
    # TAB 2: Upload Video / Image Analysis
    # ------------------------------------------------------------------
    with tab_upload:
        st.caption("Upload an athlete photo (`.jpg`, `.png`) or training clip (`.mp4`, `.mov`, `.avi`) for pose tracking, joint angle curves, and jump estimation.")
        up_sport = st.selectbox("Sport Discipline", SPORTS, index=SPORTS.index(default_sport), key="up_sport")
        uploaded = st.file_uploader(
            "Upload Athlete Photo or Video",
            type=["jpg", "jpeg", "png", "mp4", "mov", "avi", "mkv"],
            key=f"up_file_{actor_role}_{target_student_id}",
        )

        if uploaded is not None:
            ext = "." + uploaded.name.split(".")[-1].lower()
            is_video = ext in (".mp4", ".mov", ".avi", ".mkv")

            if st.button("⚡ Run AI Pose & Movement Analysis", type="primary", key="run_upload_ai"):
                with st.spinner("Processing frames with OpenCV & MediaPipe Pose..."):
                    if is_video:
                        result = analyze_video_bytes(uploaded.getvalue(), suffix=ext)
                    else:
                        result = analyze_image_bytes(uploaded.getvalue())
                st.session_state["last_upload_analysis"] = result
                st.session_state["last_upload_name"] = uploaded.name
                st.session_state["last_upload_is_video"] = is_video

            result = st.session_state.get("last_upload_analysis")
            if result:
                _render_result_banner(result["source_label"], result["is_demo"])
                st.info(result["message"])

                if result.get("annotated_rgb") is not None:
                    st.image(result["annotated_rgb"], caption=result["source_label"], use_container_width=True)
                elif result.get("keyframes_rgb"):
                    cols = st.columns(len(result["keyframes_rgb"]))
                    for i, kf in enumerate(result["keyframes_rgb"]):
                        cols[i].image(kf, caption=f"Keyframe {i + 1}", use_container_width=True)

                if result.get("angle_series"):
                    df_ang = pd.DataFrame(result["angle_series"])
                    fig = px.line(
                        df_ang,
                        x="time_s",
                        y=["left_knee", "right_knee", "torso_lean"],
                        title="Joint Angle Trajectory Across Video Frames",
                        color_discrete_sequence=["#00FF87", "#00D4FF", "#FFB800"],
                    )
                    fig.update_layout(
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(12,21,42,0.55)",
                        font_color="#E2E8F0",
                        xaxis_title="Time (s)",
                        yaxis_title="Angle (degrees)",
                    )
                    st.plotly_chart(fig, use_container_width=True)

                obs_col, ang_col = st.columns(2)
                with obs_col:
                    st.markdown("**Movement Observations**")
                    for obs in result.get("observations", []):
                        st.markdown(f"- {obs}")
                with ang_col:
                    if result.get("joint_angles"):
                        st.markdown("**Extracted Joint Angles (°)**")
                        st.json(result["joint_angles"])

                det_metrics = result.get("metrics") or {}
                sprint_v = float(det_metrics.get("sprint_time_s") or 4.18)
                speed_v = float(det_metrics.get("speed_mps") or 7.7)
                jump_v = float(det_metrics.get("jump_height_cm") or 58.0)
                agility_v = float(det_metrics.get("agility_score") or 82.0)
                react_v = float(det_metrics.get("reaction_time_ms") or 208.0)
                posture_v = float(det_metrics.get("posture_score") or 82.0)
                fitness_v = float(det_metrics.get("fitness_score") or 83.0)

                if st.button("💾 Save AI Upload Assessment", type="primary", key="save_upload_ai"):
                    bundle = compute_performance_bundle(
                        sport=up_sport,
                        sprint_time_s=sprint_v,
                        speed_mps=speed_v,
                        jump_height_cm=jump_v,
                        agility_score=agility_v,
                        reaction_time_ms=react_v,
                        posture_score=posture_v,
                        fitness_score=fitness_v,
                        is_demo=result["is_demo"],
                    )
                    status = "completed" if actor_role == "coach" else "pending"
                    aid = create_assessment_with_result(
                        {
                            "student_id": target_student_id,
                            "coach_id": coach_id,
                            "sport": up_sport,
                            "assessment_type": "ai_upload" if not result["is_demo"] else "demo",
                            "sprint_time_s": sprint_v,
                            "speed_mps": speed_v,
                            "jump_height_cm": jump_v,
                            "agility_score": agility_v,
                            "reaction_time_ms": react_v,
                            "posture_score": posture_v,
                            "fitness_score": fitness_v,
                            "overall_score": bundle["overall_score"],
                            "status": status,
                            "is_demo": result["is_demo"],
                            "source_label": result["source_label"],
                            "joint_angles": result.get("joint_angles", {}),
                            "notes": f"Uploaded media assessment: {st.session_state.get('last_upload_name', '')}",
                            "video_name": st.session_state.get("last_upload_name", ""),
                        },
                        bundle,
                    )
                    st.success(f"Saved Assessment #{aid} — Score: **{bundle['overall_score']}/100** ({result['source_label']}).")

    # ------------------------------------------------------------------
    # TAB 3: Demo Assessment Mode (Clearly Marked!)
    # ------------------------------------------------------------------
    with tab_demo:
        _render_result_banner("Demo Simulation Mode", is_demo=True)
        c1, c2 = st.columns([1.15, 1])

        with c1:
            demo_sport = st.selectbox("Sport", SPORTS, index=SPORTS.index(default_sport), key="demo_sport")
            if st.button("🎲 Generate Realistic Sample Metrics", key="gen_demo_btn"):
                st.session_state["demo_metrics_vals"] = generate_demo_metrics(demo_sport, default_level)

            defaults = st.session_state.get("demo_metrics_vals") or generate_demo_metrics(demo_sport, default_level, seed=42)
            with st.form(f"demo_form_{actor_role}_{target_student_id}"):
                col_a, col_b = st.columns(2)
                sprint_t = col_a.number_input("Sprint 30m (s)", 3.2, 6.5, float(defaults["sprint_time_s"]), 0.05)
                speed_m = col_b.number_input("Top Speed (m/s)", 4.5, 10.5, float(defaults["speed_mps"]), 0.1)
                jump_cm = col_a.number_input("Vertical Jump (cm)", 25.0, 105.0, float(defaults["jump_height_cm"]), 0.5)
                agility_s = col_b.slider("Agility Score", 40.0, 100.0, float(defaults["agility_score"]), 0.5)
                react_ms = col_a.number_input("Reaction Time (ms)", 135.0, 380.0, float(defaults["reaction_time_ms"]), 1.0)
                posture_s = col_b.slider("Body Posture Score", 40.0, 100.0, float(defaults["posture_score"]), 0.5)
                fitness_s = st.slider("Overall Fitness Score", 40.0, 100.0, float(defaults["fitness_score"]), 0.5)
                notes = st.text_area("Assessment Notes", placeholder="e.g., Simulated indoor speed & jump combine baseline.")
                submitted = st.form_submit_button("💾 Save Demo Assessment", type="primary", use_container_width=True)

            if submitted:
                bundle = compute_performance_bundle(
                    sport=demo_sport,
                    sprint_time_s=sprint_t,
                    speed_mps=speed_m,
                    jump_height_cm=jump_cm,
                    agility_score=agility_s,
                    reaction_time_ms=react_ms,
                    posture_score=posture_s,
                    fitness_score=fitness_s,
                    is_demo=True,
                )
                sim_angles = {
                    "left_knee": round(140 + (posture_s - 75) * 0.4, 1),
                    "right_knee": round(139 + (posture_s - 75) * 0.4, 1),
                    "hip": 168.0,
                    "torso_lean": round(max(4.0, 16.0 - (posture_s - 65) * 0.25), 1),
                    "left_shoulder": 95.0,
                }
                status = "completed" if actor_role == "coach" else "pending"
                aid = create_assessment_with_result(
                    {
                        "student_id": target_student_id,
                        "coach_id": coach_id,
                        "sport": demo_sport,
                        "assessment_type": "demo",
                        "sprint_time_s": sprint_t,
                        "speed_mps": speed_m,
                        "jump_height_cm": jump_cm,
                        "agility_score": agility_s,
                        "reaction_time_ms": react_ms,
                        "posture_score": posture_s,
                        "fitness_score": fitness_s,
                        "overall_score": bundle["overall_score"],
                        "status": status,
                        "is_demo": True,
                        "source_label": "Demo Simulation",
                        "joint_angles": sim_angles,
                        "notes": notes or "Simulated demo assessment submitted via Demo Mode.",
                    },
                    bundle,
                )
                st.success(f"Demo Assessment #{aid} saved! Overall Score: **{bundle['overall_score']}/100** • Tier: **{bundle['talent_tier']}**")
                st.info(bundle["ai_summary"])

        with c2:
            preview_angles = {
                "left_knee": round(140 + (float(defaults["posture_score"]) - 75) * 0.4, 1),
                "right_knee": round(139 + (float(defaults["posture_score"]) - 75) * 0.4, 1),
                "torso_lean": round(max(4.0, 16.0 - (float(defaults["posture_score"]) - 65) * 0.25), 1),
            }
            diagram = render_pose_diagram_placeholder(preview_angles)
            if diagram is not None:
                st.image(diagram, caption="Simulated Biomechanics Preview (Not a live camera capture)", use_container_width=True)
