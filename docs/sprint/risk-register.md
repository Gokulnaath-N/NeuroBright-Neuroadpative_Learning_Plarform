# NeuroBright — Risk Register

| ID | Risk | Likelihood | Impact | Mitigation / Contingency | Owner |
|---|---|---|---|---|---|
| **R1** | **6 GB VRAM OOM when switching between `Qwen3-4B`, `SmolVLM2-500M`, and `Whisper-small`** | High | Critical | Enforce `ModelRegistry` with `asyncio.Lock`, explicit `unload()` + `torch.cuda.empty_cache()`, run `E5-small` & `Kokoro-82M` on CPU; fall back to `Qwen3-1.7B` (`Q4_K_M`) if VRAM > 5.2 GB | `dragon` |
| **R2** | **Windows Application Control (`WinError 4551`) blocking PyTorch/pandas DLLs in restricted shells** | High (Observed) | High | Verify execution in standard user PowerShell/CMD outside restricted sandbox; document exact Python/CUDA DLL requirements | `dragon` + `darshan` |
| **R3** | **Docker not installed on primary dev workstation** | High (Observed) | Medium | Author `docker-compose.yml` & `Dockerfiles` for CI/AWS portability, and provide a verified local multi-process startup script (`start_dev.ps1`) for Windows | `darshan` |
| **R4** | **Tamil TTS (`ai4bharat/IndicF5`) dependency/VRAM/quality failure** | Medium | Medium | Benchmark early on Day 5; gate Tamil voice behind a feature flag and ship reliable English voice first without blocking sprint | `dragon` |
| **R5** | **Exposed Gemini/Groq API keys already in local `.env.local` / git history** | High | Critical | Remove all browser LLM SDKs immediately, rotate exposed keys externally, and audit `.gitignore` before pushing | `darshan` |
| **R6** | **EEG model accuracy drops significantly once 75%-overlap leakage is fixed** | High | Medium | Expected and scientifically honest; report true contiguous-split macro-F1 & confusion matrix and label EEG strictly as experimental | `dragon` |
| **R7** | **7-day scope creep (e.g., multiplayer CollaborationPage WebSockets)** | Medium | High | Keep `CollaborationPage` clearly marked as solo/demo practice mode or defer real-time multiplayer; focus 100% on the 20 DoD items | Both |
| **R8** | **Malformed LLM JSON breaking Quiz/Summary flows** | Medium | Medium | Enforce Pydantic validation + bounded retry (max 2) + explicit error response; never trust raw LLM output | `dragon` |
