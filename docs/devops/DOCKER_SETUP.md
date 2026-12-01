# Docker Setup & Operations Guide

## 1. Prerequisites

- **Docker Desktop** running (ensure the Docker daemon is active before running commands).
- Root `.env` file created from `.env.example` (see [ENVIRONMENT_SETUP.md](file:///c:/c_backup/NeuroBright/NeuroBright-Neuroadpative_Learning_Plarform/docs/devops/ENVIRONMENT_SETUP.md)).

---

## 2. Starting the Full Stack

Build images and start all services (`mongodb`, `backend`, `ml_service`, `frontend`) in detached mode:

```bash
docker compose up --build -d
```

> **Note (Windows / legacy CLI)**: If `docker compose` is unavailable, use `docker-compose up --build -d`.

### Service URLs

| Service | Container Name | Host URL | Internal Container Port |
| --- | --- | --- | --- |
| **Frontend (React + Vite)** | `neurobright-frontend` | `http://localhost:5173` | `3000` |
| **Backend (Express API)** | `neurobright-backend` | `http://localhost:5000` | `5000` |
| **ML Service (FastAPI)** | `neurobright-ml-service` | `http://localhost:8000` | `8000` |
| **MongoDB** | `neurobright-mongodb` | `mongodb://localhost:27017` | `27017` |

---

## 3. Health Check & Inspection Commands

Check running containers and health status:

```bash
docker compose ps
```

Inspect a specific container (e.g., `neurobright-backend`):

```bash
docker inspect neurobright-backend
```

View service logs:

```bash
docker compose logs backend
docker compose logs -f ml_service
```

Probe HTTP health endpoints directly:

```bash
# ML Service health
curl http://localhost:8000/api/health

# Backend auth check (401 without cookie confirms Express + route are live)
curl -i http://localhost:5000/api/auth/me
```

---

## 4. Stopping and Restarting Services

Stop containers while **preserving** the persistent MongoDB volume (`mongo_data`):

```bash
docker compose down
```

Restart a single service after configuration or dependency changes:

```bash
docker compose restart backend
```

Rebuild and restart a single service:

```bash
docker compose up --build -d backend
```

> [!CAUTION]
> **Do NOT run `docker compose down -v` during normal development.** The `-v` flag deletes named volumes (`mongo_data`) and wipes your local MongoDB database.

---

## 5. Troubleshooting

- **`open //./pipe/docker_engine: The system cannot find the file specified`** (Windows): Docker Desktop is not running. Launch Docker Desktop and wait until the engine status is green.
- **Port already in use (`5173`, `5000`, `8000`, `27017`)**: Stop conflicting local processes or adjust `FRONTEND_PORT`, `BACKEND_PORT`, `ML_SERVICE_PORT`, or `MONGO_PORT` in `.env`.
- **ML Service starts without model weights**: `ml_service/api/main.py` logs a warning if `models/saved/eegnet_best.pth` is missing, but `/api/health` remains healthy. Place trained weights in `ml_service/models/saved/eegnet_best.pth` when testing EEG inference.
- **Backend cannot connect to MongoDB**: Ensure `MONGODB_URI` in `.env` uses the Docker service hostname (`mongodb://mongodb:27017/neurobright`), not `localhost`, when running inside Compose.
