# GDAnalyzer – AI-Based Group Discussion Evaluation System

GDAnalyzer is a multimodal, AI-powered assessment platform designed to systematically evaluate, score, and provide actionable feedback on candidate performance in Group Discussions (GDs).

By synthesizing acoustic speech features, automated speech-to-text diarization, semantic natural language processing, sentiment tone analysis, and visual behavioral tracking, GDAnalyzer delivers objective, unbiased, and mathematically transparent evaluation dossiers.

---

## Key Features & AI Modules

1. **Speaker Identification & Diarization:** Tracks speaking floor time, turn counts, and enforces a strict 2-minute speaking cap per turn to penalize monopolization.
2. **Speech-to-Text Transcription:** Fast, accurate ASR powered by Faster-Whisper with speaker tagging and segment timestamps.
3. **Speech Quality & Fluency Analysis:** Calculates Words Per Minute (WPM), speech-to-pause ratios, articulation rates, and hesitation filler word frequencies.
4. **Discussion Content & Relevance Analysis:** Leverages Sentence Transformers semantic cosine similarity against discussion topics with fallback bag-of-words representations.
5. **Sentiment & Tone Analysis:** Computes VADER sentiment polarity and emotional stability across participant contributions.
6. **Facial Expression & Emotion Tracking:** MediaPipe and OpenCV face tracking measuring attentiveness, positive engagement, and conversational demeanor.
7. **Gesture & Body Language Detection:** Tracks posture openness, head movement frequency, and nodding metrics.
8. **Transparent Weighted Scoring:**
   $$\text{Final Score} = 0.40 \times \text{Relevance} + 0.30 \times \text{Participation} + 0.20 \times \text{Structure} + 0.10 \times \text{Initiative}$$
9. **Executive PDF & CSV Dossiers:** Generates formal evaluation summaries with radar charts, dimension breakdowns, and tailored prescriptive feedback.

---

## System Architecture

```
┌────────────────────────────────────────────────────────┐
│           React Frontend (JavaScript + JSX)            │
│  - Vite + React Router (22 Navigation Pages)           │
│  - Recharts Visualizations + Lucide React Icons        │
│  - Strict Custom CSS (No Tailwind/Bootstrap)           │
│  - Port 3000 (Proxies /api to Backend)                 │
└──────────────────────────┬─────────────────────────────┘
                           │ HTTP / JSON REST APIs
┌──────────────────────────▼─────────────────────────────┐
│               Python FastAPI AI Backend                │
│  - Port 5050 (or Port 8000 locally)                    │
│  - Pydantic v2 Request Validation                      │
│  - 15 Core AI Modules Preserved & Hardened             │
│  - Faster-Whisper, Sentence-Transformers, VADER        │
│  - OpenCV, MediaPipe, DeepFace Integration             │
└──────────────────────────┬─────────────────────────────┘
                           │
┌──────────────────────────▼─────────────────────────────┐
│             SQLite Relational Database                 │
│  - backend/data/history.db                             │
│  - Users, Participants, Sessions, Evaluations, Reports │
│  - Upgrade-ready for PostgreSQL                        │
└────────────────────────────────────────────────────────┘
```

---

## Local Setup & Run Guide (Windows CMD / VS Code)

Follow these exact commands to run GDAnalyzer locally on Windows:

### Step 1: Open Terminal in VS Code
Open VS Code in the project root directory (`GDAnalyzer/`).

### Step 2: Install Backend Dependencies
Open a Command Prompt (`cmd.exe`) in VS Code:

```cmd
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
cd ..
```

*Note: If you already have Python installed globally, you can install directly via:*
```cmd
pip install fastapi uvicorn pydantic python-multipart fpdf2 nltk sentence-transformers faster-whisper opencv-python mediapipe deepface
```

### Step 3: Install Frontend Dependencies
In the same or a second terminal window in the root directory:

```cmd
npm install
```

---

## Starting the Application

### Option A: Standard Full-Stack Runner (Recommended)
You can run both the Python FastAPI backend and the React dev server in two separate terminals:

#### Terminal 1 (Python FastAPI Backend):
```cmd
python -m uvicorn backend.main:app --host 127.0.0.1 --port 5050 --reload
```
*The FastAPI backend will start at `http://127.0.0.1:5050` with interactive API docs available at `http://127.0.0.1:5050/docs`.*

#### Terminal 2 (React Frontend):
```cmd
npm run dev
```
*The React frontend will start at `http://localhost:3000`. All requests to `/api` are automatically proxied to the FastAPI server.*

---

## Running the Automated Test Suite

To run all 136 backend unit tests, AI pipeline tests, and API verification tests:

```cmd
pytest backend/tests
```

Or run individual test modules:
```cmd
pytest backend/tests/test_scoring.py
pytest backend/tests/test_api_endpoints.py
pytest backend/tests/test_pipeline_report.py
```

---

## 5-Section Navigation Architecture (22 Pages)

1. **Authentication**
   - Public Landing Page (`/`)
   - Split-Screen Login (`/login`)
   - Register (`/register`)
   - Forgot Password (`/forgot-password`)
2. **Main Dashboard**
   - Dashboard Overview (`/app/dashboard`)
   - GD Sessions (`/app/sessions`)
   - Create GD Session (`/app/sessions/create`)
3. **Evaluation (Collapsible Submenu for 8 AI Modules)**
   - Live Monitoring Cockpit (`/app/evaluation/live`)
   - Speaker Identification & Floor Diarization (`/app/evaluation/speaker-id`)
   - Speech-to-Text Transcription (`/app/evaluation/speech-to-text`)
   - Speech Quality & Hesitation Analysis (`/app/evaluation/speech-quality`)
   - Discussion Content Analysis (`/app/evaluation/content-analysis`)
   - Sentiment & Polarity Analysis (`/app/evaluation/sentiment`)
   - Facial Expression Recognition (`/app/evaluation/facial-expression`)
   - Gesture & Body Language Detection (`/app/evaluation/gesture-detection`)
   - Scoring & Report Synthesis (`/app/evaluation/scoring`)
4. **Results**
   - Individual Reports (`/app/results/individual`)
   - Comparison Reports (`/app/results/comparison`)
   - Export Reports (`/app/results/export`)
5. **Management**
   - Participants Directory (`/app/management/participants`)
   - Session History & Archive (`/app/management/history`)
   - Calibration & Rubric Settings (`/app/management/settings`)
   - Profile & Infrastructure Health (`/app/management/profile`)

---

## Design System Tokens

The application strictly adheres to the custom CSS design system extracted from the project references:

```css
--primary: #3867F5;
--primary-dark: #2853D9;
--ai-purple: #8755E8;
--sidebar-bg: #101A35;
--main-bg: #F5F7FC;
--card-bg: #FFFFFF;
--text-primary: #17233D;
--text-secondary: #78849B;
--border-color: #E6EAF2;
--success: #16A36A;
--warning: #E8A23B;
--danger: #E05252;
```
