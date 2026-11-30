# NeuroBright AI & EEG Service (`ml_service`)

Unified Python + FastAPI service for **local-first AI tutoring, RAG, multimodal understanding, voice AI, and experimental 1-channel EEG analysis**.

---

## 1. Existing Modules (Implemented)

- **`app.py`** — CLI entry point (`test`, `collect`, `process`, `train`, `tune`, `evaluate`, `infer`, `server`).
- **`api/`** — FastAPI server (`main.py`), Pydantic schemas (`schemas.py`), WebSocket manager (`websocket_manager.py`).
- **`pipeline/ingestion/`** — Arduino UNO R4 1-channel (`Fp1`) binary serial reader (`arduino_reader.py`), session recorder, connection test.
- **`pipeline/preprocessing/`** — Notch/bandpass filters (`filters.py`), sliding windows (`windowing.py`), artifact rejection (`artifact_rejection.py`), batch pipeline (`process_pipeline.py`).
- **`pipeline/features/`** — Relative band powers (`band_powers.py`), Hjorth parameters, spectral entropy.
- **`pipeline/training/`** — 1-channel `EEGNet` (`eegnet.py`), `EEGDataset`, training (`train.py`), Optuna tuning (`tune.py`).
- **`pipeline/inference/`** — `RealtimeEngine` (`realtime_engine.py`).
- **`pipeline/adaptive/`** — `AdaptiveLearningEngine` hysteresis FSM (`learning_engine.py`).
- **`utils/`** — Config loader, logger, custom exceptions.

> **Known Day 1 Fixes Required:** `process_pipeline.py` (artifact rejection order), `train.py` (contiguous split to eliminate 75%-overlap leakage), and `api/main.py` (async/threaded inference + endpoint alignment).

---

## 2. Planned Sprint Modules (Days 2–5, Owner: `dragon`)

- **`core/model_registry.py`** — Lazy loading, GPU VRAM guard (RTX 4050 6 GB ceiling), sequential unloading, health checks.
- **`llm/`** — Quantized local LLM runtime (`Qwen3-4B-Instruct-2507` / fallback `Qwen3-1.7B`), versioned prompts, Pydantic-validated JSON outputs.
- **`rag/`** — Document validation, text extraction, chunking, `intfloat/multilingual-e5-small` embeddings (CPU), persistent FAISS/Chroma index, metadata-filtered retrieval with citations.
- **`multimodal/`** — `SmolVLM2-500M` image/diagram VQA & sampled-frame video captioning, audio/video transcription.
- **`voice/`** — `faster-whisper` (`whisper-small`) ASR + `Kokoro-82M` English TTS (and gated `IndicF5` Tamil benchmark).
- **`workflows/`** — Bounded LangGraph workflows (Tutor, Explanation Adaptation, Quiz Generation, Summary & Revision Planner).
- **`adaptive_learning/`** — Topic-mastery estimator & recommendation engine from persisted quiz/session data.
- **`evals/` & `tests/`** — RAG/LLM evaluation datasets and `pytest` unit/integration suites.

---

## 3. Running Locally

```powershell
cd ml_service
..\neurobright_env\Scripts\python.exe verify_structure.py
..\neurobright_env\Scripts\python.exe app.py --mode server
```
