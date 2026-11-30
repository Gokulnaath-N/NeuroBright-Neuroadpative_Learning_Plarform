# NeuroBright — 7-Day Execution Board

**Git Workflow:** `main` (protected) → `core` (integration) → `dragon` (AI/ML Lead) & `darshan` (Cloud/DevOps Lead). All work merges via PRs into `core`.

---

## Day 1: Audit, Architecture, Branches & Model Benchmarks
| ID | Task | Owner | Dependencies | Acceptance Criteria |
|---|---|---|---|---|
| D1-1 | Create `core`, `dragon`, `darshan` branches from `main` | `darshan` | Approval of audit | `git branch -a` shows `core`, `dragon`, `darshan`; `main` untouched |
| D1-2 | Fix 13 TypeScript errors in `EyeAnatomy.tsx` & `WaveSimulator.tsx` | `darshan` | D1-1 | `cd frontend && npx tsc --noEmit` and `npm run build` exit `0` |
| D1-3 | Remove hardcoded JWT fallback, stack leaks, & open WhatsApp routes; add `/api/health` | `darshan` | D1-1 | `auth.js`/`authMiddleware.js` require `JWT_SECRET`; `/api/health` returns DB + ML status |
| D1-4 | Resolve Python DLL / environment execution & remove broken `ml_service/venv` | `dragon` | D1-1 | `torch`, `transformers`, `faster-whisper`, `llama-cpp-python` import cleanly outside sandbox |
| D1-5 | Run local model benchmarks (`Qwen3-4B`, `Qwen3-1.7B`, `E5-small`, `SmolVLM2-500M`, `whisper-small`, `Kokoro-82M`) | `dragon` | D1-4 | `ml_service/benchmarks/results.json` records VRAM, RAM, latency, JSON validity |
| D1-6 | Create `docker-compose.yml` (MongoDB, Backend, ML Service, Frontend) + `.env.example` | `darshan` | D1-1 | Compose validates cleanly (`docker compose config` if Docker installed) |

## Day 2: EEG Productionization, Local LLM Runtime & RAG Ingestion
| ID | Task | Owner | Dependencies | Acceptance Criteria |
|---|---|---|---|---|
| D2-1 | Fix `process_pipeline.py` (artifact rejection *before* norm) & `train.py` (contiguous split *before* windowing) | `dragon` | D1-4 | Zero temporal leakage; retrained `eegnet_best.pth` + `.meta.json` saved with confusion matrix |
| D2-2 | Standardize `ml_service` EEG inference & `/eeg/recordings`, `/eeg/analyze` endpoints | `dragon` | D2-1 | Returns `experimental: true`, `model_version`, `signal_quality`, `band_powers` (filtered, `float`) |
| D2-3 | Implement `ModelRegistry` (lazy load, VRAM guard, sequential eviction, health check) | `dragon` | D1-5 | Peak VRAM ≤ 5,200 MiB across model switches; `/health` reports loaded models |
| D2-4 | Implement RAG ingestion (`rag/ingest.py`): PDF/TXT validation, chunking, `E5-small`, persistent FAISS/Chroma index | `dragon` | D2-3 | `POST /rag/ingest` indexes sample PDF & persists index across server restart |
| D2-5 | Add MongoDB models (`Course`, `ContentItem`, `StudySession`, `QuizAttempt`, `TopicMastery`) & upload proxy | `darshan` | D1-3, D2-4 | Node `/api/content/upload` validates file (≤25 MB), stores metadata, calls `/rag/ingest` |

## Day 3: RAG Grounding, Multimodal Vision & Audio/Video
| ID | Task | Owner | Dependencies | Acceptance Criteria |
|---|---|---|---|---|
| D3-1 | Implement `rag/retriever.py` (metadata filter `courseId`/`topic`) + grounded generator with citations | `dragon` | D2-4 | `POST /rag/query` & tutor return real chunk citations or explicit "no supporting material" |
| D3-2 | Integrate `SmolVLM2-500M` for image/diagram VQA & sampled-frame video captioning | `dragon` | D2-3 | `POST /multimodal/vision` answers diagram question; video ingestion extracts frames + transcript |
| D3-3 | Integrate `faster-whisper` (`whisper-small`) for audio/video transcription (EN + TA test) | `dragon` | D2-3 | `POST /voice/transcribe` transcribes English audio; Tamil accuracy & latency logged |
| D3-4 | Build RAG retrieval & grounding evaluation suite (`ml_service/evals/eval_rag.py`) | `dragon` | D3-1 | Evaluates ≥ 10 Q&A pairs + 5 negative probes; logs retrieval recall & groundedness |
| D3-5 | Build Node `/api/courses`, `/api/content` routes & CI workflow (`.github/workflows/ci.yml`) | `darshan` | D2-5 | GitHub Actions runs `tsc`, `npm run build`, `node --check`, and `pytest` |

## Day 4: Prompt Engineering & LangGraph Agent Workflows
| ID | Task | Owner | Dependencies | Acceptance Criteria |
|---|---|---|---|---|
| D4-1 | Create versioned prompt registry (`ml_service/prompts/v1/`) for all 7 prompt types | `dragon` | D3-1 | Prompts loaded with explicit `promptVersion`; regression test verifies formatting |
| D4-2 | Define Pydantic output schemas + bounded retry (max 2) for Tutor, Quiz, Summary | `dragon` | D4-1 | Malformed LLM JSON triggers retry then clean error; 0 unvalidated outputs returned |
| D4-3 | Implement 4 LangGraph workflows (Tutor, Explanation Adaptation, Quiz Gen, Summary/Revision) | `dragon` | D4-2 | Bounded loops, explicit state schema, tool validation, timeouts |
| D4-4 | Wire Node `/api/ai/tutor`, `/api/ai/quiz/generate`, `/api/ai/quiz/submit`, `/api/ai/summary` | `darshan` | D4-3, D2-5 | Authenticated end-to-end calls persist `QuizAttempt` & return structured responses |

## Day 5: Voice Experience & Adaptive Learning Intelligence
| ID | Task | Owner | Dependencies | Acceptance Criteria |
|---|---|---|---|---|
| D5-1 | Integrate `Kokoro-82M` English TTS (+ benchmark `IndicF5` Tamil TTS; gate if unreliable) | `dragon` | D2-3 | `POST /voice/synthesize` returns playable WAV; Tamil status documented honestly |
| D5-2 | Implement `/api/voice/ask` end-to-end (Audio → Whisper → RAG Tutor → Kokoro TTS) | `dragon` + `darshan` | D3-3, D4-3, D5-1 | Node `/api/voice/ask` returns transcript, answer, citations, and base64 audio |
| D5-3 | Implement `TopicMastery` estimator & adaptive recommendation engine in Node/ML | `darshan` + `dragon` | D4-4 | Quiz submit updates `masteryScore` and returns concrete recommendation |
| D5-4 | Add unit tests for EEG, RAG, Pydantic schemas, and Adaptive Mastery | `dragon` + `darshan` | D2-2, D4-2, D5-3 | `pytest` and Node tests pass |

## Day 6: Full-Stack Frontend Integration
| ID | Task | Owner | Dependencies | Acceptance Criteria |
|---|---|---|---|---|
| D6-1 | Remove all Gemini/Groq browser SDK calls & `VITE_API_KEY`; create centralized `src/services/api.ts` | `darshan` | D4-4 | Zero references to `GoogleGenerativeAI` or `api.groq.com` in `frontend/src/` |
| D6-2 | Connect `CourseChat.tsx` (refactored) to `/api/ai/tutor`, `/api/content/upload`, and "Simpler Explanation" | `dragon` + `darshan` | D6-1 | Learner uploads PDF/image, asks question, sees grounded answer + citations |
| D6-3 | Build Push-to-Talk Voice Tutor UI (record, transcript, answer, play/replay/stop) | `dragon` | D5-2, D6-1 | Full voice Q&A works in browser against local backend |
| D6-4 | Connect Quiz & `PersonalDashboardPage.tsx` (real mastery, sessions, recommendations; remove dead buttons) | `darshan` | D5-3, D6-1 | Completing quiz updates dashboard chart & mastery cards |
| D6-5 | Build Educator Dashboard + Experimental EEG Insights panel (offline CSV analysis) | `darshan` + `dragon` | D2-2, D6-1 | Educator sees persisted learner stats; EEG panel shows experimental disclaimer & real analysis |

## Day 7: End-to-End Testing, Benchmarking & Release Candidate
| ID | Task | Owner | Dependencies | Acceptance Criteria |
|---|---|---|---|---|
| D7-1 | Run full `pytest`, Node API tests, `tsc --noEmit`, `npm run build` | `darshan` + `dragon` | Day 6 | All automated suites pass |
| D7-2 | Execute 20-point Definition-of-Done E2E verification & record final GPU/latency benchmarks | `dragon` + `darshan` | D7-1 | All 20 DoD items verified or explicitly documented with fallback |
| D7-3 | Update `README.md`, `QUICKSTART.md`, merge `dragon` & `darshan` PRs into `core`, tag RC | `darshan` + `dragon` | D7-2 | `core` has clean RC; `main` remains untouched |
