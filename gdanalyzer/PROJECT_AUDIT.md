# PROJECT AUDIT: GDAnalyzer – AI-Based Group Discussion Evaluation System

**Date:** October 30, 2026  
**Auditor:** Senior Full-Stack Developer, AI/ML Engineer, UI/UX Designer & Software Architect  
**Project:** GDAnalyzer (Migration from Streamlit Python App to Production Full-Stack React + FastAPI Application)  

---

## 1. Executive Summary

An exhaustive technical audit has been conducted on the provided materials:
1. `ai-gd-evaluator.zip`: Complete existing Python Streamlit application with 15 core modules, 15 test suites, sample data, scripts, and SQLite history database layer.
2. `AI_Group_Discussion_Evaluation_System.pdf`: Official project definition specifying the 8 core working modules, objectives (time tracking within 2-minute slots, speech quality analysis, content relevance, sentiment analysis, facial expression recognition, gesture detection, scoring & feedback reporting), and educational/corporate applications.
3. `AI Image.zip`: Four comprehensive UI/UX reference designs representing:
   - **Main Dashboard**: Dark navy sidebar (`#101A35`), KPI summary cards (Total GD Sessions, Total Participants, Completed Evaluations, Average Score), dynamic Session Activity and Participant Performance analytics, Recent GD Sessions table, and Quick Actions.
   - **Live Monitoring / Live Evaluation Dashboard**: Real-time session timer, topic banner, participant video cards with speaking badges and waveform audio levels, real-time speech analytics, live synchronized transcription, and multi-modal indicator meters.
   - **Login Experience**: Enterprise split-screen branding on the left with AI features and security highlights, and sleek authentication form on the right.
   - **AI Evaluation Dashboard / Reports**: Comprehensive participant performance breakdown, topic relevance radar/bar metrics, speech fluency and filler breakdown, tone distribution, and feedback.

---

## 2. Inventory of Existing Codebase & Assets

### 2.1 File Tree & Structure
```
ai-gd-evaluator/
├── config.py                       # Global thresholds, score weights, model names, constants
├── app.py                          # Streamlit monolithic frontend & controller
├── requirements.txt                # Core Python dependencies
├── requirements-video.txt          # Optional OpenCV / DeepFace / MediaPipe dependencies
├── modules/
│   ├── __init__.py
│   ├── transcription.py            # Audio validation, temporary storage, Faster-Whisper wrapper
│   ├── speaker_analysis.py         # Transcript parser, pyannote diarization, turn-merging
│   ├── speech_quality.py           # Words per minute, filler words, pauses, speech fluency indicator
│   ├── relevance.py                # Sentence Transformers (all-MiniLM-L6-v2) & BagOfWords embeddings
│   ├── content_analysis.py         # Vocabulary diversity, repeated words, turn-by-turn novelty
│   ├── sentiment.py                # VADER tone distribution (Positive, Neutral, Negative)
│   ├── visual_analysis.py          # OpenCV HaarCascades, optional MediaPipe & DeepFace
│   ├── participation.py            # Speaking duration, word shares, turn distribution
│   ├── scoring.py                  # Transparent weighted scoring formula (Relevance, Participation, Structure, Initiative)
│   ├── feedback.py                 # Evidence-linked actionable feedback generation
│   ├── report.py                   # PDF (fpdf2) & CSV export generation
│   ├── storage.py                  # SQLite history database (sessions & participant_results)
│   ├── pipeline.py                 # Central orchestrator integrating all analysis modules
│   └── features.py                 # Dynamic hardware/package capability detector
├── data/
│   ├── README.md
│   ├── relevance_eval.csv          # Author-labelled synthetic benchmark dataset
│   └── sample_transcript.txt      # Reference timestamped discussion transcript
├── assets/
│   ├── example_report.csv          # Shipped baseline CSV export
│   └── example_report.pdf          # Shipped baseline PDF report
├── docs/
│   ├── ARCHITECTURE.md             # System flowcharts and architectural documentation
│   ├── DEMO_SCRIPT.md              # Demonstration walkthrough guide
│   └── PRESENTATION_OUTLINE.md     # Academic/executive slide deck structure
└── tests/
    ├── conftest.py                 # Pytest test fixtures (offline BagOfWords embedder, mock segments)
    ├── test_app_smoke.py
    ├── test_app_workflow.py
    ├── test_final_alignment.py
    ├── test_final_audit.py
    ├── test_hardening.py
    ├── test_new_reports_app.py
    ├── test_participation.py
    ├── test_pipeline_report.py
    ├── test_relevance.py
    ├── test_scoring.py
    ├── test_speaker_analysis.py
    ├── test_speech_content_tone.py
    ├── test_transcription.py
    ├── test_v4_final.py
    ├── test_v5_demos.py
    ├── test_v6_final.py
    └── test_visual_analysis.py
```

---

## 3. Analysis of the Eight AI Modules

| Module # | Domain | Existing State | Underlying Algorithm | Production Integration Strategy |
|:---:|:---|:---|:---|:---|
| **1** | **Speaker Identification & Time Tracking** | Fully functional turn merging and duration calculations; optional `pyannote.audio` diarization. | Timestamp interval math, 2.0s gap threshold, turn aggregation, fair-share ratio. Optional HuggingFace token diarization. | Preserve diarization module; support manual participant tag assignment and browser audio stream speaker recognition. Explicitly distinguish diarization clusters from verified participant identities. |
| **2** | **Speech-to-Text** | Working with `faster-whisper` (base/tiny/small). | Faster-Whisper on CPU/int8 or CUDA/float16 with VAD filter. | Expose async job endpoint `/api/evaluation/transcribe` with progress streaming, transcript editing table, and transcript download (`.txt`, `.json`, `.vtt`). |
| **3** | **Speech Quality Analysis** | Working and mathematically verified. | WPM calculation, custom filler regex matching (always vs context-bound), pause detection (>1s pause, >3s long pause), 0-100 Fluency Index formula. | Connect directly to backend FastAPI service `/api/evaluation/speech-quality`. Provide real-time and post-session comparative charts. |
| **4** | **Discussion Content Analysis** | Fully functional with embedding models & fallback. | Cosine similarity with `all-MiniLM-L6-v2` against topic vector; Type-Token Ratio for vocabulary; turn-history similarity for novelty; structured discourse markers. | Expose `/api/evaluation/content` with topic relevance metrics, semantic similarity heatmap, vocabulary diversity statistics, and repetition warnings. |
| **5** | **Sentiment Analysis** | Working via VADER Sentiment. | Sentence tokenization; VADER compound polarity thresholding (+0.05 / -0.05). | Expose `/api/evaluation/sentiment` providing participant tone distributions (Positive, Neutral, Negative) and sentence-level tone breakdown. |
| **6** | **Facial Expression Recognition** | Experimental; OpenCV Haar Cascade face detection with optional DeepFace. | Sampled frames (1 frame/sec), frontal vs profile face visibility ratio, camera-facing percentage, optional DeepFace emotion breakdown. | Expose `/api/evaluation/visual` with clear status indicators: "Available (OpenCV)", "Experimental (DeepFace)", or "Unavailable". Browser video stream hooks for camera-facing presence. |
| **7** | **Gesture & Body Language Detection** | Experimental; MediaPipe Task Landmark integration. | Head movement from vertical bounding-box shift (>8% of face height); Hand and pose landmarks from MediaPipe Task models. | Graceful fallback when model `.task` files are not present. Clear status badges in UI: "Model File Required" / "Configured" / "Running". |
| **8** | **Scoring & Report Generation** | Transparent, mathematically normalized rule-based model. | Configurable weighted sum: Relevance (40%), Participation (30%), Structure (20%), Initiative (10%). Speech Quality & Novelty available as optional dimensions. | Expose `/api/evaluation/score`, `/api/reports/{id}`, `/api/reports/{id}/export/pdf`, and `/api/reports/{id}/export/csv`. Generate publication-quality reports. |

---

## 4. Identified Gaps, Bugs & Limitations in the Streamlit Version

1. **State Loss on Re-run:** Streamlit's execution model re-executes the script from top to bottom on any widget interaction, causing state loss, re-computations, and UI freezing on large media uploads.
2. **Lack of User Authentication:** The existing app had zero user authentication, user isolation, or multi-tenant management. All sessions shared one local SQLite database.
3. **No True Real-Time Monitoring:** Live discussion evaluation was impossible because Streamlit could not ingest live WebRTC/MediaStream browser video/audio feeds.
4. **No Participant Registry:** Participants were only free-text string labels inside transcripts; there was no participant database, profile management, or session assignment workflow.
5. **No Session CRUD Lifecycle:** Sessions could only be created as transient pipeline runs and saved to SQLite; they could not be scheduled, updated, drafted, or archived.
6. **No Separation of Concerns:** Frontend presentation, charting, AI inference, and database access were tangled inside `app.py`.

---

## 5. UI/UX Design System Specification (from Reference Screenshots)

The custom CSS design system strictly replicates the 4 reference designs from `AI Image.zip`:

### 5.1 Color Tokens
- `--primary`: `#3867F5` (Vibrant SaaS Blue)
- `--primary-dark`: `#2853D9` (Deep Accent Blue)
- `--ai-purple`: `#8755E8` (AI Gradient Purple)
- `--ai-purple-light`: `#F3E8FF` (Subtle AI Badge Background)
- `--sidebar-bg`: `#101A35` (Midnight Navy Sidebar)
- `--sidebar-hover`: `#19274E` (Sidebar Nav Item Active/Hover)
- `--main-bg`: `#F5F7FC` (Crisp Light Background)
- `--card-bg`: `#FFFFFF` (Pristine Card Background)
- `--text-primary`: `#17233D` (High Contrast Text)
- `--text-secondary`: `#78849B` (Muted Subtitle Text)
- `--border-color`: `#E6EAF2` (Clean Structural Border)
- `--success`: `#16A36A` (Emerald Success)
- `--warning`: `#E8A23B` (Warm Amber Warning)
- `--danger`: `#E05252` (Coral Red Danger)

### 5.2 Layout Architecture
- **Sidebar**: Fixed 250px width, dark navy `#101A35`, collapsible with persistent active states, logo header, section grouping, and user account pill.
- **Top Header**: Breadcrumbs / page title, quick search input, active notifications pill, AI system status badge, user avatar and dropdown.
- **Main Container**: Responsive grid layout with consistent card radius (14px), subtle box-shadow (`0 2px 10px rgba(16,26,53,0.06)`), and 24px padding.
- **Strict Compliance**: NO Tailwind CSS, NO Bootstrap, NO Material UI. Pure custom CSS with semantic classes and CSS variables.

---

## 6. Migration Plan & Architecture

### 6.1 Database Schema (SQLite with PostgreSQL compatibility)
- **`users`**: `id`, `name`, `email`, `password_hash`, `role`, `created_at`, `updated_at`
- **`participants`**: `id`, `user_id`, `name`, `email`, `avatar_url`, `notes`, `created_at`
- **`gd_sessions`**: `id`, `user_id`, `title`, `topic`, `status` (`draft`, `scheduled`, `active`, `completed`), `scheduled_time`, `duration_seconds`, `slot_seconds`, `expected_participants`, `created_at`, `updated_at`
- **`session_participants`**: `id`, `session_id`, `participant_id`, `role`, `allotted_slot_seconds`
- **`evaluation_results`**: `id`, `session_id`, `results_json`, `overall_score`, `generated_at`
- **`reports`**: `id`, `session_id`, `participant_id`, `score`, `feedback_json`, `metrics_json`, `created_at`
- **`app_settings`**: `id`, `user_id`, `default_slot_seconds`, `relevance_threshold`, `borderline_threshold`, `score_weights_json`, `privacy_consent_required`

### 6.2 Target Frontend Pages (22 Comprehensive Views)
1. **Public / Landing**:
   - `LandingPage.jsx`: Hero, features, 8 AI modules showcase, live GD workflow preview, CTA.
2. **Authentication**:
   - `Login.jsx`: Split-screen branded login experience.
   - `Register.jsx`: Split-screen registration with consent and password strength.
   - `ForgotPassword.jsx`: Password recovery flow.
3. **Main Dashboard**:
   - `DashboardOverview.jsx`: Key metrics (Sessions, Participants, Evaluations, Avg Score), performance charts, recent sessions, quick actions.
   - `GDSessions.jsx`: List, filter, search, session statuses.
   - `CreateGDSession.jsx`: Wizard to setup topic, rules, participants, allotted speaking slots.
4. **Evaluation (All 8 Core Modules + Live)**:
   - `LiveMonitoring.jsx`: Multi-camera simulation, browser mic/camera streams, live speech timer, speaker detection, real-time waveform, live transcript.
   - `SpeakerIdentification.jsx`: Speaker diarization, turn-taking timeline, time utilization meters against 2-minute slots.
   - `SpeechToText.jsx`: Audio/video upload, Faster-Whisper transcription, timestamped segments editor, download formats.
   - `SpeechQualityAnalysis.jsx`: WPM meter, filler word breakdown, pause duration histograms, Speech Fluency Indicator.
   - `ContentAnalysis.jsx`: Topic relevance similarity score, vocabulary diversity TTR, turn novelty and repetition detector.
   - `SentimentAnalysis.jsx`: Positive/Neutral/Negative tone distribution, sentence polarity timeline.
   - `FacialExpression.jsx`: Face visibility %, camera-facing indicator, DeepFace emotion charts, experimental status toggles.
   - `GestureDetection.jsx`: Head nod movements, hand movement frequency, posture stability meters.
   - `ScoringReport.jsx`: Transparent score breakdown radar, criteria weighting simulator, feedback generator.
5. **Results**:
   - `IndividualReports.jsx`: Deep-dive participant report with radar scores, evidence-linked feedback, strengths & areas for growth.
   - `ComparisonReports.jsx`: Side-by-side participant comparison table, speaking time vs score correlation, balance index.
   - `ExportReports.jsx`: PDF generation, CSV data export, print-optimized preview.
6. **Management**:
   - `Participants.jsx`: Participant directory, profile cards, performance histories.
   - `SessionHistory.jsx`: Historical discussion archive, audit trails, result lookups.
   - `Settings.jsx`: Global weights, thresholds, 2-minute slot configuration, privacy controls.
   - `Profile.jsx`: User profile, password management, role settings.

---

## 7. Audit Sign-off

The architectural audit confirms that all 8 AI algorithms and mathematical formulations in the original Python project are sound, well-documented, and ready for clean integration with FastAPI and the React frontend. Migration proceeds to Phase 2 (Backend Architecture & APIs) and Phase 3 (Frontend Foundation).
