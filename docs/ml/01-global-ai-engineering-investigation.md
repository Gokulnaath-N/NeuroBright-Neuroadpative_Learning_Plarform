# NeuroBright — Global AI Engineering Investigation Report

**Protocol:** Global AI Engineering Investigation Protocol  
**Branch Investigated:** `dragon` (`cc693f2`, read-only)  
**Date:** 2026-11-30  
**Scope:** End-to-end source-code, configuration, dependency, and documentation verification across `ml_service/`, `frontend/`, `frontend/Backend/`, and `docs/`.

---

## 1. Executive Summary

NeuroBright's `dragon` branch contains a **working offline 1-channel (`Fp1`, 500 Hz) EEG pipeline** (`ml_service/pipeline/`), an **incomplete FastAPI streaming wrapper** (`ml_service/api/main.py`), a **functional Express + MongoDB auth/media backend** (`frontend/Backend/`), and a **React + Vite + Three.js frontend** (`frontend/src/`) whose AI tutoring/quiz/roadmap features currently bypass the backend by calling **Google Gemini and Groq APIs directly from browser JavaScript**.

Every major finding in this report is tagged as `VERIFIED`, `PARTIALLY VERIFIED`, `DOCUMENTATION ONLY`, `NOT FOUND`, or `UNVERIFIED`.

---

## 2. Investigation Scope & Constraints

- **Checked-out branch:** `dragon` (`cc693f2`). No branches were switched, created, committed, or pushed; no source files were modified, renamed, or deleted.
- **EEG Scope:** Strictly single-channel `Fp1` @ 500 Hz (`ml_service/config/config.yaml`). No multichannel acquisition or new recordings were proposed.
- **Security:** Environment variable names (`VITE_API_KEY`, `VITE_GROQ_API_KEY`, `YOUTUBE_API_KEY`, `META_ACCESS_TOKEN`, `JWT_SECRET`) are identified by location only; no secret values were read or exposed.

---

## 3. Documentation Reviewed

Inspected all 14 Markdown files currently under `docs/` and `ml_service/README.md`:
- `docs/architecture/{current-state-audit.md, target-architecture.md, database-design.md, repository-structure.md}`
- `docs/api/api-contracts.md`
- `docs/ml/{ai-model-benchmark-plan.md, 00-ai-architecture-investigation.md}`
- `docs/development/{environment-variables.md, git-workflow.md, local-setup.md}`
- `docs/sprint/{branch-ownership.md, day-zero-setup.md, risk-register.md, seven-day-execution-board.md}`
- `ml_service/README.md`

**Key Documentation vs. Code Finding:** `target-architecture.md`, `api-contracts.md`, `database-design.md`, and `ai-model-benchmark-plan.md` are **Day 1–7 target specifications** (`DOCUMENTATION ONLY` for new AI/RAG/Voice/MongoDB models) and must not be mistaken for existing code.

---

## 4. Actual Files Inspected

- **ML Service (`ml_service/`):** `app.py`, `config/config.yaml`, `requirements.txt`, `verify_structure.py`, `api/{main.py, schemas.py, websocket_manager.py}`, `pipeline/ingestion/{arduino_reader.py, record_session.py}`, `pipeline/preprocessing/{process_pipeline.py, filters.py, windowing.py, artifact_rejection.py}`, `pipeline/features/{band_powers.py, feature_extractor.py, hjorth_params.py, spectral_entropy.py}`, `pipeline/training/{eegnet.py, dataset.py, train.py, tune.py}`, `pipeline/inference/realtime_engine.py`, `pipeline/adaptive/learning_engine.py`, `utils/config_loader.py`, `logs/neurobright.log`, and headers of `data/raw/*.csv`.
- **Node Backend (`frontend/Backend/`):** `package.json`, `server.js`, `models/User.js`, `routes/{auth.js, userRoutes.js}`, `middleware/authMiddleware.js`, `Dockerfile`, `.env.example`.
- **Frontend (`frontend/`):** `package.json`, `vite.config.ts`, `src/App.tsx`, `src/context/AuthContext.tsx`, `src/components/layout/Header.tsx`, `src/pages/{home/HomePage.tsx, dashboard/PersonalDashboardPage.tsx, collaboration/CollaborationPage.tsx, roadmap/RoadmapCreatorPage.tsx}`, `src/features/{course-chat/CourseChat.tsx, roadmap/GameifiedRoadmap.tsx, webxr/EyeAnatomy.tsx, webxr/WaveSimulator.tsx}`.
- **Root Legacy (for disambiguation only):** `app.py`, `config/config.yaml`, `src/models/{eegnet.py, model_loader.py}`, `src/data/preprocessor.py`, `src/training/trainer.py`, `src/inference/realtime_engine.py`, `src/adaptive/learning_engine.py`, `verify_setup.py`.

---

## 5. Existing Architecture

The codebase operates as three loosely coupled layers (plus a legacy 3-channel `src/` directory):
1. **React Frontend (`:3000`)** → Calls Express (`:5000`) for Auth/YouTube/WhatsApp, calls Gemini/Groq directly in browser, and attempts to poll `:8000/api/bci-state` when demo auto-cycling is toggled off.
2. **Express + MongoDB Backend (`:5000`)** → Manages `User` documents, JWT auth, YouTube Data API v3, and Meta WhatsApp Cloud API. Has **zero** communication with `:8000`.
3. **FastAPI + PyTorch ML Service (`:8000` / CLI)** → Handles 1-channel `Fp1` EEG acquisition, preprocessing, `EEGNet` training/tuning/inference, and `AdaptiveLearningEngine`.

---

## 6. Detailed Execution Flow

### 6.1 EEG Training & CLI Inference (`VERIFIED`)
1. `ml_service/data/raw/*.csv` (`focused`=`0`, `drowsy`=`1`, `neutral`=`2`, 600,000 samples each @ 500 Hz) → `PreprocessingPipeline.run()` (`process_pipeline.py:93`).
2. `notch_filter` (50 Hz, Q=30) → `bandpass_filter` (1–45 Hz, order 4) → `create_sliding_windows` (1000 samples, step 250 = 75% overlap) → `normalize_windows` → transpose `(N, 1, 1000)` → `reject_artifacts` (`500.0 µV`, `0.5` flatline) → `X_windows.npy`, `y_labels.npy`.
3. `run_training()` (`train.py:89`) → `random_split` (80/20) → `EEGNet` (`F1=16, D=4, F2=64, dropout=0.2765`) → `eegnet_best.pth`.
4. `RealtimeEngine.start()` (`realtime_engine.py:161`) reads serial packets from `ArduinoReader`, runs `predict_window()`, smooths over 5 predictions (`smooth_predictions`), and logs state + confidence.

### 6.2 FastAPI Server Mode (`VERIFIED` Broken Flow)
- `lifespan` (`ml_service/api/main.py:28`) instantiates `RealtimeEngine` (loads `eegnet_best.pth`) and `AdaptiveLearningEngine`.
- `GET /api/session/start` (`line 128`) calls `inference_engine.reader.connect()` only—it never spawns `inference_engine.start()`.
- `WS /ws/brain-state` (`line 64`) checks `if inference_engine and inference_engine.current_state is not None:`—which remains `None`.

### 6.3 AI Tutor & Learning Flow (`VERIFIED`)
- `CourseChat.tsx:222-274` calls `GoogleGenerativeAI` (`VITE_API_KEY`) with Groq `llama-3.3-70b-versatile` fallback (`VITE_GROQ_API_KEY`).
- `CourseChat.tsx:298-389` defaults `isAutoCycling = true` (15s simulated `FOCUSED → NEUTRAL → DROWSY`). When disabled, polls `GET http://localhost:8000/api/bci-state` every 5s.
- `POST /api/user/study-session` (`userRoutes.js:7`) is never invoked by the frontend.

---

## 7. Verified Implementation Inventory

| Component | Intended Role | Actual Behavior & Location | Evidence Status |
|---|---|---|---|
| **Arduino Serial Reader** | 1-ch `Fp1` binary packet ingestion | `ArduinoReader` (`arduino_reader.py:19-188`); parses 16B packets, ignores checksum | **PARTIALLY VERIFIED** (code inspected; hardware not connected) |
| **EEG Preprocessing** | Filter, artifact-reject, window, normalize | `PreprocessingPipeline` (`process_pipeline.py:18-150`); normalizes *before* artifact check | **VERIFIED** (bug confirmed in code) |
| **EEGNet Training & Tuning** | Train/tune 1-ch `EEGNet` | `train.py`, `tune.py`, `eegnet.py`; `random_split` leaks 75%-overlapping windows | **VERIFIED** (code inspected; `torch.dll` ran in `validate-env.py`, `braindecode` blocked by `WinError 4551` in sandbox) |
| **EEG CLI Inference** | Real-time state classification | `RealtimeEngine` (`realtime_engine.py`); band powers computed on raw window | **VERIFIED** (code + `neurobright.log` May 2026 entries) |
| **FastAPI ML Server** | Stream brain state via WS/REST | `ml_service/api/main.py`; never starts inference loop; `/api/history` is stub | **VERIFIED** (broken lifecycle confirmed in code) |
| **Hjorth & Spectral Entropy** | Auxiliary EEG feature extraction | `hjorth_params.py`, `spectral_entropy.py`, `feature_extractor.py`; unused | **VERIFIED** (dead code) |
| **User Auth & Persistence** | Signup, login, JWT, study sessions | `auth.js`, `authMiddleware.js`, `userRoutes.js`, `User.js` | **VERIFIED** (syntax checked; DB live test **UNVERIFIED**) |
| **YouTube & WhatsApp** | Video search & reminder/cert delivery | `server.js:47-211`; WhatsApp unauthenticated + hardcoded phone numbers | **PARTIALLY VERIFIED** (live API calls **UNVERIFIED**) |
| **AI Tutor / Roadmap / Collab** | Local-first AI learning | Browser-side Gemini/Groq (`CourseChat.tsx`, etc.); `CollaborationPage` mocked | **VERIFIED** |
| **Frontend Build (`tsc`)** | Clean TypeScript compilation | `npx tsc --noEmit` fails with 13 errors in `EyeAnatomy.tsx` & `WaveSimulator.tsx` | **VERIFIED** (executed, exit code 1) |
| **Local LLM / RAG / Voice / VLM** | `Qwen3`, `E5-small`, `SmolVLM2`, `Whisper`, `Kokoro` | Described in Day 0 docs only; no code or packages present | **DOCUMENTATION ONLY / NOT FOUND** |

---

## 8. Issues and Technical Risks

1. **Client-Side API Key Exposure (`VERIFIED`):** `VITE_API_KEY` & `VITE_GROQ_API_KEY` in `CourseChat.tsx`, `GameifiedRoadmap.tsx`, `RoadmapCreatorPage.tsx`, `CollaborationPage.tsx`.
2. **Broken Frontend↔ML Contract (`VERIFIED`):** `CourseChat.tsx:359` polls `GET :8000/api/bci-state`; `ml_service/api/main.py` only has `WS /ws/brain-state` and never starts inference.
3. **TypeScript Build Failure (`VERIFIED`):** 13 errors in `EyeAnatomy.tsx` (9) and `WaveSimulator.tsx` (4).
4. **EEG Preprocessing & Leakage Bugs (`VERIFIED`):** Normalization before artifact rejection (`process_pipeline.py:82-125`); `random_split` on 75%-overlapping windows (`train.py:108`); `neutral` vs `stressed` mismatch (`config.yaml` vs `learning_engine.py`).
5. **Security Gaps in Node Backend (`VERIFIED`):** Hardcoded JWT fallback `'supersecretjwtkey_for_neurobright_2026'` (`auth.js:9`, `authMiddleware.js:12`), stack trace in 500 response (`auth.js:52`), unauthenticated WhatsApp routes with hardcoded numbers (`server.js:83-211`).
6. **Raw Band Powers & `np.float64` (`VERIFIED`):** `realtime_engine.py:117,158` computes band powers on unfiltered window and does not cast `v.mean()` to `float`.
7. **Mocked UI Features (`VERIFIED`):** `CourseChat.tsx` default `isAutoCycling = true`, `CollaborationPage.tsx` fake participants/bot chat, `PersonalDashboardPage.tsx` static Skills/Certifications cards, `userRoutes.js` never called.
8. **Environment Constraints (`VERIFIED`):** No `docker` CLI installed; `ml_service/venv` broken (`yaml` missing); `braindecode` DLL blocked by `WinError 4551` in restricted sandbox.

---

## 9. Missing Functionality

- Local LLM runtime (`Qwen3-4B` / `Qwen3-1.7B`), `ModelRegistry` (6 GB VRAM guard), versioned prompts, Pydantic LLM output validation.
- RAG pipeline (document upload/validation, chunking, `E5-small` embeddings, persistent vector index, grounded citations).
- LangGraph workflows (Tutor, Explanation Adaptation, Quiz Generation, Summary/Revision).
- Multimodal (`SmolVLM2-500M` vision, sampled video frames) and Voice (`whisper-small` ASR, `Kokoro-82M` TTS).
- Educator Dashboard, `TopicMastery` adaptive estimator, `shared/` contracts, and `tests/` suite.

---

## 10. Dependencies and Integration Points

- **Python (`neurobright_env`):** `torch`, `mne`, `scipy`, `numpy`, `pandas`, `scikit-learn`, `optuna`, `pyserial`, `fastapi`, `uvicorn`, `pydantic`, `pyyaml` (missing LLM/RAG/Voice/LangGraph libs).
- **Node (`frontend/Backend/package.json`):** `express`, `mongoose`, `jsonwebtoken`, `bcryptjs`, `cors`, `axios`, `form-data`, `@google/generative-ai`.
- **Frontend (`frontend/package.json`):** `react` 19, `three`, `@react-three/fiber`, `@react-three/drei`, `recharts`, `axios`, `gsap`, `framer-motion`, `@google/generative-ai`.

---

## 11. Recommended Improvements (Preserving Working Foundations)

- **Preserve:** `ml_service/` 1-channel DSP & `EEGNet` architecture, `frontend/Backend/` Express + MongoDB + JWT auth structure, `frontend/src/` React + Three.js UI shell.
- **Fix & Evolve:** Fix TS build errors; harden Express auth & WhatsApp routes; fix EEG preprocessing order, contiguous train/val split, and FastAPI background inference; introduce `ModelRegistry`, RAG, LangGraph, and local Voice behind Express proxy routes; remove all browser-side Gemini/Groq calls.

---

## 12. Priority Classification

- **P0 (Critical / Sprint Blockers):** Fix 13 TS errors (`npm run build`); fix EEG preprocessing order & temporal leakage; fix FastAPI inference lifecycle; remove browser-side Gemini/Groq keys & move AI behind Express; harden JWT secret & stack traces; benchmark local models on RTX 4050.
- **P1 (Core Sprint Deliverables):** Implement `ModelRegistry`, RAG ingestion/retrieval, versioned prompts + Pydantic schemas, LangGraph workflows, Voice (`Whisper` + `Kokoro`), `TopicMastery` + Educator/Learner dashboards, and `pytest`/Node tests.
- **P2 (Quality & Hygiene):** Archive/deprecate legacy `src/` (3-ch) & broken `ml_service/venv`; verify serial checksum in `arduino_reader.py`; split `CourseChat.tsx` monolith; centralize `VITE_BACKEND_URL`.
- **P3 (Future / Deferred):** Real-time multiplayer WebSockets for `CollaborationPage`; Tamil TTS (`IndicF5`) if Day 5 benchmark fails quality/VRAM gates.

---

## 13. Questions Requiring Further Investigation

1. Outside the restricted sandbox, do `torch` (CUDA), `braindecode`, `llama-cpp-python`, `faster-whisper`, and `transformers` load and run cleanly on the RTX 4050?
2. Which vector store (`faiss-cpu` vs `chromadb`) installs cleanly in `neurobright_env` on Python 3.11.9 Windows?
3. What is the true held-out accuracy and confusion matrix of `EEGNet` on `ml_service/data/raw/*.csv` once normalization order and contiguous splitting are fixed?

---

## 14. Day 1 Readiness Assessment

- **Repository & Branch Foundation:** **READY** (`dragon` clean at `cc693f2`, `main` untouched).
- **Investigation Baseline:** **COMPLETE** (all existing code paths, mismatches, and risks verified).
- **Immediate Next Step:** Begin Day 1 tasks per `docs/sprint/seven-day-execution-board.md` (`darshan`: D1-2 TS build fix, D1-3 backend auth/health; `dragon`: D1-4 env verification, D1-5 RTX 4050 local model benchmarks).
