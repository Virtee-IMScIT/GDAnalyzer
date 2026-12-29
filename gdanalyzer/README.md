# GDAnalyzer – AI-Based Group Discussion Evaluation

React (Vite) frontend + FastAPI backend + SQLite. Sessions, participants, evaluations and reports are stored per user.

## Quick start (VS Code terminal)

```bash
# one time
python -m venv .venv                      # Windows: python -m venv .venv   | Mac/Linux: python3 -m venv .venv
.venv\Scripts\activate                   # Windows PowerShell   (Mac/Linux: source .venv/bin/activate)
pip install -r backend/requirements.txt   # small core install (a few minutes at most)
npm install

# every time
npm run dev:all                           # starts backend (port 8000) AND frontend (port 3000)
```
Open **http://localhost:3000**, click **Register**, create an account, then create a session.
Run the two parts separately if you prefer: `npm run start:backend` and, in another terminal, `npm run dev`.

**There is no database to install or connect.** GDAnalyzer uses SQLite, a single file (`backend/data/history.db`)
that is created/opened automatically when the backend starts. Nothing to configure.

Optional heavy AI add-ons (PyTorch etc., several GB) are separate: `pip install -r backend/requirements-ai.txt`.
The app works without them.

## Troubleshooting
| Symptom | Cause / fix |
|---|---|
| Register/Login shows "Cannot reach the GDAnalyzer server" | Backend is not running. Use `npm run dev:all`, or start `npm run start:backend` and keep that terminal open. |
| `Backend packages are missing` | Run `pip install -r backend/requirements.txt` (inside the activated `.venv`). |
| `Python ... was not found` | Install Python 3.10+ from python.org and tick "Add to PATH"; reopen the terminal. |
| Port 8000 already in use | `set BACKEND_PORT=8001` (Windows) / `BACKEND_PORT=8001` (Mac/Linux) and also `BACKEND_URL=http://127.0.0.1:8001` for `npm run dev`. |
| Page opens but nothing happens on Login | Open the browser console (F12) and the backend terminal; send me the red error text. |
| Opened `dist/index.html` or ran only the frontend | The frontend needs the backend; always use `npm run dev:all`. |

## Environment variables
See `.env.example`. Key ones: `GDA_SECRET_KEY` (set in any shared deployment), `GDA_CORS_ORIGINS`,
`GDA_SEED_DEMO_DATA`, `GDA_EXPOSE_RECOVERY_CODE` (no e-mail provider is wired in, so locally the recovery code is
returned in the API response – set `false` when shared), `GD_DB_PATH`, `BACKEND_URL` (dev proxy).

Optional AI dependencies degrade gracefully when missing: `sentence-transformers` (better topic relevance; a
keyword-overlap estimate is used otherwise), `faster-whisper` (audio transcription), `mediapipe` + `opencv-python-headless<5`
(facial / gesture analysis on uploaded video; `/api/evaluation/visual/status` reports what is available).

## Workflow
Register/Login → Create Session (+participants) → **Evaluation › Live Monitoring** (start / pause / resume / end;
mark the current speaker, add transcript text) → *End & Evaluate* stores results → Individual Reports →
Comparison → Export (PDF / Excel / CSV) → Session History / Management.
Module pages (Speaker, Speech-to-Text, Speech Quality, Content, Sentiment, Scoring) analyse your latest evaluated
session, or any session you pick; the built-in sample is only used when chosen (badged **DEMO DATA**).

## What this update changed
**Fixed (defects found in the existing project)**
- Navigation: routes were mounted under `/app/*` while all links pointed to root paths. Routes now live at root; `/app/*` redirects.
- Authentication: API routes were unauthenticated and `/auth/me` returned a seeded user when logged out. Now signed JWTs (restart-safe),
  `require_user` on every non-auth route, protected frontend routes, real "Remember me", global 401 handling, verified
  `POST /auth/change-password` (profile update can no longer set a password), recovery codes expire and lock after 5 guesses.
- Data isolation: sessions, participants, reports, settings, history and exports are scoped per user (one user could previously see/delete another's data;
  `DELETE /history/clear` wiped everyone's history). Foreign-key `ON DELETE CASCADE` was declared but not enabled – now on.
- Fabricated data removed: dashboard API (hard-coded chart/score fallbacks), header notifications / "AI Engine Active", Participants/History/Profile fallback
  rosters, simulated Live Monitoring (`Math.random()`), invented "130 WPM / 2 fillers / Optimal" values, pre-filled Create form, fake "saved" confirmations.
- Features that did not work: Excel export (missing), session-based PDF/CSV export routes (frontend called routes that did not exist),
  Settings (never persisted correctly nor used – saved defaults now feed the scoring engine), sentence-level sentiment scores (always 0.0),
  sentiment/pace/filler chart field mismatches, Live Monitoring crash (`Clock` import), Content Analysis crash.
- Build: `npm install` failed (esbuild pin); OpenCV 5 broke face detection (pinned `<5`); dev proxy port (5050) did not match `start:backend` (8000); added one-command launcher `npm run dev:all`; heavy AI packages split into `requirements-ai.txt`.
- Demo seeding and default password are now opt-in.

**Restyled to the reference designs:** sidebar, header, footer, Login/Register/Forgot Password, Dashboard, Individual/Comparison/Export reports,
Participants, Session History, Settings, Profile, Live Monitoring, shared modal/confirm/table/card components (`src/styles/reference.css`).

## Verification performed
- Backend: 203 tests pass (new: auth enforcement, user isolation, dashboard real data, exports incl. XLSX, account security, sentiment, settings-applied).
- Browser (Playwright/Chromium, real servers, fresh DBs): login/logout/redirect-back/remember-me, registration validation, full live-session
  → evaluation → report → export → comparison journey, participant & session CRUD with confirm dialogs, settings & password change,
  all 19 app routes load with no JS errors or failed API calls, module pages use the user's own session.

## Known gaps / not done (please read)
- **Visual match is partial.** GD Sessions list, Create Session, the evaluation module pages (Speaker, Speech-to-Text, Speech Quality, Content, Sentiment,
  Facial, Gesture, Scoring) and the public landing page still use the earlier page styling (dark banner headers) inside the new shell; they were not
  re-laid-out to the reference. Live Monitoring follows the reference's design language but not its layout (no multi-participant video wall or 8 live module cards).
- Live speaker identification is **manual marking** by the evaluator; there is no real-time diarization. Transcript text is typed or comes from Speech-to-Text.
  Facial/Gesture analysis works on uploaded video only and was **not exercised** in testing (needs mediapipe models).
- `sentence-transformers` and `faster-whisper` paths were not run in my environment (fallbacks were).
- Google/Microsoft sign-in buttons from the login mock are omitted (no backend support). Notification and "Database" settings cards from the Management mock are not implemented.
- Responsive behaviour is implemented via breakpoints but was only spot-checked (login on mobile); tables scroll horizontally.
- 7 legacy test files for the retired Streamlit UI are excluded in `backend/tests/conftest.py` (not deleted).
- Rows created before ownership existed (`user_id` NULL) are assigned to the earliest account at startup.
- Scores are practice indicators, not validated assessments.
