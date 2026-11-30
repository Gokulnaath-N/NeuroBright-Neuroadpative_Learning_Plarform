# Agent 05: Senior Adaptive Learning & Educational AI Architect Investigation

**Branch:** `dragon` (`cc693f2`, read-only)  
**Date:** 2026-11-30  
**Scope:** End-to-end audit of learner state, study sessions, quiz evaluation, topic mastery, recommendations, and EEG-based adaptation across `ml_service/`, `frontend/Backend/`, and `frontend/src/`.

---

## 1. Adaptive-Learning Architecture (`VERIFIED`)

NeuroBright currently has **two disconnected, prototype-level adaptive mechanisms** and **zero** persisted knowledge tracing or topic mastery:
1. **Python EEG Hysteresis FSM (`ml_service/pipeline/adaptive/learning_engine.py`):** `AdaptiveLearningEngine` (plus a legacy unused variant in `src/adaptive/learning_engine.py`). Instantiated in `ml_service/api/main.py:37`, only reachable via `WS /ws/brain-state` (which never receives predictions).
2. **Frontend Course & Intervention UI (`frontend/src/features/course-chat/CourseChat.tsx`):** Local React state tracks module completion (`score >= 60`) and opens `BCIInterventionModal` when `bciState === 'DROWSY'`.

---

## 2. Learner-State Representation (`VERIFIED`)

- **MongoDB (`frontend/Backend/models/User.js:18-31`):**
  - `studySessions: [{ topic: String, attentionScore: Number, durationMinutes: Number, date: Date }]`
  - `coursesCompleted: Number (default 0)`, `skillsMastered: Number (default 0)`
  - **Missing:** No `TopicMastery`, `QuizAttempt`, `Course`, `responseTimeMs`, or `recommendedAction` models exist in code (`DOCUMENTATION ONLY` in `docs/architecture/database-design.md`).
- **Frontend React State (`CourseChat.tsx:187-210`):** Ephemeral in-memory `outline: OutlineItem[]` (`completed: boolean`), `quizResult: { score, correct, total }`, `bciState: 'FOCUSED' | 'NEUTRAL' | 'DROWSY'`. Lost on page refresh.
- **ML Service State (`learning_engine.py:25-28`):** Global singleton `self.difficulty = 5.0` (1–10 scale), `self.current_state`, `self.state_start_time`, `self.last_action` — **not scoped per user**.

---

## 3. Available Learner Signals (`VERIFIED`)

| Signal | Source & Location | Database / API | Real vs. Simulated |
|---|---|---|---|
| **Quiz Score & Correctness** | `CourseChat.tsx:755-768` (`handleSubmitQuiz`) | Local React state only; **not** sent to backend | **Real (Ephemeral)** — lost on refresh |
| **Module Completion** | `CourseChat.tsx:762-765` (`score >= 60`) | Local React state only | **Real (Ephemeral)** |
| **Study Session History** | `frontend/Backend/routes/userRoutes.js:7` (`POST /api/user/study-session`), read by `PersonalDashboardPage.tsx:64` | MongoDB `User.studySessions` | **Disconnected** — endpoint exists, never called by frontend |
| **BCI / Attention State (UI)** | `CourseChat.tsx:324-389` | Default `isAutoCycling=true` (15s timer); fallback polls 404 `/api/bci-state` | **Simulated** by default; **Broken** when toggled off |
| **Response Time / Attempts / Revision History** | — | — | **NOT FOUND** |
| **Collaboration Study Time & Leaderboard** | `CollaborationPage.tsx:138-147` | Local `setInterval` random `+1..5` | **Mocked / Simulated** |
| **WhatsApp Idle Reminder** | `GameifiedRoadmap.tsx:268-305` (5s idle timer) | `POST /api/reminders/whatsapp` | **Real API (Hardcoded phone)** |

---

## 4. Recommendation & Adaptation Decision Logic (`VERIFIED`)

### A. Python `AdaptiveLearningEngine` (`ml_service/pipeline/adaptive/learning_engine.py:16-96`)
Purely **rule-based with a 10-second duration threshold** (`HYSTERESIS_SECONDS = 10.0`):
1. If `state != self.current_state`: resets `state_start_time = timestamp`, returns `{'action': 'none', 'difficulty': self.difficulty}`.
2. If `timestamp - self.state_start_time >= 10.0`: calls `get_action(state)`:
   - `'focused'` → `difficulty = min(10.0, difficulty + 0.5)`, `action = 'increase_difficulty'`
   - `'drowsy'` → `action = 'trigger_break'`
   - `'stressed'` → `difficulty = max(1.0, difficulty - 0.5)`, `action = 'simplify_content'`
   - Anything else (including `'neutral'`!) → `action = 'none'`
- **Critique:** Once `duration >= 10.0`, **every** subsequent call (every 0.5s!) triggers `get_action()` without resetting `state_start_time`, rapidly saturating `difficulty` to `10.0` or `1.0` in ~5 seconds!

### B. Frontend Adaptation (`CourseChat.tsx:336-338,392-396,762-767`)
- **Rule 1:** If `bciState === 'DROWSY'` while `activeModule` is open → `setShowIntervention(true)` (opens `BCIInterventionModal`: VR Focus Game, Break Timer, or Leaderboard).
- **Rule 2:** If quiz `score >= 60` → marks module completed and triggers `fetchProjectSuggestions(activeModule)` (Gemini/Groq).
- **No** adaptive explanation simplification, **no** quiz difficulty adaptation, and **no** spaced-repetition/revision recommendations exist.

---

## 5. EEG Integration & Safety Assessment (`VERIFIED`)

- **Fields Consumed:** `AdaptiveLearningEngine.update(state, timestamp)` consumes only the smoothed `state` string and wall-clock `timestamp`; it **ignores `confidence`**, **ignores `band_powers`**, and **handles `'stressed'` instead of `'neutral'`** (which `config.yaml` uses).
- **Persistence:** EEG predictions are **not** persisted to MongoDB or `/api/history` (stub).
- **Safety / Overreaction Risks:**
  - In `CourseChat.tsx`, `bciState === 'DROWSY'` triggers `setShowIntervention(true)` **immediately on a single state update** (no confidence threshold, no duration check).
  - In `ml_service/api/main.py:88`, `adaptive_engine.update()` is called inside the WebSocket loop per connected client, causing multi-client state corruption, and `AdaptiveLearningEngine` is a global singleton rather than per-learner.
  - Missing/low-quality EEG signals (`SignalQualityError` or flatline) are not surfaced to the adaptive layer.

---

## 6. Real vs. Simulated Summary & Recommended Improvements

| Area | Status | Recommended Fix |
|---|---|---|
| **Topic Mastery & Quiz Persistence** | Missing (`NOT FOUND`) | Add `QuizAttempt` & `TopicMastery` Mongoose models (`docs/architecture/database-design.md`) and persist `handleSubmitQuiz` (`P1`) |
| **Adaptive Recommendations** | Missing (`NOT FOUND`) | Implement transparent EWMA mastery estimator (correctness, response time, attempts) producing `revise_topic`, `try_simpler_explanation`, `attempt_practice_quiz`, `continue_next_topic` (`P1`) |
| **CourseChat BCI Loop** | Simulated / Broken (`VERIFIED`) | Remove 15s auto-cycle as default; decouple experimental offline EEG insights from live tutoring (`P0`) |
| **AdaptiveLearningEngine** | Buggy (`VERIFIED`) | Scope per session, add cooldown after action trigger, consume `confidence` threshold, align `'neutral'` vs `'stressed'` (`P2`) |
| **PersonalDashboardPage** | Partially Disconnected (`VERIFIED`) | Wire study sessions, mastery scores, and remove dead `Skills Matrix` / `Certifications` buttons (`P1`) |
