"""Realistic seed data and demo accounts stored in SQLite for NEXATHLETE AI."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from database.db import (
    add_coach_feedback,
    create_assessment_with_result,
    create_recruitment_request,
    create_user,
    get_connection,
    init_db,
    shortlist_athlete,
    update_coach_profile,
    update_recruiter_profile,
    update_student_profile,
)
from modules.performance import compute_performance_bundle


def _days_ago(days: int, hour: int = 10) -> str:
    dt = datetime.now() - timedelta(days=days)
    dt = dt.replace(hour=hour, minute=15, second=0)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def seed_database(db_path: Optional[Path] = None) -> bool:
    """Idempotently seed demo accounts and realistic sports talent data into SQLite.

    Returns True if fresh seed data was inserted, False if already populated.
    """
    init_db(db_path)
    with get_connection(db_path) as conn:
        existing = conn.execute(
            "SELECT COUNT(*) AS cnt FROM users WHERE lower(username) = 'student1'"
        ).fetchone()
        if existing and existing["cnt"] > 0:
            return False

    # 1. Core demo accounts (hashed passwords stored inside SQLite)
    _, _, student1_id = create_user(
        username="student1",
        email="student1@nexathlete.ai",
        password="Student@123",
        role="student",
        full_name="Aarav Nair",
        reset_question="What is your favorite stadium or sports venue?",
        reset_answer="Chinnaswamy",
        db_path=db_path,
    )
    _, _, coach1_id = create_user(
        username="coach1",
        email="coach1@nexathlete.ai",
        password="Coach@123",
        role="coach",
        full_name="Coach Vikram Rao",
        reset_question="What city were you born in?",
        reset_answer="Bengaluru",
        db_path=db_path,
    )
    _, _, recruiter1_id = create_user(
        username="recruiter1",
        email="recruiter1@nexathlete.ai",
        password="Recruiter@123",
        role="recruiter",
        full_name="Meera Krishnan",
        reset_question="What was the name of your first school?",
        reset_answer="National Public School",
        db_path=db_path,
    )

    assert student1_id and coach1_id and recruiter1_id

    update_student_profile(
        student1_id,
        {
            "age": 19,
            "gender": "Male",
            "location": "Bengaluru",
            "height_cm": 179.0,
            "weight_kg": 71.0,
            "selected_sport": "Football",
            "experience_level": "State Level",
            "position": "Winger / Striker",
            "achievements": "State U-19 Golden Boot 2025; Inter-University 100m Finalist; Captain, Karnataka Youth XI.",
            "bio": "Explosive pace winger focused on high-speed transition play, first-touch agility, and vertical leaping for aerial duels.",
            "eligibility_status": "Eligible",
        },
        db_path=db_path,
    )

    update_coach_profile(
        coach1_id,
        {
            "age": 38,
            "gender": "Male",
            "location": "Bengaluru",
            "specialization_sport": "Football",
            "experience_years": 12,
            "certifications": "AFC A-License, NSCA-CSCS, Biomechanics Level 3",
            "organization": "NEXATHLETE High Performance Lab",
            "bio": "Former national-level midfielder specializing in sprint mechanics, injury prevention, and multi-sport youth scouting.",
        },
        db_path=db_path,
    )

    update_recruiter_profile(
        recruiter1_id,
        {
            "organization": "Apex Pro Sports Academy",
            "designation": "Head of Talent Identification",
            "location": "Mumbai",
            "sports_focus": "Football, Athletics, Basketball, Cricket",
            "min_score_threshold": 78.0,
            "contact_phone": "+91 98450 22190",
            "bio": "Leading pan-India scholarship scouting for elite U-21 athletes using AI biomechanical verification.",
        },
        db_path=db_path,
    )

    # 2. Additional realistic athletes across all 6 sports
    extra_athletes = [
        {
            "username": "rohan_cr",
            "email": "rohan.cr@nexathlete.ai",
            "full_name": "Rohan Sharma",
            "age": 20, "gender": "Male", "location": "Mumbai",
            "height_cm": 182.0, "weight_kg": 76.0, "selected_sport": "Cricket",
            "experience_level": "State Level", "position": "Fast Bowler",
            "achievements": "U-23 Ranji Trialist; 138 km/h clocked spell at DY Patil.",
            "bio": "Right-arm seam bowler working on hip-shoulder separation and landing posture.",
            "eligibility_status": "Eligible",
            "metrics": [
                (4.32, 7.5, 53.0, 79.0, 212, 81.0, 82.0, 45, "approved"),
                (4.20, 7.8, 56.5, 83.0, 202, 84.5, 85.0, 18, "approved"),
                (4.14, 7.9, 59.0, 85.0, 198, 86.0, 87.5, 4, "pending"),
            ],
        },
        {
            "username": "ananya_bb",
            "email": "ananya.bb@nexathlete.ai",
            "full_name": "Ananya Patel",
            "age": 18, "gender": "Female", "location": "Ahmedabad",
            "height_cm": 176.0, "weight_kg": 63.0, "selected_sport": "Basketball",
            "experience_level": "National Level", "position": "Shooting Guard",
            "achievements": "Junior National Championship MVP 2025; 38% 3PT season.",
            "bio": "Agile two-way guard with standout vertical jump and rapid lateral closeout speed.",
            "eligibility_status": "Eligible",
            "metrics": [
                (4.22, 7.7, 68.0, 86.0, 206, 84.0, 86.0, 35, "approved"),
                (4.10, 8.0, 73.5, 90.0, 194, 87.5, 89.5, 9, "approved"),
            ],
        },
        {
            "username": "karthik_bm",
            "email": "karthik.bm@nexathlete.ai",
            "full_name": "Karthik Reddy",
            "age": 19, "gender": "Male", "location": "Hyderabad",
            "height_cm": 178.0, "weight_kg": 68.0, "selected_sport": "Badminton",
            "experience_level": "National Level", "position": "Men's Singles",
            "achievements": "All-India Junior Ranking #6; South Zone Gold Medalist.",
            "bio": "Counter-punching singles player with elite reaction time and court recovery.",
            "eligibility_status": "Eligible",
            "metrics": [
                (4.15, 7.6, 59.0, 89.0, 182, 86.0, 87.0, 28, "approved"),
                (4.06, 7.9, 63.0, 93.0, 174, 89.0, 90.5, 5, "approved"),
            ],
        },
        {
            "username": "diya_ath",
            "email": "diya.ath@nexathlete.ai",
            "full_name": "Diya Menon",
            "age": 17, "gender": "Female", "location": "Kochi",
            "height_cm": 170.0, "weight_kg": 57.0, "selected_sport": "Athletics",
            "experience_level": "National Level", "position": "100m / 200m Sprinter",
            "achievements": "Khelo India Youth Games Silver (11.78s 100m).",
            "bio": "Explosive block starter aiming to refine top-end upright posture and stride frequency.",
            "eligibility_status": "Eligible",
            "metrics": [
                (3.92, 8.6, 62.0, 82.0, 186, 87.0, 89.0, 32, "approved"),
                (3.82, 8.9, 65.5, 85.0, 178, 90.5, 92.0, 7, "approved"),
            ],
        },
        {
            "username": "arjun_vb",
            "email": "arjun.vb@nexathlete.ai",
            "full_name": "Arjun Verma",
            "age": 21, "gender": "Male", "location": "Delhi",
            "height_cm": 191.0, "weight_kg": 81.0, "selected_sport": "Volleyball",
            "experience_level": "State Level", "position": "Outside Hitter",
            "achievements": "North Zone University Champion; Best Spiker Award.",
            "bio": "High-reach attacker focused on approach velocity and shoulder alignment.",
            "eligibility_status": "Eligible",
            "metrics": [
                (4.36, 7.2, 69.0, 80.0, 200, 81.0, 82.5, 40, "approved"),
                (4.24, 7.5, 74.0, 84.0, 191, 84.0, 85.5, 11, "pending"),
            ],
        },
        {
            "username": "sneha_fb",
            "email": "sneha.fb@nexathlete.ai",
            "full_name": "Sneha Iyer",
            "age": 18, "gender": "Female", "location": "Chennai",
            "height_cm": 165.0, "weight_kg": 56.0, "selected_sport": "Football",
            "experience_level": "District Level", "position": "Central Midfielder",
            "achievements": "Chennai District Women's League Best Playmaker.",
            "bio": "High-stamina box-to-box midfielder building explosive acceleration and strength.",
            "eligibility_status": "Provisional",
            "metrics": [
                (4.48, 7.1, 48.0, 78.0, 224, 79.0, 80.0, 22, "approved"),
                (4.38, 7.3, 51.0, 81.5, 214, 82.0, 83.0, 3, "pending"),
            ],
        },
        {
            "username": "kabir_cr",
            "email": "kabir.cr@nexathlete.ai",
            "full_name": "Kabir Singh",
            "age": 20, "gender": "Male", "location": "Chandigarh",
            "height_cm": 180.0, "weight_kg": 74.0, "selected_sport": "Cricket",
            "experience_level": "District Level", "position": "All-Rounder",
            "achievements": "Punjab District T20 Strike Rate Leader (154.2).",
            "bio": "Athletic boundary fielder and middle-order finisher working on lateral agility.",
            "eligibility_status": "Eligible",
            "metrics": [
                (4.42, 7.2, 50.0, 77.0, 218, 78.5, 79.0, 19, "approved"),
            ],
        },
        {
            "username": "tanya_bm",
            "email": "tanya.bm@nexathlete.ai",
            "full_name": "Tanya Das",
            "age": 19, "gender": "Female", "location": "Kolkata",
            "height_cm": 167.0, "weight_kg": 55.0, "selected_sport": "Badminton",
            "experience_level": "State Level", "position": "Women's Doubles",
            "achievements": "West Bengal State Doubles Runner-up 2025.",
            "bio": "Net-play specialist with crisp anticipation and multi-directional lunges.",
            "eligibility_status": "Under Review",
            "metrics": [
                (4.30, 7.4, 52.0, 85.0, 190, 82.5, 81.5, 14, "approved"),
            ],
        },
    ]

    # Seed Aarav Nair (student1) longitudinal history so progress charts shine
    student1_history = [
        (4.28, 7.4, 55.0, 79.0, 226, 77.5, 78.0, 62, "approved", {"left_knee": 136, "right_knee": 138, "hip": 160, "torso_lean": 13.5, "shoulder": 102}),
        (4.18, 7.7, 58.0, 82.0, 218, 80.5, 82.0, 41, "approved", {"left_knee": 141, "right_knee": 140, "hip": 164, "torso_lean": 11.8, "shoulder": 99}),
        (4.09, 8.0, 61.5, 85.5, 208, 83.0, 85.5, 23, "approved", {"left_knee": 145, "right_knee": 144, "hip": 167, "torso_lean": 9.8, "shoulder": 96}),
        (4.01, 8.3, 64.0, 88.0, 199, 86.0, 88.5, 8, "approved", {"left_knee": 149, "right_knee": 148, "hip": 170, "torso_lean": 8.4, "shoulder": 95}),
        (3.96, 8.45, 65.5, 89.5, 195, 87.5, 89.5, 2, "pending", {"left_knee": 151, "right_knee": 150, "hip": 171, "torso_lean": 7.9, "shoulder": 94}),
    ]
    student1_last_assessment_id = None
    for sprint, speed, jump, agility, react, posture, fitness, days_ago, status, angles in student1_history:
        bundle = compute_performance_bundle(
            sport="Football",
            sprint_time_s=sprint,
            speed_mps=speed,
            jump_height_cm=jump,
            agility_score=agility,
            reaction_time_ms=react,
            posture_score=posture,
            fitness_score=fitness,
            is_demo=True,
        )
        aid = create_assessment_with_result(
            {
                "student_id": student1_id,
                "coach_id": coach1_id if status == "approved" else None,
                "sport": "Football",
                "assessment_type": "demo",
                "sprint_time_s": sprint,
                "speed_mps": speed,
                "jump_height_cm": jump,
                "agility_score": agility,
                "reaction_time_ms": react,
                "posture_score": posture,
                "fitness_score": fitness,
                "overall_score": bundle["overall_score"],
                "status": status,
                "is_demo": True,
                "source_label": "Demo Simulation",
                "joint_angles": angles,
                "notes": "Baseline pre-seeded evaluation for platform demonstration.",
                "created_at": _days_ago(days_ago, hour=9),
            },
            bundle,
            db_path=db_path,
        )
        student1_last_assessment_id = aid

    athlete_ids = {"student1": student1_id}
    for athlete in extra_athletes:
        _, _, uid = create_user(
            username=athlete["username"],
            email=athlete["email"],
            password="Athlete@123",
            role="student",
            full_name=athlete["full_name"],
            reset_question="What city were you born in?",
            reset_answer=athlete["location"],
            db_path=db_path,
        )
        if not uid:
            continue
        athlete_ids[athlete["username"]] = uid
        update_student_profile(
            uid,
            {
                "age": athlete["age"],
                "gender": athlete["gender"],
                "location": athlete["location"],
                "height_cm": athlete["height_cm"],
                "weight_kg": athlete["weight_kg"],
                "selected_sport": athlete["selected_sport"],
                "experience_level": athlete["experience_level"],
                "position": athlete["position"],
                "achievements": athlete["achievements"],
                "bio": athlete["bio"],
                "eligibility_status": athlete["eligibility_status"],
            },
            db_path=db_path,
        )
        for sprint, speed, jump, agility, react, posture, fitness, days_ago, status in athlete["metrics"]:
            bundle = compute_performance_bundle(
                sport=athlete["selected_sport"],
                sprint_time_s=sprint,
                speed_mps=speed,
                jump_height_cm=jump,
                agility_score=agility,
                reaction_time_ms=react,
                posture_score=posture,
                fitness_score=fitness,
                is_demo=True,
            )
            create_assessment_with_result(
                {
                    "student_id": uid,
                    "coach_id": coach1_id if status == "approved" else None,
                    "sport": athlete["selected_sport"],
                    "assessment_type": "demo",
                    "sprint_time_s": sprint,
                    "speed_mps": speed,
                    "jump_height_cm": jump,
                    "agility_score": agility,
                    "reaction_time_ms": react,
                    "posture_score": posture,
                    "fitness_score": fitness,
                    "overall_score": bundle["overall_score"],
                    "status": status,
                    "is_demo": True,
                    "source_label": "Demo Simulation",
                    "joint_angles": {
                        "left_knee": 144,
                        "right_knee": 143,
                        "hip": 166,
                        "torso_lean": 9.4,
                        "shoulder": 96,
                    },
                    "notes": "Pre-seeded demo assessment record.",
                    "created_at": _days_ago(days_ago, hour=14),
                },
                bundle,
                db_path=db_path,
            )

    # 3. Coach feedback & training recommendations
    add_coach_feedback(
        coach_id=coach1_id,
        student_id=student1_id,
        assessment_id=student1_last_assessment_id,
        feedback_type="feedback",
        title="Strong Acceleration Curve — Refine Upright Phase",
        comments="Your 0-30m sprint drop from 4.28s to 3.96s shows real power progression. Focus on keeping your shoulders relaxed past the 15m mark to preserve top-end speed.",
        training_focus="Sprint Mechanics & Posture",
        rating=5,
        priority="High",
        drill_recommendations="A-Skip marches (3x30m), Wicket runs (4x25m), Single-leg bounds (3x20m)",
        db_path=db_path,
    )
    add_coach_feedback(
        coach_id=coach1_id,
        student_id=student1_id,
        feedback_type="training_plan",
        title="4-Week Explosive Power & Deceleration Block",
        comments="Targeted plyometric progression to lift vertical jump past 68cm and trim lateral cut times under fatigue.",
        training_focus="Vertical Power & Agility",
        rating=4,
        priority="Medium",
        drill_recommendations="Depth drops to box jump (4x5), Pro-agility 5-10-5 shuttles (5 reps), Nordic hamstring lowers (3x6)",
        db_path=db_path,
    )
    if "ananya_bb" in athlete_ids:
        add_coach_feedback(
            coach_id=coach1_id,
            student_id=athlete_ids["ananya_bb"],
            feedback_type="feedback",
            title="National-Ready Lateral Quickness",
            comments="Excellent closeout balance and vertical explosion. Maintain ankle mobility work twice weekly during tournament load.",
            training_focus="Load Management & Mobility",
            rating=5,
            priority="Medium",
            drill_recommendations="Tibialis raises, Single-leg balance hops, Banded lateral walks",
            db_path=db_path,
        )

    # 4. Shortlisted athletes & Recruitment Requests
    shortlist_athlete(
        recruiter1_id,
        student1_id,
        tags="High Pace, U-21 Priority, Winger",
        notes="Consistent upward slope across 5 evaluations. Ready for trial invite.",
        priority="High",
        db_path=db_path,
    )
    for key, tags, notes, prio in [
        ("diya_ath", "Elite Sprint, Khelo India", "Fastest top-end speed in pool.", "High"),
        ("ananya_bb", "MVP, High Vertical", "Top-tier basketball guard prospect.", "High"),
        ("karthik_bm", "Elite Reaction, Singles", "Best reaction latency under 180ms.", "Medium"),
    ]:
        if key in athlete_ids:
            shortlist_athlete(recruiter1_id, athlete_ids[key], tags=tags, notes=notes, priority=prio, db_path=db_path)

    create_recruitment_request(
        recruiter_id=recruiter1_id,
        student_id=student1_id,
        sport="Football",
        program_name="Apex Pro U-21 Talent Combine 2027",
        position_offered="Starting Winger Trial",
        message="Hi Aarav, your speed and agility trajectory stood out on our radar. We would love to invite you to our Mumbai combine camp with travel support.",
        scholarship_tier="Full Trial + Scholarship Review",
        db_path=db_path,
    )
    if "diya_ath" in athlete_ids:
        create_recruitment_request(
            recruiter_id=recruiter1_id,
            student_id=athlete_ids["diya_ath"],
            sport="Athletics",
            program_name="National Sprint Excellence Fellowship",
            position_offered="100m / 200m Squad",
            message="Impressed by your 8.9 m/s speed score and posture alignment. Please confirm availability for January evaluation.",
            scholarship_tier="Full Residence Scholarship",
            db_path=db_path,
        )
    if "ananya_bb" in athlete_ids:
        create_recruitment_request(
            recruiter_id=recruiter1_id,
            student_id=athlete_ids["ananya_bb"],
            sport="Basketball",
            program_name="Apex Elite Guard Development Camp",
            position_offered="Guard Prospect",
            message="Invite accepted pending final medical clearance.",
            scholarship_tier="Partial Scholarship",
            db_path=db_path,
        )

    return True
