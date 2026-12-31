"""SQLite database access layer for NEXATHLETE AI."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

from auth.security import (
    hash_password,
    hash_security_answer,
    verify_password,
    verify_security_answer,
)
from database.models import DB_PATH, SCHEMA_SQL, UPLOADS_DIR


@contextmanager
def get_connection(db_path: Optional[Path] = None) -> Iterator[sqlite3.Connection]:
    """Open a SQLite connection with foreign keys and Row factory enabled."""
    target = Path(db_path or DB_PATH)
    target.parent.mkdir(parents=True, exist_ok=True)
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Optional[Path] = None) -> None:
    """Create all database tables and indexes if they do not exist."""
    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA_SQL)


def compute_student_completion(profile: Dict[str, Any]) -> int:
    """Compute profile completion percentage (0-100) for a student profile."""
    fields = [
        ("age", 10),
        ("gender", 8),
        ("location", 10),
        ("height_cm", 10),
        ("weight_kg", 10),
        ("selected_sport", 12),
        ("experience_level", 10),
        ("position", 8),
        ("achievements", 10),
        ("bio", 6),
        ("photo_path", 6),
    ]
    total = 0
    for key, weight in fields:
        value = profile.get(key)
        if value is not None and str(value).strip() != "" and str(value) != "0":
            total += weight
    return min(100, total)


def _row_to_dict(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
    return dict(row) if row is not None else None


# ---------------------------------------------------------------------------
# User & Auth Operations
# ---------------------------------------------------------------------------

def create_user(
    username: str,
    email: str,
    password: str,
    role: str,
    full_name: str,
    reset_question: str = "",
    reset_answer: str = "",
    db_path: Optional[Path] = None,
) -> Tuple[bool, str, Optional[int]]:
    """Register a new user and initialize their role-specific profile row."""
    role = (role or "").strip().lower()
    if role not in ("student", "coach", "recruiter"):
        return False, "Invalid role selected.", None

    username_clean = username.strip()
    email_clean = email.strip().lower()
    name_clean = full_name.strip()
    pw_hash = hash_password(password)
    ans_hash = hash_security_answer(reset_answer) if reset_answer else ""

    accent_map = {
        "student": "#00D4FF",
        "coach": "#00FF87",
        "recruiter": "#818CF8",
    }

    try:
        with get_connection(db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO users
                    (username, email, password_hash, role, full_name,
                     reset_question, reset_answer_hash, theme_accent)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    username_clean,
                    email_clean,
                    pw_hash,
                    role,
                    name_clean,
                    reset_question.strip() or None,
                    ans_hash or None,
                    accent_map[role],
                ),
            )
            user_id = int(cursor.lastrowid)

            if role == "student":
                conn.execute(
                    "INSERT INTO student_profiles (user_id, eligibility_status, profile_completion) VALUES (?, 'Eligible', 0)",
                    (user_id,),
                )
            elif role == "coach":
                conn.execute(
                    "INSERT INTO coach_profiles (user_id) VALUES (?)",
                    (user_id,),
                )
            else:
                conn.execute(
                    "INSERT INTO recruiter_profiles (user_id) VALUES (?)",
                    (user_id,),
                )
        return True, "Account created successfully.", user_id
    except sqlite3.IntegrityError as exc:
        msg = str(exc).lower()
        if "username" in msg:
            return False, "That username is already registered.", None
        if "email" in msg:
            return False, "That email address is already registered.", None
        return False, "Account could not be created due to a duplicate record.", None


def authenticate_user(
    identifier: str,
    password: str,
    expected_role: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """Authenticate a user by username or email against hashed SQLite credentials."""
    ident = (identifier or "").strip()
    if not ident or not password:
        return False, "Please enter both username/email and password.", None

    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT * FROM users
            WHERE lower(username) = lower(?) OR lower(email) = lower(?)
            LIMIT 1
            """,
            (ident, ident),
        ).fetchone()

        if row is None:
            return False, "Invalid username/email or password.", None
        if not row["is_active"]:
            return False, "This account is currently disabled. Contact support.", None
        if not verify_password(password, row["password_hash"]):
            return False, "Invalid username/email or password.", None

        registered_role = row["role"]
        if expected_role and expected_role.lower() != registered_role:
            return (
                False,
                f"This account is registered as a {registered_role.title()}. "
                f"Please select '{registered_role.title()}' to sign in.",
                None,
            )

        now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn.execute(
            "UPDATE users SET last_login = ? WHERE id = ?",
            (now_iso, row["id"]),
        )
        user_dict = dict(row)
        user_dict["last_login"] = now_iso
        user_dict.pop("password_hash", None)
        user_dict.pop("reset_answer_hash", None)
        return True, "Login successful.", user_dict


def get_user_by_id(user_id: int, db_path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, username, email, role, full_name, is_active,
                   reset_question, theme_accent, notifications_enabled,
                   email_alerts, created_at, last_login
            FROM users WHERE id = ?
            """,
            (user_id,),
        ).fetchone()
    return _row_to_dict(row)


def get_user_for_reset(identifier: str, db_path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    ident = (identifier or "").strip()
    if not ident:
        return None
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, username, email, role, full_name, reset_question, reset_answer_hash
            FROM users
            WHERE lower(username) = lower(?) OR lower(email) = lower(?)
            LIMIT 1
            """,
            (ident, ident),
        ).fetchone()
    return _row_to_dict(row)


def reset_password_with_security_answer(
    identifier: str,
    security_answer: str,
    new_password: str,
    db_path: Optional[Path] = None,
) -> Tuple[bool, str]:
    user = get_user_for_reset(identifier, db_path=db_path)
    if not user:
        return False, "No account found matching that username or email."
    if not user.get("reset_answer_hash"):
        return False, "No recovery question is configured for this account."
    if not verify_security_answer(security_answer, user["reset_answer_hash"]):
        return False, "Incorrect security answer. Please try again."

    new_hash = hash_password(new_password)
    with get_connection(db_path) as conn:
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (new_hash, user["id"]),
        )
    return True, "Password reset successfully. You can now log in."


def change_user_password(
    user_id: int,
    current_password: str,
    new_password: str,
    db_path: Optional[Path] = None,
) -> Tuple[bool, str]:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if not row:
            return False, "User account not found."
        if not verify_password(current_password, row["password_hash"]):
            return False, "Current password is incorrect."
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (hash_password(new_password), user_id),
        )
    return True, "Password updated successfully."


def update_user_settings(
    user_id: int,
    full_name: str,
    email: str,
    notifications_enabled: bool,
    email_alerts: bool,
    theme_accent: str,
    db_path: Optional[Path] = None,
) -> Tuple[bool, str]:
    try:
        with get_connection(db_path) as conn:
            conn.execute(
                """
                UPDATE users
                SET full_name = ?, email = ?, notifications_enabled = ?,
                    email_alerts = ?, theme_accent = ?
                WHERE id = ?
                """,
                (
                    full_name.strip(),
                    email.strip().lower(),
                    1 if notifications_enabled else 0,
                    1 if email_alerts else 0,
                    theme_accent,
                    user_id,
                ),
            )
        return True, "Settings saved."
    except sqlite3.IntegrityError:
        return False, "That email is already used by another account."


def update_security_qa(
    user_id: int,
    question: str,
    answer: str,
    db_path: Optional[Path] = None,
) -> Tuple[bool, str]:
    if not answer.strip():
        return False, "Security answer cannot be empty."
    with get_connection(db_path) as conn:
        conn.execute(
            "UPDATE users SET reset_question = ?, reset_answer_hash = ? WHERE id = ?",
            (question.strip(), hash_security_answer(answer), user_id),
        )
    return True, "Recovery question updated."


# ---------------------------------------------------------------------------
# Profile Operations
# ---------------------------------------------------------------------------

def get_role_profile(user_id: int, role: str, db_path: Optional[Path] = None) -> Dict[str, Any]:
    table_map = {
        "student": "student_profiles",
        "coach": "coach_profiles",
        "recruiter": "recruiter_profiles",
    }
    table = table_map[role]
    with get_connection(db_path) as conn:
        row = conn.execute(
            f"""
            SELECT u.id AS user_id, u.username, u.email, u.full_name, u.role,
                   u.created_at, u.last_login, p.*
            FROM users u
            LEFT JOIN {table} p ON p.user_id = u.id
            WHERE u.id = ?
            """,
            (user_id,),
        ).fetchone()
    return dict(row) if row else {}


def update_student_profile(
    user_id: int,
    data: Dict[str, Any],
    full_name: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> int:
    """Save student profile and recalculate profile completion percentage."""
    existing = get_role_profile(user_id, "student", db_path=db_path)
    merged = {**existing, **data}
    completion = compute_student_completion(merged)
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with get_connection(db_path) as conn:
        if full_name:
            conn.execute(
                "UPDATE users SET full_name = ? WHERE id = ?",
                (full_name.strip(), user_id),
            )
        conn.execute(
            """
            INSERT INTO student_profiles (
                user_id, age, gender, location, height_cm, weight_kg,
                selected_sport, experience_level, position, achievements,
                bio, photo_path, eligibility_status, profile_completion, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                age = excluded.age,
                gender = excluded.gender,
                location = excluded.location,
                height_cm = excluded.height_cm,
                weight_kg = excluded.weight_kg,
                selected_sport = excluded.selected_sport,
                experience_level = excluded.experience_level,
                position = excluded.position,
                achievements = excluded.achievements,
                bio = excluded.bio,
                photo_path = excluded.photo_path,
                eligibility_status = excluded.eligibility_status,
                profile_completion = excluded.profile_completion,
                updated_at = excluded.updated_at
            """,
            (
                user_id,
                merged.get("age"),
                merged.get("gender"),
                merged.get("location"),
                merged.get("height_cm"),
                merged.get("weight_kg"),
                merged.get("selected_sport"),
                merged.get("experience_level"),
                merged.get("position"),
                merged.get("achievements"),
                merged.get("bio"),
                merged.get("photo_path"),
                merged.get("eligibility_status") or "Eligible",
                completion,
                now_iso,
            ),
        )
    return completion


def update_coach_profile(
    user_id: int,
    data: Dict[str, Any],
    full_name: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> None:
    existing = get_role_profile(user_id, "coach", db_path=db_path)
    merged = {**existing, **data}
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        if full_name:
            conn.execute(
                "UPDATE users SET full_name = ? WHERE id = ?",
                (full_name.strip(), user_id),
            )
        conn.execute(
            """
            INSERT INTO coach_profiles (
                user_id, age, gender, location, specialization_sport,
                experience_years, certifications, organization, bio, photo_path, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                age = excluded.age,
                gender = excluded.gender,
                location = excluded.location,
                specialization_sport = excluded.specialization_sport,
                experience_years = excluded.experience_years,
                certifications = excluded.certifications,
                organization = excluded.organization,
                bio = excluded.bio,
                photo_path = excluded.photo_path,
                updated_at = excluded.updated_at
            """,
            (
                user_id,
                merged.get("age"),
                merged.get("gender"),
                merged.get("location"),
                merged.get("specialization_sport"),
                merged.get("experience_years") or 0,
                merged.get("certifications"),
                merged.get("organization"),
                merged.get("bio"),
                merged.get("photo_path"),
                now_iso,
            ),
        )


def update_recruiter_profile(
    user_id: int,
    data: Dict[str, Any],
    full_name: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> None:
    existing = get_role_profile(user_id, "recruiter", db_path=db_path)
    merged = {**existing, **data}
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        if full_name:
            conn.execute(
                "UPDATE users SET full_name = ? WHERE id = ?",
                (full_name.strip(), user_id),
            )
        conn.execute(
            """
            INSERT INTO recruiter_profiles (
                user_id, organization, designation, location, sports_focus,
                min_score_threshold, contact_phone, bio, photo_path, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                organization = excluded.organization,
                designation = excluded.designation,
                location = excluded.location,
                sports_focus = excluded.sports_focus,
                min_score_threshold = excluded.min_score_threshold,
                contact_phone = excluded.contact_phone,
                bio = excluded.bio,
                photo_path = excluded.photo_path,
                updated_at = excluded.updated_at
            """,
            (
                user_id,
                merged.get("organization"),
                merged.get("designation"),
                merged.get("location"),
                merged.get("sports_focus"),
                merged.get("min_score_threshold") or 70.0,
                merged.get("contact_phone"),
                merged.get("bio"),
                merged.get("photo_path"),
                now_iso,
            ),
        )


# ---------------------------------------------------------------------------
# Athlete Directory & Discovery
# ---------------------------------------------------------------------------

def list_athletes(
    search: str = "",
    sport: str = "All",
    location: str = "",
    min_age: int = 10,
    max_age: int = 60,
    min_score: float = 0.0,
    eligibility: str = "All",
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Query registered student athletes with latest performance metrics and filters."""
    sql = """
        SELECT
            u.id AS user_id,
            u.username,
            u.email,
            u.full_name,
            u.last_login,
            u.created_at,
            sp.age,
            sp.gender,
            sp.location,
            sp.height_cm,
            sp.weight_kg,
            COALESCE(sp.selected_sport, 'Unassigned') AS selected_sport,
            COALESCE(sp.experience_level, 'Beginner') AS experience_level,
            sp.position,
            sp.achievements,
            sp.bio,
            sp.photo_path,
            COALESCE(sp.eligibility_status, 'Eligible') AS eligibility_status,
            COALESCE(sp.profile_completion, 0) AS profile_completion,
            COALESCE(a_cnt.total_assessments, 0) AS total_assessments,
            COALESCE(a_cnt.pending_assessments, 0) AS pending_assessments,
            COALESCE(latest.overall_score, 0.0) AS latest_score,
            COALESCE(latest.fitness_score, 0.0) AS latest_fitness,
            COALESCE(latest.speed_mps, 0.0) AS latest_speed,
            COALESCE(latest.jump_height_cm, 0.0) AS latest_jump,
            COALESCE(latest.agility_score, 0.0) AS latest_agility,
            COALESCE(latest.reaction_time_ms, 0.0) AS latest_reaction,
            COALESCE(latest.posture_score, 0.0) AS latest_posture,
            COALESCE(latest.source_label, 'No Assessment') AS latest_source,
            COALESCE(latest.is_demo, 0) AS latest_is_demo,
            latest.created_at AS last_assessed_at,
            pr.fitness_status,
            pr.talent_tier
        FROM users u
        LEFT JOIN student_profiles sp ON sp.user_id = u.id
        LEFT JOIN (
            SELECT student_id,
                   COUNT(*) AS total_assessments,
                   SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) AS pending_assessments
            FROM sports_assessments
            GROUP BY student_id
        ) a_cnt ON a_cnt.student_id = u.id
        LEFT JOIN sports_assessments latest ON latest.id = (
            SELECT sa2.id FROM sports_assessments sa2
            WHERE sa2.student_id = u.id
            ORDER BY sa2.created_at DESC, sa2.id DESC
            LIMIT 1
        )
        LEFT JOIN performance_results pr ON pr.assessment_id = latest.id
        WHERE u.role = 'student' AND u.is_active = 1
    """
    params: List[Any] = []

    if search.strip():
        like = f"%{search.strip()}%"
        sql += " AND (u.full_name LIKE ? OR u.username LIKE ? OR COALESCE(sp.position, '') LIKE ?)"
        params.extend([like, like, like])

    if sport and sport != "All":
        sql += " AND sp.selected_sport = ?"
        params.append(sport)

    if location.strip() and location.strip().lower() != "all":
        sql += " AND COALESCE(sp.location, '') LIKE ?"
        params.append(f"%{location.strip()}%")

    if eligibility and eligibility != "All":
        sql += " AND COALESCE(sp.eligibility_status, 'Eligible') = ?"
        params.append(eligibility)

    sql += " AND (sp.age IS NULL OR (sp.age >= ? AND sp.age <= ?))"
    params.extend([min_age, max_age])

    if min_score > 0:
        sql += " AND COALESCE(latest.overall_score, 0.0) >= ?"
        params.append(min_score)

    sql += " ORDER BY COALESCE(latest.overall_score, 0.0) DESC, u.full_name ASC"

    with get_connection(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Sports Assessments & Performance Results
# ---------------------------------------------------------------------------

def create_assessment_with_result(
    assessment_data: Dict[str, Any],
    result_data: Dict[str, Any],
    db_path: Optional[Path] = None,
) -> int:
    """Insert a sports assessment and its linked performance result atomically."""
    created_at = assessment_data.get("created_at") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    joint_json = json.dumps(assessment_data.get("joint_angles") or {})
    recs_json = json.dumps(result_data.get("recommendations") or [])

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO sports_assessments (
                student_id, coach_id, sport, assessment_type,
                sprint_time_s, speed_mps, jump_height_cm, agility_score,
                reaction_time_ms, posture_score, fitness_score, overall_score,
                status, is_demo, source_label, joint_angles_json,
                notes, video_name, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                assessment_data["student_id"],
                assessment_data.get("coach_id"),
                assessment_data["sport"],
                assessment_data.get("assessment_type", "demo"),
                float(assessment_data["sprint_time_s"]),
                float(assessment_data["speed_mps"]),
                float(assessment_data["jump_height_cm"]),
                float(assessment_data["agility_score"]),
                float(assessment_data["reaction_time_ms"]),
                float(assessment_data["posture_score"]),
                float(assessment_data["fitness_score"]),
                float(assessment_data["overall_score"]),
                assessment_data.get("status", "pending"),
                1 if assessment_data.get("is_demo") else 0,
                assessment_data.get("source_label", "Demo Simulation"),
                joint_json,
                assessment_data.get("notes", ""),
                assessment_data.get("video_name"),
                created_at,
            ),
        )
        assessment_id = int(cursor.lastrowid)

        conn.execute(
            """
            INSERT INTO performance_results (
                assessment_id, student_id, sport, overall_score,
                speed_index, power_index, agility_index, reaction_index,
                posture_index, endurance_index, fitness_status, talent_tier,
                ai_summary, recommendations_json, is_demo, recorded_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                assessment_id,
                assessment_data["student_id"],
                assessment_data["sport"],
                float(result_data["overall_score"]),
                float(result_data["speed_index"]),
                float(result_data["power_index"]),
                float(result_data["agility_index"]),
                float(result_data["reaction_index"]),
                float(result_data["posture_index"]),
                float(result_data["endurance_index"]),
                result_data["fitness_status"],
                result_data["talent_tier"],
                result_data.get("ai_summary", ""),
                recs_json,
                1 if assessment_data.get("is_demo") else 0,
                created_at,
            ),
        )
    return assessment_id


def get_student_assessments(
    student_id: int,
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT sa.*,
                   pr.speed_index, pr.power_index, pr.agility_index,
                   pr.reaction_index, pr.posture_index, pr.endurance_index,
                   pr.fitness_status, pr.talent_tier, pr.ai_summary,
                   pr.recommendations_json,
                   c.full_name AS coach_name
            FROM sports_assessments sa
            LEFT JOIN performance_results pr ON pr.assessment_id = sa.id
            LEFT JOIN users c ON c.id = sa.coach_id
            WHERE sa.student_id = ?
            ORDER BY sa.created_at DESC, sa.id DESC
            """,
            (student_id,),
        ).fetchall()
    items = []
    for row in rows:
        item = dict(row)
        item["joint_angles"] = json.loads(item.get("joint_angles_json") or "{}")
        item["recommendations"] = json.loads(item.get("recommendations_json") or "[]")
        items.append(item)
    return items


def get_all_assessments(
    status: str = "All",
    sport: str = "All",
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    sql = """
        SELECT sa.*,
               u.full_name AS student_name,
               u.username AS student_username,
               sp.location AS student_location,
               sp.age AS student_age,
               pr.fitness_status,
               pr.talent_tier,
               pr.ai_summary,
               pr.recommendations_json,
               c.full_name AS coach_name
        FROM sports_assessments sa
        JOIN users u ON u.id = sa.student_id
        LEFT JOIN student_profiles sp ON sp.user_id = sa.student_id
        LEFT JOIN performance_results pr ON pr.assessment_id = sa.id
        LEFT JOIN users c ON c.id = sa.coach_id
        WHERE 1=1
    """
    params: List[Any] = []
    if status and status != "All":
        sql += " AND sa.status = ?"
        params.append(status)
    if sport and sport != "All":
        sql += " AND sa.sport = ?"
        params.append(sport)
    sql += " ORDER BY sa.created_at DESC, sa.id DESC"

    with get_connection(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
    items = []
    for row in rows:
        item = dict(row)
        item["joint_angles"] = json.loads(item.get("joint_angles_json") or "{}")
        item["recommendations"] = json.loads(item.get("recommendations_json") or "[]")
        items.append(item)
    return items


def review_assessment(
    assessment_id: int,
    coach_id: int,
    decision: str,
    review_note: str = "",
    db_path: Optional[Path] = None,
) -> Tuple[bool, str]:
    if decision not in ("approved", "rejected", "completed"):
        return False, "Invalid assessment status."
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT notes FROM sports_assessments WHERE id = ?",
            (assessment_id,),
        ).fetchone()
        if not row:
            return False, "Assessment record not found."
        existing_notes = row["notes"] or ""
        combined = existing_notes
        if review_note.strip():
            combined = f"{existing_notes}\n[Coach Review] {review_note.strip()}".strip()
        conn.execute(
            """
            UPDATE sports_assessments
            SET status = ?, coach_id = ?, notes = ?, reviewed_at = ?
            WHERE id = ?
            """,
            (decision, coach_id, combined, now_iso, assessment_id),
        )
    return True, f"Assessment marked as {decision}."


# ---------------------------------------------------------------------------
# Coach Feedback & Training Plans
# ---------------------------------------------------------------------------

def add_coach_feedback(
    coach_id: int,
    student_id: int,
    title: str,
    comments: str,
    feedback_type: str = "feedback",
    assessment_id: Optional[int] = None,
    training_focus: str = "",
    rating: int = 4,
    priority: str = "Medium",
    drill_recommendations: str = "",
    db_path: Optional[Path] = None,
) -> int:
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO coach_feedback (
                coach_id, student_id, assessment_id, feedback_type,
                title, comments, training_focus, rating, priority, drill_recommendations
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                coach_id,
                student_id,
                assessment_id,
                feedback_type,
                title.strip(),
                comments.strip(),
                training_focus.strip(),
                int(rating),
                priority,
                drill_recommendations.strip(),
            ),
        )
        return int(cursor.lastrowid)


def get_student_feedback(
    student_id: int,
    feedback_type: str = "All",
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    sql = """
        SELECT cf.*, c.full_name AS coach_name, cp.organization AS coach_org,
               sa.sport AS assessment_sport, sa.overall_score AS assessment_score
        FROM coach_feedback cf
        JOIN users c ON c.id = cf.coach_id
        LEFT JOIN coach_profiles cp ON cp.user_id = cf.coach_id
        LEFT JOIN sports_assessments sa ON sa.id = cf.assessment_id
        WHERE cf.student_id = ?
    """
    params: List[Any] = [student_id]
    if feedback_type and feedback_type != "All":
        sql += " AND cf.feedback_type = ?"
        params.append(feedback_type)
    sql += " ORDER BY cf.created_at DESC, cf.id DESC"
    with get_connection(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def get_coach_feedback_history(
    coach_id: Optional[int] = None,
    feedback_type: str = "All",
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    sql = """
        SELECT cf.*, u.full_name AS student_name, sp.selected_sport,
               c.full_name AS coach_name
        FROM coach_feedback cf
        JOIN users u ON u.id = cf.student_id
        JOIN users c ON c.id = cf.coach_id
        LEFT JOIN student_profiles sp ON sp.user_id = cf.student_id
        WHERE 1=1
    """
    params: List[Any] = []
    if coach_id is not None:
        sql += " AND cf.coach_id = ?"
        params.append(coach_id)
    if feedback_type and feedback_type != "All":
        sql += " AND cf.feedback_type = ?"
        params.append(feedback_type)
    sql += " ORDER BY cf.created_at DESC, cf.id DESC"
    with get_connection(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Recruitment & Shortlisting
# ---------------------------------------------------------------------------

def shortlist_athlete(
    recruiter_id: int,
    student_id: int,
    tags: str = "",
    notes: str = "",
    priority: str = "Medium",
    db_path: Optional[Path] = None,
) -> Tuple[bool, str]:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO shortlisted_athletes (recruiter_id, student_id, tags, notes, priority)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(recruiter_id, student_id) DO UPDATE SET
                tags = excluded.tags,
                notes = excluded.notes,
                priority = excluded.priority
            """,
            (recruiter_id, student_id, tags.strip(), notes.strip(), priority),
        )
    return True, "Athlete saved to your shortlist."


def remove_shortlisted_athlete(
    recruiter_id: int,
    student_id: int,
    db_path: Optional[Path] = None,
) -> Tuple[bool, str]:
    with get_connection(db_path) as conn:
        conn.execute(
            "DELETE FROM shortlisted_athletes WHERE recruiter_id = ? AND student_id = ?",
            (recruiter_id, student_id),
        )
    return True, "Athlete removed from shortlist."


def get_shortlisted_athletes(
    recruiter_id: int,
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT sa_s.id AS shortlist_id, sa_s.tags, sa_s.notes,
                   sa_s.priority, sa_s.created_at AS shortlisted_at,
                   u.id AS user_id, u.full_name, u.username,
                   sp.age, sp.gender, sp.location, sp.selected_sport,
                   sp.experience_level, sp.position, sp.eligibility_status,
                   COALESCE(latest.overall_score, 0.0) AS latest_score,
                   COALESCE(latest.fitness_score, 0.0) AS latest_fitness,
                   COALESCE(latest.source_label, 'No Assessment') AS latest_source,
                   pr.talent_tier, pr.fitness_status
            FROM shortlisted_athletes sa_s
            JOIN users u ON u.id = sa_s.student_id
            LEFT JOIN student_profiles sp ON sp.user_id = u.id
            LEFT JOIN sports_assessments latest ON latest.id = (
                SELECT id FROM sports_assessments
                WHERE student_id = u.id
                ORDER BY created_at DESC, id DESC LIMIT 1
            )
            LEFT JOIN performance_results pr ON pr.assessment_id = latest.id
            WHERE sa_s.recruiter_id = ?
            ORDER BY
                CASE sa_s.priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
                COALESCE(latest.overall_score, 0.0) DESC
            """,
            (recruiter_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def is_athlete_shortlisted(
    recruiter_id: int,
    student_id: int,
    db_path: Optional[Path] = None,
) -> bool:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT 1 FROM shortlisted_athletes WHERE recruiter_id = ? AND student_id = ?",
            (recruiter_id, student_id),
        ).fetchone()
    return row is not None


def create_recruitment_request(
    recruiter_id: int,
    student_id: int,
    sport: str,
    program_name: str,
    position_offered: str = "",
    message: str = "",
    scholarship_tier: str = "Standard Trial",
    db_path: Optional[Path] = None,
) -> Tuple[bool, str, Optional[int]]:
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO recruitment_requests (
                recruiter_id, student_id, sport, position_offered,
                program_name, message, scholarship_tier, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 'pending')
            """,
            (
                recruiter_id,
                student_id,
                sport,
                position_offered.strip(),
                program_name.strip(),
                message.strip(),
                scholarship_tier,
            ),
        )
        return True, "Recruitment invitation sent.", int(cursor.lastrowid)


def get_recruitment_requests_for_student(
    student_id: int,
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT rr.*, r.full_name AS recruiter_name,
                   rp.organization, rp.designation, rp.location AS recruiter_location
            FROM recruitment_requests rr
            JOIN users r ON r.id = rr.recruiter_id
            LEFT JOIN recruiter_profiles rp ON rp.user_id = rr.recruiter_id
            WHERE rr.student_id = ?
            ORDER BY rr.created_at DESC, rr.id DESC
            """,
            (student_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_recruitment_requests_for_recruiter(
    recruiter_id: int,
    status: str = "All",
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    sql = """
        SELECT rr.*, s.full_name AS student_name, s.username AS student_username,
               sp.location AS student_location, sp.age AS student_age,
               sp.eligibility_status,
               COALESCE(latest.overall_score, 0.0) AS latest_score
        FROM recruitment_requests rr
        JOIN users s ON s.id = rr.student_id
        LEFT JOIN student_profiles sp ON sp.user_id = s.id
        LEFT JOIN sports_assessments latest ON latest.id = (
            SELECT id FROM sports_assessments
            WHERE student_id = s.id
            ORDER BY created_at DESC, id DESC LIMIT 1
        )
        WHERE rr.recruiter_id = ?
    """
    params: List[Any] = [recruiter_id]
    if status and status != "All":
        sql += " AND rr.status = ?"
        params.append(status)
    sql += " ORDER BY rr.created_at DESC, rr.id DESC"
    with get_connection(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def respond_recruitment_request(
    request_id: int,
    status: str,
    response_note: str = "",
    db_path: Optional[Path] = None,
) -> Tuple[bool, str]:
    if status not in ("accepted", "declined", "withdrawn", "pending"):
        return False, "Invalid recruitment status."
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE recruitment_requests
            SET status = ?, student_response = ?, updated_at = ?
            WHERE id = ?
            """,
            (status, response_note.strip(), now_iso, request_id),
        )
    return True, f"Invitation status updated to {status}."


def get_table_counts(db_path: Optional[Path] = None) -> Dict[str, int]:
    from database.models import TABLE_NAMES

    counts: Dict[str, int] = {}
    with get_connection(db_path) as conn:
        for table in TABLE_NAMES:
            row = conn.execute(f"SELECT COUNT(*) AS cnt FROM {table}").fetchone()
            counts[table] = int(row["cnt"]) if row else 0
    return counts
