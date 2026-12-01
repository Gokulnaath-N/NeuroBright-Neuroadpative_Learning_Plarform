# Environment Setup Guide

This guide covers everything needed to run **NeuroBright** consistently on a developer's machine.

## 1. Required Software & Versions

| Tool | Recommended Version | Notes |
| --- | --- | --- |
| **Git** | 2.40+ | Version control |
| **Docker Desktop** | 4.30+ (Docker Engine 26+, Compose v2) | Required for containerized development |
| **Node.js** | 22.x LTS (matches `node:22-alpine` in Dockerfiles) | Required only for local non-Docker frontend/backend runs |
| **Python** | 3.11.x (matches `python:3.11-slim` in `ml_service/Dockerfile`) | Required only for local non-Docker ML service runs |
| **MongoDB** | 7.x (provided automatically by Docker Compose `mongo:7`) | Required only if running backend outside Docker |

---

## 2. Repository Cloning

```bash
git clone https://github.com/darshanar190607/NeuroBright-Neuroadpative_Learning_Plarform.git
cd NeuroBright-Neuroadpative_Learning_Plarform
```

---

## 3. Environment Variable Configuration

1. Copy the root environment template to `.env`:
   ```bash
   # Linux / macOS
   cp .env.example .env

   # Windows PowerShell
   Copy-Item .env.example .env
   ```
2. Open `.env` and set your local secrets/API keys:
   - `JWT_SECRET`: Set a random local secret for Express JWT signing.
   - `VITE_API_KEY`: Google Gemini API key (used by frontend AI chat and roadmap generator).
   - `YOUTUBE_API_KEY`: YouTube Data API v3 key (used by backend `/api/videos`).
   - `VITE_GROQ_API_KEY`, `META_ACCESS_TOKEN`, `META_PHONE_NUMBER_ID`, `TWILIO_*`: Optional integration keys.
3. **Security rules**:
   - Never commit `.env` (it is ignored by `.gitignore`).
   - Only commit `.env.example` with placeholder values.

---

## 4. Dependency Installation (Optional: Local Non-Docker Mode)

If you are using Docker Compose, dependencies are installed inside containers automatically. For local host-only development:

```bash
# Frontend
cd frontend
npm ci

# Backend
cd Backend
npm ci

# ML Service
cd ../../ml_service
python -m venv .venv
# Activate venv, then:
pip install -r requirements.txt
```
