# CI/CD Pipeline Guide

NeuroBright uses **GitHub Actions** for automated Day-1 validation on every Pull Request and active development branch push.

## 1. Workflow Files

| Workflow | File | Purpose |
| --- | --- | --- |
| **Frontend CI** | [.github/workflows/frontend-ci.yml](file:///c:/c_backup/NeuroBright/NeuroBright-Neuroadpative_Learning_Plarform/.github/workflows/frontend-ci.yml) | Installs npm deps, runs `npm run lint`, and builds the Vite/TypeScript bundle |
| **Backend CI** | [.github/workflows/backend-ci.yml](file:///c:/c_backup/NeuroBright/NeuroBright-Neuroadpative_Learning_Plarform/.github/workflows/backend-ci.yml) | Validates Express backend (`frontend/Backend`) syntax & ESM modules, and checks `ml_service` Python syntax & FastAPI app load |
| **Docker Build CI** | [.github/workflows/docker-build.yml](file:///c:/c_backup/NeuroBright/NeuroBright-Neuroadpative_Learning_Plarform/.github/workflows/docker-build.yml) | Validates `docker-compose.yml` and builds `frontend`, `backend`, and `ml_service` images |

---

## 2. Branch Triggers

All three workflows run automatically on:
- **Pull requests** targeting `core`
- **Pushes** to `dragon`
- **Pushes** to `darshan`

---

## 3. Pipeline Stages

### Frontend CI (`frontend/`)
1. Checkout repository
2. Setup Node.js `22` with npm cache
3. `npm ci`
4. `npm run lint`
5. `npm run build` (`tsc && vite build`)

### Backend CI (`frontend/Backend/` + `ml_service/`)
- **Express Backend (`backend-ci`)**:
  1. Checkout repository
  2. Setup Node.js `22` with npm cache
  3. `npm ci`
  4. Syntax checks (`node --check` on `server.js`, models, routes, middleware)
  5. Module import validation (`User.js`, `auth.js`, `userRoutes.js`)
- **ML Service (`ml-service-ci`)**:
  1. Checkout repository
  2. Setup Python `3.11` with pip cache
  3. `pip install -r requirements.txt`
  4. Syntax compilation (`python -m py_compile`)
  5. FastAPI app import check (`from api.main import app`)

### Docker Build CI
1. Checkout repository
2. Copy `.env.example` to `.env` for Compose interpolation
3. Validate `docker compose config --quiet`
4. Build `frontend` image
5. Build `backend` image
6. Build `ml_service` image
