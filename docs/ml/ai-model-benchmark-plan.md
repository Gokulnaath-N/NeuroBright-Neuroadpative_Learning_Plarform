# NeuroBright — AI Model Benchmark Plan

**Target Hardware:** NVIDIA GeForce RTX 4050 Laptop GPU (6,141 MiB VRAM; 5,920 MiB free at idle), Intel i5 CPU, Windows 11.  
**Policy:** Local-first open-weight models only. No Gemini, Groq, or paid hosted APIs. Every model must pass a live benchmark on this machine before being locked into production config.

---

## 1. Candidate Models & Verification Checklist

| Role | Primary Candidate | Fallback Candidate | Expected Runtime | License / Card Check Required |
|---|---|---|---|---|
| **Main LLM** | `Qwen/Qwen3-4B-Instruct-2507` (GGUF `Q4_K_M`, 4096 ctx) | `Qwen/Qwen3-1.7B` (GGUF `Q4_K_M`) | `llama-cpp-python` (CUDA) or `Ollama` | Verify Apache-2.0 license & chat template |
| **Embeddings** | `intfloat/multilingual-e5-small` | `BAAI/bge-small-en-v1.5` | `sentence-transformers` on **CPU** | Verify MIT license, `query:` / `passage:` prefix |
| **Vision (VLM)** | `HuggingFaceTB/SmolVLM2-500M-Video-Instruct` (or `500M-Instruct`) | `Qwen/Qwen2.5-VL-3B` (4-bit) or OCR + LLM | `transformers` (`bfloat16`/`float16`) | Verify Apache-2.0, exact HF repo ID & image token usage |
| **ASR** | `openai/whisper-small` | `openai/whisper-base` | `faster-whisper` (`int8` / `float16`) | Verify MIT license, English + Tamil WER/quality |
| **TTS (English)** | `hexgrad/Kokoro-82M` | `pyttsx3` / `piper-tts` (local ONNX) | `kokoro` / ONNX on **CPU** | Verify Apache-2.0 & `espeak-ng` Windows dependency |
| **TTS (Tamil)** | `ai4bharat/IndicF5` | **Defer Tamil TTS** (English-only release) | `transformers` / custom repo | Verify license, reference audio requirement, VRAM & latency |

---

## 2. Benchmark Protocol (To Be Executed on Day 1–2)

All benchmarks will be executed via a dedicated script `ml_service/benchmarks/run_benchmarks.py` and recorded in `ml_service/benchmarks/results.json`.

### Metrics Captured Per Model
1. **Model Load Time (s):** Cold start from disk to ready state.
2. **Peak VRAM Usage (MiB):** Measured via `torch.cuda.max_memory_allocated()` and `nvidia-smi`.
3. **Peak System RAM Delta (MB):** Measured via `psutil.Process().memory_info().rss`.
4. **Inference Latency:**
   - LLM: Time-to-first-token (TTFT) and tokens/sec on a 512-token prompt + 256-token generation.
   - Embeddings: ms per 100 chunks (batch size 16 on CPU).
   - Vision: seconds per 1024×1024 educational diagram VQA.
   - ASR: seconds to transcribe a 15-second English clip and a 15-second Tamil clip.
   - TTS: seconds to synthesize a 20-word sentence.
5. **Quality / Reliability Gates:**
   - **LLM Structured JSON Gate:** Must produce valid Pydantic-parseable Quiz JSON on ≥ 90% of 10 test prompts (with ≤ 1 retry).
   - **LLM RAG Grounding Gate:** Must cite provided context and refuse/disclose when context is absent (0 hallucinated citations on 5 negative probes).
   - **VRAM Safety Gate:** Peak VRAM must stay **≤ 5,200 MiB** (leaving ~700–900 MiB headroom for Windows display/OS).

---

## 3. Sequential Loading & Eviction Verification

On Day 2, run a **multi-modal stress sequence**:
1. Load `E5-small` (CPU) → embed 50 chunks.
2. Load `Qwen3-4B` (GPU) → run RAG tutor query.
3. Unload `Qwen3-4B` → verify `nvidia-smi` free VRAM returns > 5,000 MiB.
4. Load `SmolVLM2-500M` (GPU) → caption 1 diagram → unload.
5. Load `Whisper-small` → transcribe 10s audio → unload/keep if VRAM < 4.5 GB total.
6. Load `Kokoro-82M` (CPU) → synthesize response.

If `Qwen3-4B-Instruct-2507` exceeds 5,200 MiB VRAM or takes > 15s for 256 tokens, automatically switch primary config to `Qwen3-1.7B` (`Q4_K_M`) or reduce `n_gpu_layers` to offload partial layers to RAM.
