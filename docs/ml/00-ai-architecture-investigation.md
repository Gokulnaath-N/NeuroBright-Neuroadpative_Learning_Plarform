# Agent 00: Principal AI System Architecture Investigation

**Author:** Agent 00 (Principal AI System Architect & Documentation Auditor)  
**Date:** 2026-11-30  
**Primary Source of Truth Branch:** `dragon` (`cc693f2`)  
**Scope:** Read-only architectural, documentation, and dependency baseline across `dragon` (no application code modified).

---

## 1. Git Branch Verification & Cross-Branch Comparison

Verified via read-only Git commands (`git branch --show-current`, `git status -s`, `git diff --stat`):

- **Checked-out branch:** `dragon` (clean working tree).
- **`core` vs `dragon`:** Identical (`git diff --stat core..dragon` returned 0 differences; both point to `cc693f2`).
- **`main` vs `dragon`:** `dragon` is ahead of `main` (`4587b4c`) by **18 files (+982 lines)** added in Day 0 (`cc693f2`): `.gitignore` (+10 lines), `.github/PULL_REQUEST_TEMPLATE.md`, `docs/**` (13 Markdown files), `ml_service/README.md`, `scripts/check-env.ps1`, and `scripts/validate-env.py`.
- **Application Source Code Parity:** All existing application source files (`frontend/src/`, `frontend/Backend/`, `ml_service/api/`, `ml_service/pipeline/`, `ml_service/config/`, `src/`, `app.py`) are **identical** across `main`, `core`, and `dragon`.
- **Missing Target Directories:** `shared/` and `tests/` do **not** exist in `dragon` (`Test-Path` returned `False` for both).

---

## 2. Documentation Consistency Matrix

| Document | Architectural / Implementation Claim | Source-Code Evidence (`dragon`) | Status | Required Clarification |
|---|---|---|---|---|
| `docs/architecture/current-state-audit.md` | `CourseChat.tsx` polls `GET :8000/api/bci-state`, while `ml_service/api/main.py` only has `/ws/brain-state` and never starts inference | `CourseChat.tsx:359` fetches `/api/bci-state`; `ml_service/api/main.py:64,128-143` only defines `/ws/brain-state` and `start_session()` only calls `reader.connect()` | **Verified** | None; matches code |
| `docs/architecture/current-state-audit.md` | `process_pipeline.py` normalizes before artifact rejection; `train.py` leaks overlapping windows | `process_pipeline.py:82-125` calls `normalize_windows` before `reject_artifacts`; `train.py:108` uses `random_split` on 75%-overlapping windows | **Verified** | None; matches code |
| `docs/architecture/target-architecture.md` | Target architecture uses `ModelRegistry`, `rag/`, `prompts/`, `workflows/`, `multimodal/`, `voice/`, and Node proxy `:5000 -> :8000` | None of these directories or proxy routes exist yet in `ml_service/` or `frontend/Backend/server.js` | **Planned (Not Implemented)** | Must be read strictly as Day 2–6 target design, not current state |
| `docs/api/api-contracts.md` | Defines `/api/ai/tutor`, `/api/ai/quiz/*`, `/api/voice/ask`, `/rag/ingest`, `/eeg/analyze` | None of these routes exist in `frontend/Backend/server.js` or `ml_service/api/main.py` | **Planned (Not Implemented)** | Contract specification for Days 2–6 |
| `docs/architecture/database-design.md` | Defines 6 MongoDB collections (`users`, `courses`, `contentitems`, `studysessions`, `quizattempts`, `topicmasteries`) + local vector index | Only `frontend/Backend/models/User.js` exists (with embedded `studySessions[]`) | **Planned (Not Implemented)** | `User.js` still holds embedded `studySessions` |
| `docs/architecture/repository-structure.md` | Lists `frontend/src/features/{ai-tutor,multimodal,voice,...}` and `services/` as planned sprint additions | Only `course-chat/`, `roadmap/`, `webxr/`, `youtube-search/` exist under `frontend/src/features/`; no `src/services/` exists | **Verified (Marked Planned)** | None |
| `docs/ml/ai-model-benchmark-plan.md` | Selects `Qwen3-4B-Instruct-2507`, `multilingual-e5-small`, `SmolVLM2-500M`, `whisper-small`, `Kokoro-82M`, `IndicF5` for benchmarking | None of these libraries/models are in `ml_service/requirements.txt` or `ml_service/` code yet | **Planned (Not Implemented)** | Requires Day 1/2 package & model benchmarking |
| `ml_service/README.md` | Distinguishes existing `pipeline/` + `api/` from planned Day 2–5 modules | Matches `ml_service/` directory contents | **Verified** | Note `ml_service/venv` is broken/incomplete (`pyyaml` missing) |
| `docs/development/local-setup.md` | States `neurobright_env` (Python `3.11.9`), Node `v24.14.1`, RTX 4050 (`6141 MiB`), Docker not installed | Verified via `scripts/check-env.ps1` and `scripts/validate-env.py` | **Verified** | `braindecode` DLL blocked in restricted sandbox (`WinError 4551`) |

---

## 3. Repository & Entry-Point Inventory

### Entry Points
- **ML Service CLI:** [ml_service/app.py](file:///d:/Professional%20Projects/NeuroBright_FInal_One_Channel/ml_service/app.py) (`--mode test|collect|process|train|tune|evaluate|infer|server`)
- **ML Service HTTP/WS:** [ml_service/api/main.py](file:///d:/Professional%20Projects/NeuroBright_FInal_One_Channel/ml_service/api/main.py) (`FastAPI` app, Uvicorn on `0.0.0.0:8000`)
- **Legacy Root ML CLI (3-channel, unused by web):** [app.py](file:///d:/Professional%20Projects/NeuroBright_FInal_One_Channel/app.py) + `src/`
- **Node.js Backend:** [frontend/Backend/server.js](file:///d:/Professional%20Projects/NeuroBright_FInal_One_Channel/frontend/Backend/server.js) (Express on port `5000`)
- **Frontend:** [frontend/src/index.tsx](file:///d:/Professional%20Projects/NeuroBright_FInal_One_Channel/frontend/src/index.tsx) → [frontend/src/App.tsx](file:///d:/Professional%20Projects/NeuroBright_FInal_One_Channel/frontend/src/App.tsx) (Vite on port `3000`)

---

## 4. Reconstructed Component & Boundary Map

### A. Frontend (`frontend/src/`)
- **AI Components:**
  - [CourseChat.tsx](file:///d:/Professional%20Projects/NeuroBright_FInal_One_Channel/frontend/src/features/course-chat/CourseChat.tsx) (1,160 lines): Course outline/lesson/quiz generation, YouTube video fetch, simulated/polled BCI state, intervention modal, browser `SpeechSynthesis` TTS.
  - [GameifiedRoadmap.tsx](file:///d:/Professional%20Projects/NeuroBright_FInal_One_Channel/frontend/src/features/roadmap/GameifiedRoadmap.tsx): Boss quiz generation, WhatsApp reminder & certificate dispatch.
  - [RoadmapCreatorPage.tsx](file:///d:/Professional%20Projects/NeuroBright_FInal_One_Channel/frontend/src/pages/roadmap/RoadmapCreatorPage.tsx): 3D character selector + Gemini roadmap generation.
  - [CollaborationPage.tsx](file:///d:/Professional%20Projects/NeuroBright_FInal_One_Channel/frontend/src/pages/collaboration/CollaborationPage.tsx): Gemini quiz + hardcoded 4 fake participants + canned chat + `setInterval` study timer.
- **Direct Browser LLM Calls:** All 4 components instantiate `new GoogleGenerativeAI(import.meta.env.VITE_API_KEY)` directly in the browser. `CourseChat.tsx:222-274` wraps `generateContent` to fall back to `https://api.groq.com/openai/v1/chat/completions` (`llama-3.3-70b-versatile`) using `import.meta.env.VITE_GROQ_API_KEY`.
- **Hardcoded Endpoints:** `http://localhost:5000` (in `AuthContext.tsx`, `AuthModal.tsx`, `CourseChat.tsx:563`, `GameifiedRoadmap.tsx:36,299,358`) and `http://localhost:8000/api/bci-state` (`CourseChat.tsx:359`). No centralized API client exists.
- **Loading & Error States:** `CourseChat.tsx` has rotating loading quotes (`lines 315-321`), while `fetchRealBCIState()` (`lines 376-378`) only logs `console.error("BCI Connection Error:", error)` with no UI error banner.

### B. Node.js Backend (`frontend/Backend/`)
- **Existing Routes:**
  - `/api/auth/*` ([routes/auth.js](file:///d:/Professional%20Projects/NeuroBright_FInal_One_Channel/frontend/Backend/routes/auth.js)): `signup`, `login`, `logout`, `me`.
  - `/api/user/study-session` ([routes/userRoutes.js](file:///d:/Professional%20Projects/NeuroBright_FInal_One_Channel/frontend/Backend/routes/userRoutes.js)): Protected by `protect` ([middleware/authMiddleware.js](file:///d:/Professional%20Projects/NeuroBright_FInal_One_Channel/frontend/Backend/middleware/authMiddleware.js)).
  - `GET /api/videos` ([server.js:47-79](file:///d:/Professional%20Projects/NeuroBright_FInal_One_Channel/frontend/Backend/server.js#L47-L79)): YouTube Data API v3 proxy.
  - `POST /api/reminders/whatsapp` & `/certificate` ([server.js:83-211](file:///d:/Professional%20Projects/NeuroBright_FInal_One_Channel/frontend/Backend/server.js#L83-L211)): Unauthenticated Meta Graph API calls with hardcoded phone numbers.
- **AI / FastAPI Communication:** **None.** `server.js` has zero HTTP/WS calls to `ml_service` (`:8000`), no timeouts configured on `axios`, and does not proxy any LLM calls.

### C. FastAPI ML Service (`ml_service/`)
- **Endpoints ([ml_service/api/main.py](file:///d:/Professional%20Projects/NeuroBright_FInal_One_Channel/ml_service/api/main.py)):**
  - `WS /ws/brain-state` (async loop sleeping `0.5s`, reads `inference_engine.current_state`)
  - `GET /api/health`, `GET /api/status`, `GET /api/session/start`, `GET /api/session/stop`, `GET /api/history` (stub returning `[]`)
- **Instantiation:** `lifespan` instantiates `RealtimeEngine(config)` (which immediately loads `eegnet_best.pth` on CPU/CUDA) and `AdaptiveLearningEngine()`.
- **Critical Execution Gap:** `/api/session/start` calls `inference_engine.reader.connect()` (`line 137`) but **never** calls `inference_engine.start()`. Thus `current_state` remains `None` and predictions are never produced in server mode.
- **Error Representation:** `/api/session/start` and `/stop` catch exceptions and return HTTP `200` with `{'status': 'error', 'message': str(e)}` instead of proper `4xx/5xx` HTTP status codes.

### D. Data & Model Storage
- **EEG Recordings:** `ml_service/data/raw/` (`drowsy_20260422_014128.csv`, `focused_20260422_092755.csv`, `neutral_20260422_100220.csv`; ~13.1 MB each, `ch1_uv,label` columns) + `ml_service/data/processed/{X_windows.npy, y_labels.npy}`. Legacy 3-ch `.npy` files exist in root `data/processed/`.
- **Model Weights:** `ml_service/models/saved/{eegnet_best.pth, eegnet_tuned.pth}` (and legacy 3-ch weights in `models/saved/`).
- **Config & Reproducibility:** `ml_service/config/config.yaml` (and legacy `config/config.yaml`). No model version metadata (`.meta.json`), no dataset hash, and no artifact provenance are stored alongside `.pth` checkpoints.

---

## 5. Dependency Map & Structural Issues

- **ML Service Internal Dependencies:**
  - `api/main.py` → `pipeline.inference.realtime_engine.RealtimeEngine`, `pipeline.adaptive.learning_engine.AdaptiveLearningEngine`, `utils.config_loader`, `utils.logger`, `api.schemas`, `api.websocket_manager`.
  - `RealtimeEngine` → `ArduinoReader`, `filters.{notch_filter, bandpass_filter, normalize_window}`, `features.band_powers.compute_relative_band_powers`, `training.eegnet.EEGNet`.
  - `PreprocessingPipeline` → `filters.*`, `windowing.*`, `artifact_rejection.*`.
  - `train.py` / `tune.py` → `EEGNet`, `EEGDataset`.
- **Duplicated Implementations:** Root `src/` (`EEGNet` with `conv1/depthwise/separable1/fc`, `SignalPreprocessor`, `ModelTrainer`, `RealtimeEngine`, `AdaptiveLearningEngine`) duplicates `ml_service/pipeline/` with incompatible 3-channel shapes and layer names.
- **Unused AI Modules:** `ml_service/pipeline/features/hjorth_params.py`, `spectral_entropy.py`, and `feature_extractor.py` are never imported by training, inference, or API code.
- **Tight Coupling:** `CourseChat.tsx` (1,160 lines) couples UI rendering, Gemini/Groq SDK fallback, YouTube search, BCI polling/simulation, and browser TTS in one component.

---

## 6. Architecture Diagrams (Mermaid)

### 6.1 Existing Application Architecture
```mermaid
flowchart LR
    User[Browser User] --> FE["React + Vite (:3000)"]
    FE -->|"REST :5000 (Auth, Videos, WhatsApp)"| Node["Express Backend (:5000)"]
    Node --> Mongo[(MongoDB)]
    Node --> YT[YouTube Data API v3]
    Node --> Meta[Meta WhatsApp Cloud API]
    FE -->|"Direct Browser SDK (VITE_API_KEY)"| Gemini[Google Gemini API]
    FE -->|"Direct Browser Fallback (VITE_GROQ_API_KEY)"| Groq[Groq API]
    FE -. "GET /api/bci-state (404 / Mismatched)" .-> ML["FastAPI ml_service (:8000)"]
    Arduino["Arduino UNO R4 (COM5)"] -->|"Serial 230400 baud"| ML
```

### 6.2 Existing AI/ML Execution Architecture
```mermaid
flowchart TD
    CLI["ml_service/app.py CLI"] -->|"--mode collect/process/train/tune/infer"| Pipe["ml_service/pipeline/*"]
    API["ml_service/api/main.py (:8000)"] -->|lifespan| RE["RealtimeEngine (loads eegnet_best.pth)"]
    API -->|lifespan| ALE["AdaptiveLearningEngine (10s hysteresis)"]
    API -->|"/api/session/start"| Conn["reader.connect() ONLY (no loop started)"]
    API -->|"/ws/brain-state"| WS["Checks current_state != None (always None)"]
```

### 6.3 EEG Data-Flow Architecture
```mermaid
flowchart LR
    Raw["raw/*.csv (ch1_uv, label)"] --> Filt["notch_filter (50Hz) + bandpass_filter (1-45Hz)"]
    Filt --> Win["create_sliding_windows (1000 samples, step 250 = 75% overlap)"]
    Win --> Norm["normalize_windows (z-score) [BUG: before artifact check]"]
    Norm --> Art["reject_artifacts (500uV) [Ineffective on z-scored data]"]
    Art --> Split["random_split 80/20 [BUG: Temporal Leakage]"]
    Split --> Train["EEGNet (1-ch, 1000 samples) -> eegnet_best.pth"]
```

### 6.4 AI Tutor Request-Flow Architecture
```mermaid
sequenceDiagram
    participant U as Learner (CourseChat.tsx)
    participant G as Gemini API (Browser)
    participant Q as Groq API (Browser Fallback)
    participant N as Node Backend (:5000)

    U->>G: generateContent(prompt + VITE_API_KEY)
    alt Gemini succeeds
        G-->>U: Course/Lesson/Quiz JSON
    else Gemini fails
        U->>Q: POST /openai/v1/chat/completions (VITE_GROQ_API_KEY)
        Q-->>U: JSON text
    end
    U->>N: GET /api/videos?query=topic
    N-->>U: YouTube video list
```

### 6.5 Frontend-to-ML-Service Communication Flow
```mermaid
flowchart LR
    CC["CourseChat.tsx"] -->|"Default: isAutoCycling = true"| Sim["Local 15s Timer (FOCUSED->NEUTRAL->DROWSY)"]
    CC -->|"Toggle Off: poll every 5s"| Poll["GET http://localhost:8000/api/bci-state (expects data.emotion)"]
    Poll -. "404 Not Found" .-> FastAPI["ml_service/api/main.py"]
    FastAPI --- WS["Exposes WS /ws/brain-state (returns state, confidence, action, difficulty, band_powers)"]
```

---

## 7. Technical Risk Analysis

1. **Browser-Side API Key Exposure (Critical):** `VITE_API_KEY` and `VITE_GROQ_API_KEY` are bundled into client JS (`CourseChat.tsx`, `GameifiedRoadmap.tsx`, `RoadmapCreatorPage.tsx`, `CollaborationPage.tsx`).
2. **Inconsistent API Contracts (Critical):** Frontend polls `GET /api/bci-state` (`data.emotion`); FastAPI only exposes `WS /ws/brain-state` (`state`).
3. **Duplicated Model Implementations (Medium):** Root `src/` (3-ch) vs `ml_service/` (1-ch) have incompatible `EEGNet` checkpoints and configs.
4. **Uncontrolled Model Loading (High):** `RealtimeEngine` loads `eegnet_best.pth` unconditionally on startup; no `ModelRegistry` or 6 GB VRAM guard exists yet for upcoming LLM/VLM/ASR/TTS models.
5. **Missing Error Handling (High):** `ml_service/api/main.py` returns HTTP 200 on session errors; `CourseChat.tsx` swallows BCI fetch errors in `console.error`; `auth.js` leaks `error.stack` on 500.
6. **Weak Service Boundaries (High):** Node backend does not orchestrate or proxy ML/AI calls; Frontend talks directly to external LLMs and (brokenly) to port 8000.
7. **Missing Tests (High):** Zero automated `pytest`, Node API, or frontend unit/E2E tests exist; `frontend` `tsc --noEmit` currently fails with 13 TypeScript errors.
8. **Inconsistent Configuration (Medium):** `ml_service/config/config.yaml` lists `class_names: ["focused", "drowsy", "neutral"]`, while `recording.states` and `AdaptiveLearningEngine` reference `'stressed'`.
9. **Unused AI Modules (Low):** `hjorth_params.py`, `spectral_entropy.py`, `feature_extractor.py`, and `ml_service/venv` are unused/broken.
10. **Mocked Functionality Presented as Real (High):** `CourseChat.tsx` defaults to `isAutoCycling = true` (15s demo BCI cycle), `CollaborationPage.tsx` uses 4 fake users and canned replies, and `PersonalDashboardPage.tsx` has static `EmptyState` cards for Skills & Certifications.

---

## 8. File Inspection Handoff List for Specialized Agents

- **EEG Specialist Agent:**
  - `ml_service/config/config.yaml`
  - `ml_service/pipeline/preprocessing/{process_pipeline.py, filters.py, windowing.py, artifact_rejection.py}`
  - `ml_service/pipeline/training/{eegnet.py, dataset.py, train.py, tune.py}`
  - `ml_service/pipeline/inference/realtime_engine.py`
  - `ml_service/pipeline/adaptive/learning_engine.py`
  - `ml_service/api/main.py`
- **LLM / RAG / Prompt / Workflow Agent:**
  - `frontend/src/features/course-chat/CourseChat.tsx` (lines 222–275, 399–700)
  - `frontend/src/pages/roadmap/RoadmapCreatorPage.tsx`
  - `frontend/src/features/roadmap/GameifiedRoadmap.tsx`
  - `frontend/Backend/server.js`
  - `docs/ml/ai-model-benchmark-plan.md`, `docs/api/api-contracts.md`
- **Multimodal / Voice Agent:**
  - `CourseChat.tsx` (SpeechSynthesis TTS & YouTube integration)
  - `ml_service/requirements.txt` & `scripts/validate-env.py`
- **Model-Management / DevOps Agent:**
  - `frontend/Backend/{server.js, routes/auth.js, middleware/authMiddleware.js, models/User.js}`
  - `frontend/src/features/webxr/{EyeAnatomy.tsx, WaveSimulator.tsx}` (13 TS build errors)
  - `scripts/{check-env.ps1, validate-env.py}`

---

## 9. Unresolved Questions for Subsequent Agents

1. **EEG Label Alignment:** Were the three raw CSVs in `ml_service/data/raw/` (`focused`, `drowsy`, `neutral`) recorded with `neutral` as label `2` (matching `config.yaml` `class_names`) or `stressed`? (Verify `y_labels.npy` and CSV label distribution before retraining.)
2. **LLM Runtime Choice on Windows + RTX 4050:** Should `dragon` standardize on `llama-cpp-python` (CUDA wheel) or `Ollama` / `transformers` + `bitsandbytes` for `Qwen3-4B-Instruct-2507` GGUF? (Requires live benchmark outside restricted sandbox.)
3. **Vector Store Selection:** Between `faiss-cpu` and `chromadb`, which installs and persists cleanly in `neurobright_env` on Python 3.11.9 Windows?
4. **WhatsApp Integration Scope:** Should `/api/reminders/whatsapp*` be disabled/removed for the local-first sprint, or kept behind `protect` middleware with user-supplied phone numbers?
5. **Windows Application Control (`WinError 4551`):** Confirm in an unrestricted user PowerShell session whether `braindecode` and `torch` CUDA load cleanly without DLL blocking.
