# Agent 08: Principal Model Management & MLOps Architect Investigation

**Branch:** `dragon` (`cc693f2`, read-only)  
**Date:** 2026-11-30  
**Scope:** Audit of existing model artifacts, loading lifecycle, registry absence, hardware/CUDA runtime readiness, 6 GB VRAM memory constraints, and reproducibility across `ml_service/` and `neurobright_env`.

---

## 1. Model Inventory (`VERIFIED`)

| Model | Purpose | Framework | Source / Location | Loading & Inference | Input / Output Schema |
|---|---|---|---|---|---|
| **EEGNet (1-ch, active)** | 3-class EEG state (`focused`, `drowsy`, `neutral`) | PyTorch (`nn.Module`) | `ml_service/pipeline/training/eegnet.py:7` → `ml_service/models/saved/eegnet_best.pth` (`543,997 B`) | `RealtimeEngine.__init__()` (`realtime_engine.py:34-49`), `predict_window()` (`line 93`) | `(B, 1, 1000)` → `(B, 3)` logits |
| **EEGNet (1-ch, tuned)** | Optuna-tuned 1-ch checkpoint (`F1=32, D=6, F2=192`) | PyTorch (`nn.Module`) | `ml_service/models/saved/eegnet_tuned.pth` (`1,708,056 B`) | Saved by `tune.py:132`; **fails to load** with `config.yaml` (`size mismatch`) | `(B, 1, 1000)` → `(B, 3)` |
| **EEGNet (3-ch, legacy)** | Legacy 3-ch (`Fp1, Fp2, A1`) | PyTorch (`nn.Module`) | `src/models/eegnet.py:12` → `models/saved/eegnet_{best,tuned}.pth` (`426,791 B` / `552,280 B`) | `ModelLoader.load_model()` (`src/models/model_loader.py:62`) | `(B, 3, 1000)` → `(B, 3)` |
| **Gemini (`gemini-flash-latest`)** | Cloud LLM (course/quiz/roadmap) | `@google/generative-ai` | Remote API (called from `frontend/src/`) | Browser `model.generateContent()` | Text/JSON prompt → text/JSON |
| **Groq (`llama-3.3-70b-versatile`)** | Cloud LLM fallback | `fetch` REST | Remote API (`CourseChat.tsx:243-250`) | Browser `fetch()` | OpenAI chat JSON → text/JSON |
| **Local AI Candidates** | `Qwen3-4B/1.7B`, `E5-small`, `SmolVLM2-500M`, `Whisper-small`, `Kokoro-82M` | — | **NOT FOUND** (documented in `docs/ml/ai-model-benchmark-plan.md` only) | — | — |

---

## 2. Existing Model Storage & Registry Assessment (`VERIFIED`)

- **No Central Model Registry:** `ml_service/` has **no** registry, **no** model aliases, **no** lifecycle states, **no** artifact manifest/checksum, and **no** compatibility checks.
- **Duplicated Loading Logic:** `src/models/model_loader.py` saves rich checkpoint dicts (`epoch`, `model_state_dict`, `optimizer_state_dict`, `metrics`, `config`), whereas active `ml_service/pipeline/training/train.py:184` and `tune.py:132` save **raw `state_dict` `OrderedDict`s only** with zero metadata, overwriting `eegnet_best.pth` / `eegnet_tuned.pth` in place.
- ** Broken `ml_service/venv`:** `ml_service/venv` is incomplete (`pyyaml` missing); active Python environment is root `neurobright_env`.

---

## 3. Model-Loading Lifecycle (`VERIFIED`)

Tracing `ml_service/api/main.py`:
1. **Import Time (`line 19`):** `config = load_config()` reads `ml_service/config/config.yaml`.
2. **Startup (`lifespan`, `lines 27-45`):** Instantiates `RealtimeEngine(config)` once → loads `eegnet_best.pth` into `self.model.eval()` on `torch.device('cuda' if torch.cuda.is_available() else 'cpu')`. If loading fails, logs error and leaves `inference_engine = None` (server still starts!).
3. **Request Time:** Does not reload per request; not thread-safe/async-locked; no explicit shutdown cleanup (`del model`, `torch.cuda.empty_cache()`).

---

## 4. Hardware & Runtime Dependencies (`VERIFIED` via Live Inspection)

Executed read-only check with `.\neurobright_env\Scripts\python.exe`:
- **GPU Hardware (`nvidia-smi`):** `NVIDIA GeForce RTX 4050 Laptop GPU` (`6,141 MiB` total VRAM, `5,920 MiB` free).
- **Python:** `3.11.9`
- **PyTorch:** `2.14.0+cpu` — **`CUDA_available: False`**, **`CUDA_version: None`**! *(Critical MLOps finding: `neurobright_env` currently has a CPU-only PyTorch wheel installed despite the RTX 4050 GPU.)*
- **Missing Local AI Packages (`ModuleNotFoundError`):** `transformers`, `accelerate`, `bitsandbytes`, `llama_cpp`, `onnxruntime`, `faster_whisper`, `sentence_transformers`, `kokoro`, `langgraph`, `faiss`, `chromadb`, `pypdf` are **all absent** from `neurobright_env`.
- **Node/Web:** Node `v24.14.1`, npm `11.11.0`; `docker` CLI not installed.

---

## 5. Local LLM Runtime Readiness & 6 GB VRAM Constraints (`VERIFIED`)

1. **Immediate Prerequisite:** Install CUDA-enabled PyTorch (for `SmolVLM2-500M` / GPU acceleration) and `llama-cpp-python` (with CUDA support for GGUF `Q4_K_M` `Qwen3-4B-Instruct-2507` / fallback `Qwen3-1.7B`), plus `sentence-transformers`, `faster-whisper`, `kokoro`, `langgraph`, `faiss-cpu`, and `pypdf`.
2. **6 GB VRAM Budget Reality:**
   - Windows display/OS consumes ~220 MiB (`5,920 MiB` free). Safe ceiling is **≤ 5,200 MiB**.
   - **Multiple heavy models CANNOT remain resident simultaneously.**
   - `intfloat/multilingual-e5-small` (~0.5 GB) and `Kokoro-82M` (~0.3–0.5 GB) should run on **CPU** so they never evict the GPU LLM.
   - `Qwen3-4B` (`Q4_K_M`, 4096 ctx) and `SmolVLM2-500M` must share GPU sequentially via lazy load + explicit unload (`gc.collect()` + `torch.cuda.empty_cache()`) guarded by an `asyncio.Lock`.
   - `EEGNet` (`133,731` params, `< 50 MB`) can run on CPU or GPU with negligible footprint.

---

## 6. Artifact Reproducibility & Versioning (`VERIFIED`)

- **Currently Missing:** Model version IDs, SHA-256 checksums, dataset/preprocessing hashes, exact `pip freeze` lockfiles, and logged confusion matrices (`train.py` prints metrics to stdout instead of `logger`).
- **Rollback:** Impossible today because `eegnet_best.pth` is overwritten in place with no versioned directory or `.meta.json`.

---

## 7. Recommended Model-Management Architecture (Single-Service Modular)

Keep everything inside `ml_service/` (no extra microservices) by adding `ml_service/core/model_registry.py`:
1. **Model Manifest (`ml_service/config/models.yaml`):** Declares `model_id`, `version`, `task`, `runtime` (`llama_cpp`, `transformers`, `faster_whisper`, `onnx`/`cpu`, `pytorch`), `device` (`cuda`/`cpu`), `quantization`, `max_ctx`, `vram_estimate_mb`.
2. **`ModelRegistry` Singleton:**
   - `get(model_id)` with `asyncio.Lock`, lazy loading, and automatic eviction of other GPU-heavy models if `free_vram_mb < required_mb + 700`.
   - `unload(model_id)` calling `del` + `gc.collect()` + `torch.cuda.empty_cache()`.
   - `health()` returning `{ gpu_available, vram_free_mb, loaded_models, model_versions }`.
3. **EEG Checkpoint Sidecar (`.meta.json`):** Save `{ model_version, model_config, class_names, split_strategy, val_macro_f1, confusion_matrix, sha256 }` alongside `eegnet_best.pth`.
