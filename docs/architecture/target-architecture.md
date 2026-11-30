# NeuroBright — Target Architecture

**Version:** 1.0 (7-Day Sprint Target)  
**Hardware Target:** Single Workstation / Laptop — NVIDIA RTX 4050 (6 GB VRAM), Intel i5, Local-First Execution.

---

## 1. Architectural Principles

1. **Local-First AI:** Zero runtime dependency on Gemini, Groq, or any paid external LLM API. All LLM, Embedding, Vision, ASR, and TTS inference runs locally via Python FastAPI.
2. **VRAM-Budgeted Model Lifecycle:** On a 6 GB VRAM GPU, **at most one heavy model** (LLM or VLM or TTS/ASR) resides in GPU memory at a time, managed by a central `ModelRegistry` with lazy loading, explicit unloading (`gc.collect()` + `torch.cuda.empty_cache()`), and CPU fallback for lightweight models (embeddings).
3. **Preserve Working Foundations:** Keep React + TypeScript + Vite (Frontend), Node.js/Express + MongoDB (App Backend), and `ml_service/` (Python FastAPI AI + EEG Service). Do **not** split into unnecessary microservices.
4. **Strict Separation of EEG:** EEG remains an **experimental, non-diagnostic** module. Historical EEG recordings are never presented as synchronized live learner measurements.

---

## 2. System Topology

```text
┌─────────────────────────────────────────────────────────────────────────┐
│                        FRONTEND (React + Vite :3000)                    │
│  Learner Dashboard │ Educator Dashboard │ Course & AI Tutor │ Voice UI  │
│  Multimodal Upload │ Quiz & Mastery     │ Experimental EEG Insights     │
└──────────────────────────────┬──────────────────────────────────────────┘
                               │ HTTP / REST (with JWT Cookie / Bearer)
                               ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                APP BACKEND (Node.js / Express :5000)                    │
│  • Auth & RBAC (learner / educator)     • Course & Content Metadata     │
│  • Quiz & Mastery Persistence           • Session & Activity Logging    │
│  • Orchestration Proxy ──► AI/ML Service (:8000)                        │
└──────────────────┬───────────────────────────────┬──────────────────────┘
                   │ Mongoose                      │ HTTP + Timeout + Pydantic
                   ▼                               ▼
┌───────────────────────────┐   ┌─────────────────────────────────────────┐
│   MongoDB (:27017)        │   │      AI & EEG SERVICE (FastAPI :8000)   │
│   Users, Courses,         │   │                                         │
│   ContentMeta, Quizzes,   │   │  1. ModelRegistry (VRAM Guard, Lazy)    │
│   StudySessions, Mastery  │   │  2. Local LLM Runtime (llama-cpp/GGUF)  │
└───────────────────────────┘   │  3. RAG Engine (Chroma/FAISS + E5-small)│
                                │  4. Prompt Registry (v1 YAML/JSON)      │
                                │  5. LangGraph Workflows (Bounded)       │
                                │  6. Multimodal (SmolVLM2, Whisper, PDF) │
                                │  7. Voice Engine (Whisper + Kokoro)     │
                                │  8. Experimental EEG Module (EEGNet)    │
                                └──────────────────┬──────────────────────┘
                                                   │ Local Disk Storage
                                                   ▼
                                ┌─────────────────────────────────────────┐
                                │  Persistent Local Storage               │
                                │  • ./ml_service/models/hf_cache/        │
                                │  • ./ml_service/data/vector_index/      │
                                │  • ./ml_service/data/uploads/           │
                                │  • ./ml_service/data/raw/ (EEG CSVs)    │
                                └─────────────────────────────────────────┘
```

---

## 3. Module Responsibilities

### 3.1 Frontend (`frontend/`)
- **Centralized API Client (`src/services/api.ts`):** Uses `import.meta.env.VITE_BACKEND_URL` (default `http://localhost:5000`); never calls port 8000 or external LLM APIs directly.
- **Learner Experience:** Course viewer, multimodal material upload (PDF, image, audio, short video), RAG-grounded AI Tutor chat (with source citations & "Simpler Explanation" trigger), Push-to-Talk Voice Tutor, Adaptive Quiz & Mastery tracker.
- **Educator Dashboard:** Aggregated persisted learner activity, quiz scores, topic mastery distribution, and experimental EEG offline analysis viewer.
- **Experimental EEG Panel:** Clearly labeled *"Experimental / Non-Diagnostic"*; allows running offline inference/evaluation on existing recorded EEG sessions (`ml_service/data/raw/*.csv`) and inspecting signal quality & band powers.

### 3.2 Application Backend (`frontend/Backend/`)
- **Owns Business State & Security:** All endpoints (except `/api/auth/login`, `/api/auth/signup`, `/api/health`) require JWT verification (`protect`) and role checks (`learner` / `educator`).
- **Orchestration Proxy:** Proxies `/api/ai/*`, `/api/rag/*`, `/api/voice/*`, `/api/eeg/*` to `ML_SERVICE_URL` (`http://localhost:8000`), injects authenticated `userId` / `courseId`, persists quiz results, mastery updates, and study sessions in MongoDB.
- **External APIs:** Retains optional YouTube search (`/api/videos`); disables or gates WhatsApp reminders behind explicit user configuration & auth.

### 3.3 AI & EEG Service (`ml_service/`)
Consolidated into a single FastAPI service with cleanly separated packages:
- `ml_service/core/model_registry.py`: Singleton managing GPU VRAM budget, lazy loading, unloading before switching heavy models, health/version reporting.
- `ml_service/rag/`: File validation, PDF/text/image/audio/video extraction, chunking, `intfloat/multilingual-e5-small` embeddings (CPU), persistent vector store (FAISS or Chroma), metadata-filtered retrieval, citation builder.
- `ml_service/prompts/`: Versioned prompt templates (`v1.0.0`) with strict system/context/output-constraint hierarchy.
- `ml_service/workflows/`: LangGraph state machines for (1) Learning Tutor, (2) Explanation Adaptation, (3) Quiz Generation, (4) Learning Summary & Revision Planner — with Pydantic output validation and bounded retries (max 2).
- `ml_service/multimodal/`: `SmolVLM2-500M` image/diagram VQA + sampled video frame captioning; `faster-whisper` (`whisper-small`) audio/video transcription.
- `ml_service/voice/`: Request-response `/api/voice/ask` orchestrator (Audio → Whisper ASR → RAG Tutor → Kokoro-82M TTS → Audio + Text).
- `ml_service/eeg/`: Fixed preprocessing (artifact rejection *before* normalization), leakage-free contiguous train/val split, standardized inference on existing recordings, signal-quality & model-version reporting.

---

## 4. VRAM & Concurrency Strategy (RTX 4050 — 6 GB)

| Model | Target Device | Est. Footprint | Loading Policy |
|---|---|---|---|
| `intfloat/multilingual-e5-small` | CPU | ~0.5 GB RAM | Always loaded (fast on i5 CPU) |
| `EEGNet` (1-ch, ~15K–100K params) | CPU / GPU | < 50 MB | Loaded on demand for EEG endpoints |
| `Qwen3-4B-Instruct-2507` (Q4_K_M GGUF) | GPU (`n_gpu_layers=-1` or partial offload) | ~2.8–3.5 GB VRAM | Primary active GPU model; 4096 ctx |
| `SmolVLM2-500M` | GPU (FP16 / 4-bit) | ~1.2–1.8 GB VRAM | Lazy-loaded; unloads LLM if VRAM < 2.2 GB free |
| `openai/whisper-small` (`faster-whisper` `int8`) | GPU/CPU | ~0.6–1.0 GB VRAM | Lazy-loaded; unloads if VRAM tight |
| `Kokoro-82M` | CPU / GPU | ~0.3–0.5 GB | Prefer CPU to avoid evicting LLM |

An `asyncio.Lock` serializes GPU-heavy requests so two concurrent requests cannot OOM the 6 GB GPU.
