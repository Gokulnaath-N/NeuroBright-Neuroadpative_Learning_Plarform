# NeuroBright — Local Setup Guide

Verified against the primary development workstation on **2026-11-29 / 2026-11-30**.

---

## 1. Verified Workstation Environment

- **OS:** Windows
- **GPU:** NVIDIA GeForce RTX 4050 Laptop GPU (`6141 MiB` total VRAM, `5920 MiB` free at idle)
- **Node.js:** `v24.14.1` (npm `11.11.0`)
- **Python:** `3.11.9` in `./neurobright_env`
- **Docker:** Not currently installed on this workstation (do not assume `docker` CLI is available locally)
- **Database:** MongoDB (`mongodb://localhost:27017/neurobright` or Atlas URI in `frontend/Backend/.env`)

---

## 2. Environment Validation

Run the Day 0 environment check before starting development:

```powershell
.\scripts\check-env.ps1
.\neurobright_env\Scripts\python.exe .\scripts\validate-env.py
```

---

## 3. Running Each Tier Locally

### A. Python AI & EEG Service (`ml_service/`)
Use the root `neurobright_env` virtual environment (note: `ml_service/venv` is incomplete and should not be used):

```powershell
cd ml_service
..\neurobright_env\Scripts\python.exe verify_structure.py
..\neurobright_env\Scripts\python.exe app.py --mode server
```

> **Windows Note:** In restricted/sandboxed shells, Windows Application Control (`WinError 4551`) may block `torch.dll`, `pandas`, or `scikit-learn` DLLs. Run ML commands from a standard user PowerShell terminal.

### B. Node.js App Backend (`frontend/Backend/`)
```powershell
cd frontend\Backend
npm install
npm start
```
Runs on `http://localhost:5000` (configured via `frontend/Backend/.env`).

### C. React Frontend (`frontend/`)
```powershell
cd frontend
npm install
npm run dev
```
Runs Vite dev server on `http://localhost:3000`.
