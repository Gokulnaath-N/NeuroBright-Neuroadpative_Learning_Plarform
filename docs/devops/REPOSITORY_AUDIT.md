# NeuroBright Repository Audit

## 1. Repository Structure Overview

The repository contains three primary application components plus root-level legacy/standalone ML scripts:

- **Frontend**: `frontend/` — React + TypeScript + Vite SPA
- **Backend**: `frontend/Backend/` — Node.js + Express REST API (note: located inside `frontend/Backend/`, not at root `backend/`)
- **ML Service**: `ml_service/` — Python + FastAPI + PyTorch EEG inference and WebSocket service
- **Root Legacy / CLI Scripts**: `app.py`, `src/`, `config/config.yaml`, `requirements.txt` — standalone EEG pipeline scripts

---

## 2. Frontend (`frontend/`)

- **Framework**: React `19.2.0`, TypeScript `~5.8.2`, Vite `^6.2.0` (`@vitejs/plugin-react`), Tailwind CSS `^4.1.17`
- **Key Dependencies** (`frontend/package.json`):
  - UI & Routing: `react-router-dom`, `lucide-react`, `framer-motion`, `gsap`, `recharts`, `html2canvas`
  - 3D / WebXR: `three`, `@react-three/fiber`, `@react-three/drei`
  - API & AI: `axios`, `@google/generative-ai`
- **Dev & Build Commands**:
  - Dev server: `npm run dev` (`vite` on `0.0.0.0:3000` per `frontend/vite.config.ts`)
  - Production build: `npm run build` (`tsc && vite build`)
  - Preview: `npm run preview` (`vite preview`)
- **Integration Notes**:
  - `frontend/src/` currently references `http://localhost:5000` for the Express backend and `http://localhost:8000` for the ML service (`/api/bci-state`).
  - `frontend/Dockerfile` already exists (Node 22 Alpine, exposes `3000`, runs `npm run dev`).

---

## 3. Backend (`frontend/Backend/`)

- **Framework**: Node.js (ESM `"type": "module"`) + Express `^4.18.2`
- **Entry Point**: `frontend/Backend/server.js` (`npm start` → `node server.js`)
- **Key Dependencies** (`frontend/Backend/package.json`):
  - `express`, `mongoose` (`^9.2.4`), `bcryptjs`, `jsonwebtoken`, `cookie-parser`, `cors`, `dotenv`, `axios`, `form-data`, `@google/generative-ai`
- **API Routes**:
  - `/api/auth` (`routes/auth.js`): `POST /signup`, `POST /login`, `POST /logout`, `GET /me`
  - `/api/user` (`routes/userRoutes.js`): `POST /study-session` (protected via `middleware/authMiddleware.js`)
  - `/api/videos`: YouTube Data API v3 proxy
  - `/api/reminders/whatsapp` & `/api/reminders/whatsapp/certificate`: Meta WhatsApp Cloud API integration
- **Containerization**:
  - `frontend/Backend/Dockerfile` already exists (Node 22 Alpine, exposes `5000`, runs `npm start`).

---

## 4. Database

- **Engine**: **MongoDB** (accessed via Mongoose `^9.2.4` in `frontend/Backend/`), not PostgreSQL.
- **Schema** (`frontend/Backend/models/User.js`):
  - `User` collection: `name` (String, required), `email` (String, required, unique), `password` (String, required, bcrypt-hashed via `pre('save')` hook), `studySessions` (array of `{ topic, attentionScore, durationMinutes, date }`), `coursesCompleted` (Number), `skillsMastered` (Number), `timestamps: true`.
- **Migrations**:
  - No formal migration tool is used; Mongoose manages schema/indexes dynamically at runtime. `frontend/Backend/reset-db.js` exists for manual development resets.

---

## 5. ML Service (`ml_service/`)

- **Framework**: FastAPI `0.109.0` + Uvicorn `0.27.0` + WebSockets `12.0`
- **Entry Point**: `ml_service/api/main.py` (also invocable via `python ml_service/app.py --mode server`)
- **Key Dependencies** (`ml_service/requirements.txt`):
  - `torch>=2.0.0`, `torchvision>=0.15.0`, `torchaudio>=2.0.0`, `braindecode==0.8.1`, `mne>=1.6.0`, `scipy==1.12.0`, `numpy==1.26.4`, `pandas==2.2.0`, `scikit-learn==1.4.0`, `optuna==3.5.0`, `pyserial==3.5`, `fastapi`, `uvicorn[standard]`, `pydantic==2.5.0`, `pyyaml`, `python-dotenv`
- **Endpoints**:
  - `GET /api/health`, `GET /api/status`, `GET /api/session/start`, `GET /api/session/stop`, `GET /api/history`, `WS /ws/brain-state`
- **Runtime Notes**:
  - Configured via `ml_service/config/config.yaml` (`api.host: 0.0.0.0`, `api.port: 8000`, `api.frontend_url: http://localhost:3000`).
  - `lifespan` in `ml_service/api/main.py` catches exceptions if `models/saved/eegnet_best.pth` is absent, allowing `/api/health` to respond without crashing the container.

---

## 6. Environment Variables & Secrets

| Variable | Service | Purpose | Default / Notes |
| --- | --- | --- | --- |
| `APP_ENV`, `NODE_ENV` | All / Backend | Runtime environment | `development` |
| `FRONTEND_PORT` | Compose / Frontend | Host port for Vite UI | `5173` (maps to container `3000`) |
| `BACKEND_PORT`, `PORT` | Compose / Backend | Express API port | `5000` |
| `ML_SERVICE_PORT`, `API_PORT` | Compose / ML Service | FastAPI port | `8000` |
| `MONGO_PORT` | Compose / MongoDB | MongoDB host port | `27017` |
| `FRONTEND_URL` | Backend | CORS allowed origin | `http://localhost:5173` |
| `VITE_API_KEY` | Frontend | Google Gemini API key | Required for AI chat/roadmap features |
| `VITE_GROQ_API_KEY` | Frontend | Groq API key | Optional |
| `GEMINI_API_KEY` | Frontend / Backend | Gemini API key (`vite.config.ts`) | Optional |
| `MONGODB_URI` | Backend | MongoDB connection string | `mongodb://mongodb:27017/neurobright` |
| `MONGO_DB` | MongoDB | Initial database name | `neurobright` |
| `JWT_SECRET` | Backend | JWT signing secret | Must be changed in production |
| `YOUTUBE_API_KEY` | Backend | YouTube Data API v3 key | Required for `/api/videos` |
| `META_ACCESS_TOKEN`, `META_PHONE_NUMBER_ID` | Backend | Meta WhatsApp Cloud API | Optional |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_NUMBER` | Backend | Twilio WhatsApp | Optional |
| `API_HOST`, `MODEL_PATH`, `LOG_LEVEL`, `ARDUINO_PORT`, `BAUD_RATE` | ML Service | FastAPI & EEG hardware config | `0.0.0.0`, `models/saved/eegnet_best.pth`, `INFO`, `COM5`, `230400` |

**Security**: `.gitignore` ignores `.env`, `.env.*`, and `*.local`, while whitelisting `.env.example`.

---

## 7. Build Verification

- **Frontend (`frontend/`)**:
  - `npm --prefix frontend ci`: **Passed** (263 packages installed).
  - `npm --prefix frontend run build` (`tsc && vite build`): **Failed at `tsc` type-checking** due to pre-existing TypeScript errors in:
    - `src/features/webxr/EyeAnatomy.tsx` (lines 225, 226, 230, 231, 240, 241: `Property 'material' does not exist on type 'Object3D'`)
    - `src/features/webxr/WaveSimulator.tsx` (lines 96, 109, 135: `emissive` on `MeshBasicMaterialProperties`; line 248: `void` not assignable to `number`)
  - `npx vite build` (inside `frontend/`): **Passed** (3,438 modules transformed and bundled into `frontend/dist/` in 54.02s).
- **Backend (`frontend/Backend/`)**:
  - `npm --prefix frontend/Backend ci`: **Passed** (116 packages installed).
  - `node --check frontend/Backend/server.js`: **Passed** (exit code 0).
  - `node -e "import('./frontend/Backend/models/User.js')..."`: **Passed** (`User model OK`).
- **ML Service (`ml_service/`)**:
  - `python -m py_compile ml_service/api/main.py ml_service/app.py`: **Passed** (exit code 0).
