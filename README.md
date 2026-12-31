# 🏅 NEXATHLETE AI
### Discover Talent. Measure Performance. Connect Opportunities.

**An AI-Powered Sports Talent Assessment & Direct Recruitment Platform**

🌐 **Live Demo:** [Add Your Streamlit Deployment URL Here]

📂 **GitHub Repository:** [NEXATHLETE AI](https://github.com/KAVINPRADEEP1307/AI-Powered-Sports-Talent-Identification-and-Direct-Recruitment-Platform)

---

## 🚀 About the Project

NEXATHLETE AI is an intelligent sports technology platform designed to bridge the gap between emerging athletes, professional coaches, and sports recruiters.

The platform transforms traditional sports talent identification into a digital, data-driven process using performance analytics, biomechanical pose assessment, and role-based management.

Our mission is to make sports talent discovery more accessible, transparent, and efficient — helping talented athletes get noticed regardless of their background or location.

## ✨ Key Features

### 🔐 1. Smart Authentication
- Unified login system for Students, Coaches, and Recruiters.
- Secure password hashing using PBKDF2-HMAC-SHA256.
- Account registration and password recovery.
- Role-based access control.

### 🏃 2. Athlete Dashboard
- Personalized athlete profile and completion tracking.
- Sports performance assessment and analytics.
- Progress tracking with interactive charts.
- Biomechanical joint-angle visualization.
- Coach feedback and recruitment opportunities.
- Downloadable performance reports.

### 🎯 3. Coach Command Center
- Athlete squad management.
- Assessment review and approval.
- Searchable athlete performance records.
- Training recommendations and feedback.
- Athlete comparison and performance analytics.
- Training plan creation and report exports.

### 🔍 4. Recruiter Scouting Terminal
- Centralized athlete talent pool.
- Advanced athlete discovery filters.
- Performance-based talent identification.
- Athlete profile and assessment reports.
- Shortlisting with priority and notes.
- Recruitment invitations and response tracking.

### 🤖 5. AI Sports Assessment
- Webcam-based pose capture.
- Image and video-based assessment.
- OpenCV image processing.
- MediaPipe pose landmark detection.
- Skeleton overlay and joint-angle analysis.
- Approximate movement and jump metrics.
- Demo Simulation Mode when full pose detection is unavailable.

## 🛠️ Technology Stack

| Component | Technologies |
|---|---|
| Frontend | Streamlit |
| Backend | Python |
| Database | SQLite |
| Computer Vision | OpenCV |
| Pose Estimation | MediaPipe |
| Data Visualization | Plotly |
| Security | PBKDF2-HMAC-SHA256 |
| Data Export | CSV |

## 🏗️ System Architecture

The platform is organized into independent modules:

- **Authentication Layer:** Secure login and role verification.
- **Application Layer:** Separate dashboards for each user role.
- **Assessment Layer:** Sports performance and pose analysis.
- **Analytics Layer:** Interactive charts and performance insights.
- **Database Layer:** SQLite-based data persistence.
- **Recruitment Layer:** Athlete discovery and recruitment workflow.

## 👤 Demo Login Credentials

| User Role | Username | Password |
|---|---|---|
| Student | student1 | Student@123 |
| Coach | coach1 | Coach@123 |
| Recruiter | recruiter1 | Recruiter@123 |

*These are demonstration credentials for testing the application.*

## ⚙️ Installation & Execution

**Step 1: Clone the repository**

```bash
git clone https://github.com/KAVINPRADEEP1307/AI-Powered-Sports-Talent-Identification-and-Direct-Recruitment-Platform.git
```

**Step 2: Enter the project folder**

```bash
cd AI-Powered-Sports-Talent-Identification-and-Direct-Recruitment-Platform
```

**Step 3: Install dependencies**

```bash
pip install -r requirements.txt
```

**Step 4: Run the application**

```bash
python -m streamlit run app.py
```

## 🗄️ Database Design

The application uses SQLite with the following tables:

1. users
2. student_profiles
3. coach_profiles
4. recruiter_profiles
5. sports_assessments
6. performance_results
7. coach_feedback
8. recruitment_requests
9. shortlisted_athletes

## 🌍 Deployment

NEXATHLETE AI is designed to be deployed using **Streamlit Community Cloud**.

**Live Application:** [https://7smgexvug8warzzmekf2ua.streamlit.app/]

## 🔮 Future Enhancements

- Advanced AI-based sports talent scoring.
- More accurate real-time biomechanical analysis.
- Mobile application integration.
- Cloud-based database and athlete records.
- Geographical talent discovery and scouting.
- Direct connections with sports academies and institutions.

## 🎯 Project Vision

**Every talented athlete deserves an opportunity to be discovered.**

NEXATHLETE AI aims to connect sports talent with the right opportunities through technology, performance intelligence, and digital recruitment.

---

**Built with ❤️ using Python, Streamlit, OpenCV, MediaPipe & SQLite.**
