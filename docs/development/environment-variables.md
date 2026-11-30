# NeuroBright — Environment Variables

Never commit `.env` or `.env.local` files. Only `.env.example` templates are tracked in Git.

---

## 1. Root (`.env.example`)
Used by root/ML scripts and shared tooling:
- `ARDUINO_PORT` — Serial port for EEG hardware (default `COM5`)
- `BAUD_RATE` — Serial baud rate (default `230400`)
- `API_HOST` — FastAPI bind host (default `0.0.0.0`)
- `API_PORT` — FastAPI bind port (default `8000`)
- `MODEL_PATH` — Path to EEGNet checkpoint (default `models/saved/eegnet_best.pth`)
- `LOG_LEVEL` — Logging level (default `INFO`)

## 2. ML Service (`ml_service/.env.example`)
- `ARDUINO_PORT`, `BAUD_RATE`, `API_HOST`, `API_PORT`, `MODEL_PATH`, `LOG_LEVEL`
- `FRONTEND_URL` — Allowed CORS origin (default `http://localhost:3000`)

## 3. Node.js Backend (`frontend/Backend/.env.example`)
- `PORT` — Express server port (default `5000`)
- `MONGODB_URI` — MongoDB connection string (default `mongodb://localhost:27017/neurobright`)
- `JWT_SECRET` — Secret for signing JWTs (must be set; fallback secret will be removed in Day 1)
- `YOUTUBE_API_KEY` — Optional YouTube Data API v3 key for `/api/videos`
- `META_ACCESS_TOKEN`, `META_PHONE_NUMBER_ID` — Optional Meta WhatsApp Cloud API credentials

## 4. Frontend (`frontend/.env.example`)
- Currently defines `VITE_API_KEY` and `VITE_GROQ_API_KEY` (legacy browser-side LLM calls — **scheduled for removal in Day 6** when all AI calls move behind `frontend/Backend/`).
