# NeuroBright — Repository Structure

This document maps the actual `NeuroBright_FInal_One_Channel` monorepo layout and explains how existing directories align with the 7-day sprint architecture.

---

## 1. Top-Level Layout

```text
NeuroBright_FInal_One_Channel/
├── .github/                  # PR templates and CI workflows (darshan)
├── docs/                     # Architecture, API, ML, development, and sprint docs (shared)
├── frontend/                 # React + TypeScript + Vite web app & Node/Express Backend
│   ├── src/                  # React application source
│   └── Backend/              # Express + MongoDB application backend
├── ml_service/               # Active 1-channel EEG + Local AI FastAPI service (dragon)
├── scripts/                  # Environment check & developer tooling scripts (darshan)
├── config/                   # Legacy 3-channel EEG YAML config (preserved, not active)
├── src/                      # Legacy 3-channel EEG Python package (preserved, not active)
├── notebooks/                # Jupyter exploration & analysis notebooks
├── neurobright_env/          # Local Python 3.11.9 virtual environment (gitignored)
├── .env.example              # Root environment variable template
├── .gitignore                # Git exclusions for venvs, weights, datasets, secrets
└── app.py                    # Legacy root CLI entry point (3-channel src/)
```

---

## 2. Frontend Organization (`frontend/src/`)

- `src/context/` — `AuthContext.tsx` (JWT auth state).
- `src/components/` — Shared UI (`Header`, `Footer`, `AuthModal`, `BrainScene`, `ui/`).
- `src/pages/` — Route pages (`HomePage`, `About`, `RoadmapCreatorPage`, `CollaborationPage`, `PersonalDashboardPage`).
- `src/features/` — Feature modules:
  - Existing: `course-chat/`, `roadmap/`, `webxr/`, `youtube-search/`.
  - Planned sprint additions (created only as implemented): `ai-tutor/`, `multimodal/`, `voice/`, `adaptive-learning/`, `eeg-insights/`.
- `src/services/` — Planned centralized HTTP/AI/Voice API clients (`api/`, `ai/`, `voice/`) targeting `frontend/Backend/` (`:5000`).

---

## 3. Application Backend (`frontend/Backend/`)

Preserved in-place at `frontend/Backend/`:
- `server.js` — Express app, MongoDB connection, `/api/videos`, `/api/reminders/whatsapp*`.
- `models/User.js` — Mongoose `User` model (and upcoming `Course`, `ContentItem`, `StudySession`, `QuizAttempt`, `TopicMastery`).
- `routes/auth.js`, `routes/userRoutes.js` — Auth and learner progress routes.
- `middleware/authMiddleware.js` — JWT `protect` middleware.

---

## 4. AI & EEG Service (`ml_service/`)

- `ml_service/app.py` — Unified CLI (`test`, `collect`, `process`, `train`, `tune`, `evaluate`, `infer`, `server`).
- `ml_service/api/` — FastAPI app (`main.py`), Pydantic schemas (`schemas.py`), WebSocket manager (`websocket_manager.py`).
- `ml_service/pipeline/` — Existing 1-channel (`Fp1`) EEG modules: `ingestion/`, `preprocessing/`, `features/`, `training/`, `inference/`, `adaptive/`.
- `ml_service/config/config.yaml` — Hardware, signal, windowing, model, training, and API config.
- `ml_service/data/` & `ml_service/models/saved/` — Local-only raw CSVs, `.npy` windows, and `.pth` checkpoints (gitignored).
- Planned Day 2–5 modules under `ml_service/`: `core/model_registry.py`, `rag/`, `prompts/`, `workflows/`, `multimodal/`, `voice/`, `evals/`, `tests/`.

---

## 5. Folder Ownership Summary

- **`dragon` (AI/ML Lead):** `ml_service/`, AI/Voice/EEG frontend features (`frontend/src/features/ai-tutor/`, `multimodal/`, `voice/`, `adaptive-learning/`, `eeg-insights/`, `services/ai/`, `services/voice/`).
- **`darshan` (Cloud/DevOps Lead):** `.github/`, `infra/` (when created), `scripts/`, Docker & CI/CD configs, operational hardening.
- **Shared:** `frontend/src/components/`, `pages/`, `context/`, `frontend/Backend/`, `docs/`, `tests/`.
