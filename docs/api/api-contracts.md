# NeuroBright — API Contracts

**Base URLs (Local Dev):**
- **App Backend (Node/Express):** `http://localhost:5000`
- **AI & EEG Service (FastAPI):** `http://localhost:8000` (internal to Backend; Frontend does not call `:8000` directly in production flow)

---

## 1. Node.js App Backend Contracts (`:5000`)

### 1.1 Auth & Users (`/api/auth`, `/api/user`)
- `POST /api/auth/signup` — Body: `{ name, email, password, role?: "learner" | "educator" }` → `201 { _id, name, email, role, token }` (sets `httpOnly` `jwt` cookie).
- `POST /api/auth/login` — Body: `{ email, password }` → `200 { _id, name, email, role, token }`.
- `POST /api/auth/logout` → `200 { message }`.
- `GET /api/auth/me` (Protected) → `200 UserProfile`.
- `GET /api/health` → `200 { status: "ok", db: "connected" | "disconnected", ml_service: "ok" | "unreachable", uptime }`.

### 1.2 Courses & Multimodal Content (`/api/courses`, `/api/content`)
- `GET /api/courses` (Protected) → `200 { courses: CourseSummary[] }`.
- `POST /api/courses` (Protected, Educator) — Body: `{ title, description, topics: string[] }` → `201 Course`.
- `POST /api/content/upload` (Protected, `multipart/form-data`, max 25 MB) — Fields: `file`, `courseId`, `topic` → validates MIME/size, forwards to ML `/rag/ingest`, saves `ContentItem` in MongoDB → `201 { contentId, filename, sourceType, chunksIndexed, status }`.
- `GET /api/content?courseId=...` (Protected) → `200 { items: ContentItem[] }`.

### 1.3 AI Tutor, Explanations, Quizzes & Summaries (`/api/ai`)
- `POST /api/ai/tutor` (Protected)
  - Body: `{ courseId, topic, question, mode: "tutor" | "simple" | "step_by_step" | "visual", sessionId? }`
  - Response `200`:
    ```json
    {
      "answer": "string",
      "mode": "tutor",
      "grounded": true,
      "citations": [{ "contentId": "string", "title": "string", "chunkIndex": 0, "snippet": "string", "score": 0.84 }],
      "limitations": "string | null",
      "suggestedFollowUps": ["string"],
      "meta": { "model": "qwen3-4b-q4", "promptVersion": "tutor_v1", "latencyMs": 1420 }
    }
    ```
- `POST /api/ai/quiz/generate` (Protected)
  - Body: `{ courseId, topic, difficulty: "easy" | "medium" | "hard", numQuestions: 3..10 }`
  - Response `200`: `{ quizId, topic, difficulty, questions: [{ id, question, options: string[4], correctIndex: number, explanation: string, sourceRef?: string }] }`.
- `POST /api/ai/quiz/submit` (Protected)
  - Body: `{ quizId, courseId, topic, answers: [{ questionId, selectedIndex, responseTimeMs }] }`
  - Persists `QuizAttempt`, updates `TopicMastery`, computes adaptive recommendations → `200 { score, total, masteryScore, recommendations: Recommendation[] }`.
- `POST /api/ai/summary` (Protected)
  - Body: `{ courseId, topic }` → `200 { summary, keyConcepts: string[], revisionPlan: string[], citations: Citation[] }`.

### 1.4 Voice Tutor (`/api/voice`)
- `POST /api/voice/ask` (Protected, `multipart/form-data`, max 10 MB audio) — Fields: `audio` (wav/webm/mp3), `courseId`, `topic`, `language: "en" | "ta"`
  - Response `200`: `{ transcript, language, tutorResponse: TutorResponse, audioBase64, audioMime: "audio/wav", latencies: { asrMs, ragMs, ttsMs } }`.

### 1.5 Progress, Analytics & Experimental EEG (`/api/analytics`, `/api/eeg`)
- `GET /api/analytics/learner` (Protected) → `200 { mastery: TopicMastery[], recentSessions: StudySession[], recommendations: Recommendation[] }`.
- `GET /api/analytics/educator` (Protected, Educator) → `200 { learnersCount, activeSessionsCount, topicMasteryAvg: [...], recentActivity: [...] }`.
- `GET /api/eeg/recordings` (Protected) → lists available local `.csv` recordings in `ml_service/data/raw/`.
- `POST /api/eeg/analyze` (Protected) — Body: `{ filename, windowIndex?: number }` → proxies to ML `/eeg/analyze` → `200 { experimentalDisclaimer, modelVersion, signalQuality, predictedState, confidence, stateDistribution, bandPowers }`.

---

## 2. Python AI & EEG FastAPI Service Contracts (`:8000`)

All responses use strict Pydantic v2 models (`ml_service/api/schemas.py`).

- `GET /health` → `200 { status: "ok", gpu_available: bool, vram_free_mb: float, loaded_models: string[], version: string }`
- `POST /rag/ingest` — `file` + `{ content_id, course_id, topic, source_type }` → `200 { content_id, chunks_indexed, modalities_processed, warnings }`
- `POST /rag/query` — `{ course_id, topic, query, top_k }` → `200 { chunks: RetrievedChunk[] }`
- `POST /workflows/tutor` — `{ user_id, course_id, topic, question, mode, learner_mastery }` → `200 TutorResponse`
- `POST /workflows/quiz` — `{ course_id, topic, difficulty, num_questions }` → `200 QuizPayload`
- `POST /workflows/summary` — `{ course_id, topic, mastery_history }` → `200 SummaryPayload`
- `POST /multimodal/vision` — `image` + `{ question, course_id, topic }` → `200 { caption, answer, model_version, latency_ms }`
- `POST /voice/transcribe` — `audio` + `{ language }` → `200 { text, language, duration_s, latency_ms }`
- `POST /voice/synthesize` — `{ text, language }` → `200 { audio_base64, sample_rate, model_version, latency_ms }`
- `GET /eeg/recordings` → `200 { files: [{ filename, size_bytes, rows }] }`
- `POST /eeg/analyze` — `{ filename, max_windows?: 50 }` → `200 EEGAnalysisResponse` (includes `experimental: true`, `diagnostic: false`, `model_version`, `signal_quality`, `artifact_rejection_rate`, `predictions`, `band_powers`).
