"""Domain constants, schema definitions, and helper types for NEXATHLETE AI."""

from __future__ import annotations

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "database" / "nexathlete.db"
UPLOADS_DIR = BASE_DIR / "assets" / "uploads"
ASSETS_DIR = BASE_DIR / "assets"

SPORTS = [
    "Cricket",
    "Football",
    "Basketball",
    "Volleyball",
    "Badminton",
    "Athletics",
]

ROLES = ["student", "coach", "recruiter"]

ROLE_LABELS = {
    "student": "Student",
    "coach": "Coach",
    "recruiter": "Recruiter",
}

ROLE_COLORS = {
    "student": "#00D4FF",
    "coach": "#00FF87",
    "recruiter": "#818CF8",
}

EXPERIENCE_LEVELS = [
    "Beginner",
    "Intermediate",
    "District Level",
    "State Level",
    "National Level",
    "Elite",
]

ELIGIBILITY_STATUSES = [
    "Eligible",
    "Provisional",
    "Under Review",
    "Ineligible",
]

SECURITY_QUESTIONS = [
    "What was the name of your first school?",
    "What is your favorite stadium or sports venue?",
    "Who was your first sports coach or mentor?",
    "What city were you born in?",
]

SPORT_BENCHMARKS = {
    "Cricket": {"sprint_time_s": 4.25, "speed_mps": 7.6, "jump_height_cm": 54.0, "agility_score": 82.0, "reaction_time_ms": 205.0, "posture_score": 84.0, "fitness_score": 83.0},
    "Football": {"sprint_time_s": 4.05, "speed_mps": 8.1, "jump_height_cm": 58.0, "agility_score": 86.0, "reaction_time_ms": 215.0, "posture_score": 83.0, "fitness_score": 87.0},
    "Basketball": {"sprint_time_s": 4.18, "speed_mps": 7.8, "jump_height_cm": 72.0, "agility_score": 85.0, "reaction_time_ms": 210.0, "posture_score": 82.0, "fitness_score": 85.0},
    "Volleyball": {"sprint_time_s": 4.30, "speed_mps": 7.4, "jump_height_cm": 70.0, "agility_score": 83.0, "reaction_time_ms": 195.0, "posture_score": 85.0, "fitness_score": 82.0},
    "Badminton": {"sprint_time_s": 4.12, "speed_mps": 7.7, "jump_height_cm": 60.0, "agility_score": 90.0, "reaction_time_ms": 185.0, "posture_score": 86.0, "fitness_score": 86.0},
    "Athletics": {"sprint_time_s": 3.85, "speed_mps": 8.7, "jump_height_cm": 66.0, "agility_score": 82.0, "reaction_time_ms": 190.0, "posture_score": 88.0, "fitness_score": 89.0},
}

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('student', 'coach', 'recruiter')),
    full_name TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    reset_question TEXT,
    reset_answer_hash TEXT,
    theme_accent TEXT DEFAULT '#00D4FF',
    notifications_enabled INTEGER NOT NULL DEFAULT 1,
    email_alerts INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    last_login TEXT
);

CREATE TABLE IF NOT EXISTS student_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    age INTEGER,
    gender TEXT,
    location TEXT,
    height_cm REAL,
    weight_kg REAL,
    selected_sport TEXT,
    experience_level TEXT,
    position TEXT,
    achievements TEXT,
    bio TEXT,
    photo_path TEXT,
    eligibility_status TEXT NOT NULL DEFAULT 'Eligible',
    profile_completion INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS coach_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    age INTEGER,
    gender TEXT,
    location TEXT,
    specialization_sport TEXT,
    experience_years INTEGER DEFAULT 0,
    certifications TEXT,
    organization TEXT,
    bio TEXT,
    photo_path TEXT,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS recruiter_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    organization TEXT,
    designation TEXT,
    location TEXT,
    sports_focus TEXT,
    min_score_threshold REAL DEFAULT 70.0,
    contact_phone TEXT,
    bio TEXT,
    photo_path TEXT,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS sports_assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    coach_id INTEGER,
    sport TEXT NOT NULL,
    assessment_type TEXT NOT NULL DEFAULT 'demo',
    sprint_time_s REAL NOT NULL,
    speed_mps REAL NOT NULL,
    jump_height_cm REAL NOT NULL,
    agility_score REAL NOT NULL,
    reaction_time_ms REAL NOT NULL,
    posture_score REAL NOT NULL,
    fitness_score REAL NOT NULL,
    overall_score REAL NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'approved', 'rejected', 'completed')),
    is_demo INTEGER NOT NULL DEFAULT 0,
    source_label TEXT NOT NULL DEFAULT 'Demo Simulation',
    joint_angles_json TEXT,
    notes TEXT,
    video_name TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    reviewed_at TEXT,
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (coach_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS performance_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    assessment_id INTEGER NOT NULL,
    student_id INTEGER NOT NULL,
    sport TEXT NOT NULL,
    overall_score REAL NOT NULL,
    speed_index REAL NOT NULL,
    power_index REAL NOT NULL,
    agility_index REAL NOT NULL,
    reaction_index REAL NOT NULL,
    posture_index REAL NOT NULL,
    endurance_index REAL NOT NULL,
    fitness_status TEXT NOT NULL,
    talent_tier TEXT NOT NULL,
    ai_summary TEXT,
    recommendations_json TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0,
    recorded_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (assessment_id) REFERENCES sports_assessments(id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS coach_feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    coach_id INTEGER NOT NULL,
    student_id INTEGER NOT NULL,
    assessment_id INTEGER,
    feedback_type TEXT NOT NULL DEFAULT 'feedback' CHECK(feedback_type IN ('feedback', 'training_plan')),
    title TEXT NOT NULL,
    comments TEXT NOT NULL,
    training_focus TEXT,
    rating INTEGER DEFAULT 4 CHECK(rating BETWEEN 1 AND 5),
    priority TEXT DEFAULT 'Medium' CHECK(priority IN ('Low', 'Medium', 'High')),
    drill_recommendations TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (coach_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (assessment_id) REFERENCES sports_assessments(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS recruitment_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recruiter_id INTEGER NOT NULL,
    student_id INTEGER NOT NULL,
    sport TEXT NOT NULL,
    position_offered TEXT,
    program_name TEXT NOT NULL,
    message TEXT,
    scholarship_tier TEXT DEFAULT 'Standard Trial',
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'accepted', 'declined', 'withdrawn')),
    student_response TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (recruiter_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS shortlisted_athletes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recruiter_id INTEGER NOT NULL,
    student_id INTEGER NOT NULL,
    tags TEXT,
    notes TEXT,
    priority TEXT NOT NULL DEFAULT 'Medium' CHECK(priority IN ('Low', 'Medium', 'High')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(recruiter_id, student_id),
    FOREIGN KEY (recruiter_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_assessments_student ON sports_assessments(student_id);
CREATE INDEX IF NOT EXISTS idx_assessments_status ON sports_assessments(status);
CREATE INDEX IF NOT EXISTS idx_performance_student ON performance_results(student_id);
CREATE INDEX IF NOT EXISTS idx_feedback_student ON coach_feedback(student_id);
CREATE INDEX IF NOT EXISTS idx_recruit_student ON recruitment_requests(student_id);
CREATE INDEX IF NOT EXISTS idx_recruit_recruiter ON recruitment_requests(recruiter_id);
"""

TABLE_NAMES = [
    "users",
    "student_profiles",
    "coach_profiles",
    "recruiter_profiles",
    "sports_assessments",
    "performance_results",
    "coach_feedback",
    "recruitment_requests",
    "shortlisted_athletes",
]
