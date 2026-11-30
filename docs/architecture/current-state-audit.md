# NeuroBright — Current State Audit

**Audit Date:** 2026-11-29  
**Baseline Branch:** `main` (commit `4587b4c`)  
**Scope:** Complete static & safe-execution audit of `NeuroBright_FInal_One_Channel` prior to Day 1 sprint execution.

---

## 1. Environment & Hardware Snapshot (Verified)

| Component | Observed Value / Status | Notes / Constraints |
|---|---|---|
| **GPU** | NVIDIA GeForce RTX 4050 Laptop GPU (`6141 MiB` total, `5920 MiB` free) | Strict 6 GB VRAM ceiling; requires quantized models & sequential/lazy loading |
| **Python (`neurobright_env`)** | Python `3.11.9` | `MNE 1.11.0`, `SciPy 1.12.0`, `NumPy 1.26.4`, `Optuna 3.5.0`, `PySerial 3.5`, `PyYAML`, `TQDM` verified; `torch.dll` / `pandas` / `sklearn` / `braindecode` hit Windows Application Control (`WinError 4551`) in sandboxed shell |
| **Python (`ml_service/venv`)** | Incomplete / Broken | `verify_structure.py` fails with `ModuleNotFoundError: No module named 'yaml'` |
| **Node.js / npm** | Node `v24.14.1`, npm `11.11.0` | `frontend/Backend/*.js` pass `node --check` |
| **Docker** | Not installed / not in PATH | Needs Docker Desktop installation or local process runner fallback |
| **Git Branches** | Only `main` exists (`* main`, `remotes/origin/main`) | `core`, `dragon`, `darshan` branches must be created from `main` |

---

## 2. Classification of Current Functionality

### A. Verified Working Functionality
1. **User Authentication (`frontend/Backend/routes/auth.js`, `models/User.js`, `middleware/authMiddleware.js`, `frontend/src/context/AuthContext.tsx`)**
   - `POST /api/auth/signup`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` with `bcryptjs` password hashing and `httpOnly` JWT cookies + Bearer token support.
2. **YouTube Educational Video Proxy (`frontend/Backend/server.js` `GET /api/videos`)**
   - Queries YouTube Data API v3 server-side using `YOUTUBE_API_KEY`.
3. **ML Service Structure & Config (`ml_service/verify_structure.py`)**
   - 32/32 file/module/config checks pass when executed with `neurobright_env`.
4. **Offline 1-Channel EEG CLI Inference History (`ml_service/logs/neurobright.log`)**
   - Logs from May 2026 confirm `pipeline.inference.realtime_engine` previously ran via CLI and produced `FOCUSED`/`DROWSY`/`NEUTRAL` predictions with confidence scores.

### B. Existing but Unverified Functionality
1. **Arduino 1-Channel Serial Acquisition (`ml_service/pipeline/ingestion/arduino_reader.py`)**
   - Implements 16-byte binary packet parsing (`SYNC1=0xC7`, `SYNC2=0x7C`, `END_BYTE=0x01`) for `COM5 @ 230400 baud` (`UNO-R4`), 14-bit ADC-to-µV conversion. Cannot be hardware-tested without physical Arduino connected.
2. **EEGNet Training & Optuna Tuning (`ml_service/pipeline/training/train.py`, `tune.py`)**
   - Checkpoints exist (`ml_service/models/saved/eegnet_best.pth`, `eegnet_tuned.pth`) and raw/processed data exist (`ml_service/data/raw/*.csv`, `data/processed/X_windows.npy`), but cannot be re-executed in sandbox due to `WinError 4551` on `torch.dll` and contain methodological bugs (see Broken).
3. **WhatsApp Reminders & Certificate Delivery (`frontend/Backend/server.js`)**
   - `POST /api/reminders/whatsapp` and `POST /api/reminders/whatsapp/certificate` call Meta Graph API v25.0/v17.0. Unverified live and currently insecure/hardcoded.
4. **Study Session Persistence (`frontend/Backend/routes/userRoutes.js` `POST /api/user/study-session`)**
   - Route exists and is JWT-protected, but is **never called** by any frontend component.

### C. Broken Functionality
1. **Frontend Production Build (`frontend/` — `npx tsc --noEmit`)**
   - **Fails with 13 TypeScript errors:**
     - `frontend/src/features/webxr/EyeAnatomy.tsx` (lines 225–241): 9 `TS2339` errors accessing `.material` on `THREE.Object3D`.
     - `frontend/src/features/webxr/WaveSimulator.tsx` (lines 96, 109, 135, 248): 3 `TS2353` errors passing `emissive` to `MeshBasicMaterial`, 1 `TS2322` error assigning `void` to `number`.
2. **ML Service FastAPI Server ↔ Frontend Live BCI Link (`ml_service/api/main.py` & `frontend/src/features/course-chat/CourseChat.tsx`)**
   - `CourseChat.tsx:359` polls `GET http://localhost:8000/api/bci-state` expecting `data.emotion`.
   - `ml_service/api/main.py` has **no `/api/bci-state` endpoint**; it only defines WebSocket `/ws/brain-state`.
   - `/api/session/start` only calls `inference_engine.reader.connect()` and **never starts an inference loop**, so `inference_engine.current_state` remains `None` forever.
   - `websocket_endpoint()` calls `adaptive_engine.update()` per client connection, causing state mutation bugs if multiple clients connect.
3. **EEG Preprocessing & Training Pipeline Bugs:**
   - **Order Inversion (`ml_service/pipeline/preprocessing/process_pipeline.py:82-125`):** Calls `normalize_windows()` (z-score) *before* `reject_artifacts(threshold_uv=500.0)`, neutralizing amplitude/flatline artifact rejection.
   - **Temporal Data Leakage (`ml_service/pipeline/training/train.py:108`, `tune.py:33`):** `random_split` is applied *after* creating 75%-overlapping sliding windows (`window=1000`, `step=250`), leaking adjacent time samples between train and validation sets.
   - **Class Name Mismatch:** `ml_service/config/config.yaml` uses `["focused", "drowsy", "neutral"]`, while `recording.states` and `AdaptiveLearningEngine.get_action()` use `'stressed'`.
   - **Raw Band Powers (`ml_service/pipeline/inference/realtime_engine.py:117`):** Computes `compute_relative_band_powers()` on unfiltered `window` and returns `np.float64` values.
4. **Non-Compliant / Insecure LLM Usage:**
   - `CourseChat.tsx`, `GameifiedRoadmap.tsx`, `CollaborationPage.tsx`, and `RoadmapCreatorPage.tsx` call **Google Gemini API** and **Groq API** directly from browser JS using `VITE_API_KEY` and `VITE_GROQ_API_KEY` (violates Local-First AI policy and leaks keys).

### D. Missing Functionality
1. **Local AI Engine:** Local LLM runtime (Qwen3-4B / Qwen3-1.7B), Embeddings (`multilingual-e5-small`), Vector Index, RAG pipeline, LangGraph workflows, Vision (`SmolVLM2-500M`), ASR (`whisper-small`), TTS (`Kokoro-82M` / `IndicF5`).
2. **Prompt Versioning & Structured Output Validation:** No versioned prompt registry, no Pydantic validation of LLM outputs, no AI evaluation dataset.
3. **Multimodal Ingestion:** No PDF/document/image/audio/video upload or indexing pipeline.
4. **Educator Dashboard & Real Learner Analytics:** No educator view; `PersonalDashboardPage.tsx` Skills Matrix and Certifications are static `EmptyState` cards with non-functional buttons.
5. **Automated Tests & CI/CD:** Zero `pytest`, `vitest`, or E2E tests; no GitHub Actions; no `docker-compose.yml`.

### E. Reusable Functionality
1. **`ml_service/pipeline/` core DSP & EEGNet:** `notch_filter`, `bandpass_filter`, `create_sliding_windows`, `EEGNet` (1-channel), `compute_relative_band_powers`, `AdaptiveLearningEngine` (10s hysteresis FSM).
2. **`frontend/Backend/` auth & MongoDB foundation:** `User.js`, `auth.js`, `authMiddleware.js`, `server.js` (to be hardened, not rewritten).
3. **`frontend/src/` UI components & pages:** `Header`, `Footer`, `AuthModal`, `HomePage`, `BrainScene`, `GameifiedRoadmap`, `Certificate`, `CourseChat` UI shell (after refactoring out direct Gemini/Groq calls and simulated BCI default).

---

## 3. Legacy / Duplicate Codebase Note
The repository contains an older 3-channel EEG codebase at the root (`app.py`, `src/`, `config/config.yaml`, `data/`, `models/saved/`, plus standalone root scripts `record.py`, `process_data.py`, `train_model.py`, etc.) alongside the newer 1-channel `ml_service/`. Their `EEGNet` layer names and channel counts (`3` vs `1`) are incompatible. All sprint work should standardize on **`ml_service/`** and clearly mark/archive `src/` as legacy without deleting existing recordings.
