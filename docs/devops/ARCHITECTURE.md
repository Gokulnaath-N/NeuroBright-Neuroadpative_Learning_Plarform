# NeuroBright Container Architecture

## 1. System Topology

```mermaid
flowchart LR
    User["Developer Browser"] -->|"http://localhost:5173"| FE["frontend (Vite :3000)"]
    User -->|"http://localhost:5000"| BE["backend (Express :5000)"]
    User -->|"http://localhost:8000"| ML["ml_service (FastAPI :8000)"]

    subgraph neurobright-net ["Docker Bridge Network: neurobright-net"]
        FE
        BE -->|"mongodb://mongodb:27017/neurobright"| DB["mongodb (MongoDB 7 :27017)"]
        ML
    end

    DB --- Vol[("Persistent Volume: mongo_data")]
```

---

## 2. Services & Responsibilities

| Service | Directory | Base Image | Ports (Host → Container) | Health Check |
| --- | --- | --- | --- | --- |
| `frontend` | `frontend/` | `node:22-alpine` | `5173 → 3000` | `wget -q --spider http://localhost:3000` |
| `backend` | `frontend/Backend/` | `node:22-alpine` | `5000 → 5000` | `fetch('http://localhost:5000/api/auth/me')` |
| `ml_service` | `ml_service/` | `python:3.11-slim` | `8000 → 8000` | `curl -f http://localhost:8000/api/health` |
| `mongodb` | Official `mongo:7` | `mongo:7` | `27017 → 27017` | `mongosh --eval "db.adminCommand('ping')"` |

---

## 3. Networking, Dependencies & Persistence

- **Internal Network**: All services attach to the `neurobright-net` bridge network, allowing `backend` to reach `mongodb` via service DNS (`mongodb:27017`).
- **Startup Order**:
  - `backend` waits for `mongodb` (`condition: service_healthy`).
  - `frontend` waits for `backend` and `ml_service` (`condition: service_healthy`).
- **Persistence**:
  - `mongo_data` named volume persists MongoDB collections across container restarts (`docker compose down`).
  - Bind mounts (`./frontend:/app`, `./frontend/Backend:/app`, `./ml_service:/app`) enable live local development without rebuilding images on every code edit.
