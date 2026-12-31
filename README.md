# NEXATHLETE AI
**AI-Powered Sports Talent Assessment & Routing Platform**

A full-stack Python & Streamlit web application connecting **Students (Athletes)**, **Coaches**, and **Recruiters** through SQLite persistence, role-based authentication, interactive Plotly analytics, and OpenCV + MediaPipe biomechanical pose assessment.

---

## Features

- **Unified Role-Based Authentication**: Dark sports-themed login portal with Show/Hide password, role verification, Create Account registration, Forgot Password recovery via hashed security Q&A, and PBKDF2-HMAC-SHA256 salted password hashing stored in SQLite.
- **Student Dashboard**: Personal athlete hub with profile completion tracking, AI/demo assessment lab, progress trajectory charts, sport benchmark radar, biomechanical joint angle inspection, coach feedback feed, recruitment opportunity responses, and CSV report export.
- **Coach Command Center**: Squad readiness overview, pending assessment review/approval queue, searchable multi-filter athlete roster, live/upload/demo assessment capture for any athlete, side-by-side comparison radar, direct feedback studio, training plan builder, and CSV reporting.
- **Recruiter Scouting Terminal**: Talent pool analytics, recruitment funnel, multi-criteria discovery filters (sport, age, location, performance score, eligibility), complete athlete dossiers, shortlist management with priorities/tags/notes, invitation dispatch & response tracking, and CSV exports.
- **AI Sports Assessment (`OpenCV + MediaPipe`)**:
  - Live webcam snapshot pose capture (`st.camera_input`)
  - Uploaded photo & video analysis (`.jpg`, `.png`, `.mp4`, `.mov`, `.avi`) with skeleton overlay, joint angle trajectories, and approximate jump/motion metrics
  - Clearly labeled **Demo Simulation Mode** when camera hardware or MediaPipe Pose Solutions is unavailable

---

## Project Structure

```text
NEXATHLETE_AI/
├── app.py
├── requirements.txt
├── README.md
├── .streamlit/config.toml
├── database/
│   ├── db.py
│   └── models.py
├── auth/
│   ├── login.py
│   ├── register.py
│   └── security.py
├── dashboards/
│   ├── student_dashboard.py
│   ├── coach_dashboard.py
│   └── recruiter_dashboard.py
├── modules/
│   ├── assessment.py
│   ├── pose_detection.py
│   ├── performance.py
│   └── recruitment.py
├── components/
│   ├── sidebar.py
│   ├── cards.py
│   └── charts.py
├── pages/
│   ├── profile.py
│   ├── settings.py
│   └── reports.py
├── assets/
│   ├── images/
│   ├── logo/
│   └── uploads/
└── data/
    └── sample_data.py
```

---

## Installation & Run

```powershell
cd C:\Users\kavin\.gemini\antigravity\scratch\NEXATHLETE_AI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

> **Note on MediaPipe**: If you install `mediapipe>=0.10.30` where `mp.solutions.pose` is deprecated, NEXATHLETE AI automatically detects the runtime and switches to its clearly labeled OpenCV fallback / Demo Simulation mode. For full 33-landmark `mp.solutions.pose` skeleton rendering, install `mediapipe==0.10.21`.

---

## Demo Login Accounts

All demo credentials are stored **hashed** in SQLite (`database/nexathlete.db`) and authenticated directly against the database:

| Role | Username | Password |
|---|---|---|
| **Student** | `student1` | `Student@123` |
| **Coach** | `coach1` | `Coach@123` |
| **Recruiter** | `recruiter1` | `Recruiter@123` |

*Forgot Password demo recovery answers*: `student1` → `Chinnaswamy`, `coach1` → `Bengaluru`, `recruiter1` → `National Public School`.

---

## SQLite Tables

1. `users`
2. `student_profiles`
3. `coach_profiles`
4. `recruiter_profiles`
5. `sports_assessments`
6. `performance_results`
7. `coach_feedback`
8. `recruitment_requests`
9. `shortlisted_athletes`
