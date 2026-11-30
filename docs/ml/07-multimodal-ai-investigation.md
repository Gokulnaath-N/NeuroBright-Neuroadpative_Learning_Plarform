# Agent 07: Principal Multimodal AI & Content Processing Architect Investigation

**Branch:** `dragon` (`cc693f2`, read-only)  
**Date:** 2026-11-30  
**Scope:** Audit of all multimodal content ingestion, processing, external media APIs, speech/audio, and local-model migration readiness across `frontend/`, `frontend/Backend/`, and `ml_service/`.

---

## 1. Modality Inventory (`VERIFIED`)

| Modality | Status | Frontend Component | Backend Route / Service | Extraction / Understanding |
|---|---|---|---|---|
| **Plain Text (Generated)** | **Implemented (AI-Gen Only)** | `CourseChat.tsx:519-526` (`READING`) | Browser Gemini/Groq | Generated from topic string; no user text/doc ingestion |
| **PDF Documents** | **NOT FOUND** | None | None | Zero `multer`, zero `<input type="file">`, zero PDF/OCR libs |
| **Images / Comics** | **Static / Text-Only** | `CourseChat.tsx:539-554` (`COMIC`) | None | Static local images (`OpticsComics.jpeg`, `FullStackComic.png`) or Gemini text prompt; zero VLM/OCR |
| **3D Visuals / WebXR** | **Static Embeds + Local Three.js** | `CourseChat.tsx:527-538`, `features/webxr/*` | None | Hardcoded Sketchfab URLs & Three.js scenes (2 files have TS errors) |
| **YouTube Videos** | **Search & Embed Only** | `CourseChat.tsx:555-576`, `YouTubeSearch.tsx` | `GET :5000/api/videos` (`server.js:47-79`) | Metadata search via YouTube Data API v3; **no** transcripts, frames, or AI understanding |
| **Local Video Files** | **NOT FOUND** | None | None | No video upload or frame sampling |
| **Audio Upload / ASR** | **NOT FOUND** | None | None | No microphone capture, no audio upload, no STT |
| **Text-to-Speech (TTS)** | **Browser Web Speech API** | `CourseChat.tsx:640-670` (`handleToggleTTS`) | None | Uses `window.speechSynthesis` (`SpeechSynthesisUtterance`); no local neural TTS |

---

## 2. PDF Processing Architecture (`NOT FOUND`)

There is **no** PDF upload, file validation (`multer` / `python-multipart` is in `ml_service/requirements.txt` but unused), page extraction, OCR fallback, table extraction, chunking, or metadata indexing anywhere in `dragon`. Scanned and digital PDFs are completely unsupported today.

---

## 3. Image Processing Architecture (`VERIFIED`)

- **No Image Understanding:** The application never inspects, OCRs, captions, or embeds images.
- `COMIC` mode (`CourseChat.tsx:539-554`) either renders a hardcoded asset (`/src/assets/FullStackComic.png` or `/src/assets/OpticsComics.jpeg`) or asks Gemini for a *textual comic description* and renders that text.
- The only image upload in the codebase is `GameifiedRoadmap.tsx:27-44`, which exports a DOM certificate via `html2canvas` (`image/png` base64) and `POST`s it to `/api/reminders/whatsapp/certificate` (`server.js:142-211`) to forward to Meta's WhatsApp Media API.

---

## 4. YouTube & Video Architecture (`VERIFIED`)

1. `CourseChat.tsx:563` calls `GET http://localhost:5000/api/videos?query=${module.title} ${topic} ${langQuery}`.
2. `frontend/Backend/server.js:53-74` calls `https://www.googleapis.com/youtube/v3/search` (`videoDuration: 'long'`, `maxResults: 15`, `safeSearch: 'strict'`, `YOUTUBE_API_KEY`).
3. Returns `{ id, title, description, thumbnail, channelTitle, publishedAt }` rendered by `YouTubeSearch.tsx`.
4. **Gaps:** No YouTube caption/transcript fetching, no timestamp indexing, no frame extraction, no video summarization, and the AI tutor has **zero** awareness of video content.

---

## 5. Audio & Speech Architecture (`VERIFIED`)

- **ASR / Voice Input:** **NOT FOUND.** No `MediaRecorder`, no `SpeechRecognition`, no `faster-whisper`.
- **TTS (`CourseChat.tsx:640-670`):** `handleToggleTTS(text)` strips basic characters, constructs `new SpeechSynthesisUtterance(cleanText)`, and calls `window.speechSynthesis.speak(utterance)`. Language/voice quality depends entirely on OS/browser voices; no audio file storage or streaming exists.

---

## 6. Common Content Representation & Error Handling (`VERIFIED`)

- **No Common Schema:** Each mode in `CourseChat.tsx` stores an ad-hoc object in `contentCache` (`string` for `READING`/`COMIC`, `{ type: 'embed', url }` for `3D_VISUALS`, `{ type: 'grid' | 'error' }` for `VIDEO`). There is **no** unified `ContentItem` representation (`contentId`, `sourceType`, `courseId`, `topic`, `extractedText`, `mediaRefs`, `timestamps`, `embeddings`).
- **Error Handling:** `CourseChat.tsx:568-571` catches YouTube errors into `videoError`; `server.js:75-78` returns HTTP 500 without distinguishing quota-exceeded (`403`) vs missing key vs timeout (no `axios` timeout configured).

---

## 7. Local Model Migration Assessment (RTX 4050 — 6 GB VRAM)

| Modality | Candidate | Compatibility & Engineering Requirements |
|---|---|---|
| **Vision** | `HuggingFaceTB/SmolVLM2-500M` | Must be lazy-loaded in `ml_service` with `ModelRegistry` VRAM eviction (unloading `Qwen3-4B` first if free VRAM < 2.2 GB). Video understanding must use sampled keyframes + audio transcript, never raw full-video tensors. |
| **ASR** | `openai/whisper-small` (`faster-whisper`) | Fits in `int8` (~0.6–1.0 GB VRAM or CPU fallback). Requires `MediaRecorder` WAV/WebM upload endpoint (`POST /api/voice/ask`, max 10 MB) and separate English vs Tamil WER evaluation. |
| **TTS (EN)** | `Kokoro-82M` | Prefer CPU/ONNX execution (~0.3–0.5 GB RAM) so it never evicts `Qwen3-4B` from GPU; verify `espeak-ng` Windows runtime dependency. |
| **TTS (TA)** | Indic candidate (e.g., `IndicF5`) | Unverified on Windows/6 GB VRAM; must be benchmarked and gated behind English-first completion. |
| **Text / RAG** | `Qwen3-4B-Instruct-2507` + `multilingual-e5-small` | `E5-small` runs on CPU (~0.5 GB RAM) to embed unified `ContentItem` chunks from PDF/TXT/VLM-captions/Whisper-transcripts into persistent FAISS/Chroma. |

---

## 8. Technical Risks & Recommended Improvements

1. **P0 — Build Unified Multimodal Ingestion (`ml_service/rag/` & `multimodal/`):** Implement file-size/MIME validation (≤ 25 MB), PDF text extraction (`pypdf`/`pymupdf`), image captioning/VQA (`SmolVLM2-500M`), audio/video transcription (`faster-whisper`), and sampled-frame video extraction into a single `ContentItem` + chunk schema.
2. **P0 — Remove External Key Dependencies:** Replace browser-side Gemini/Groq `COMIC`/text calls with local FastAPI inference via Express proxy.
3. **P1 — Replace Browser `SpeechSynthesis` with Local Voice Pipeline:** Add Push-to-Talk `MediaRecorder` UI → Express `/api/voice/ask` → `whisper-small` → RAG Tutor → `Kokoro-82M` WAV playback.
4. **P2 — Harden YouTube Proxy:** Add `axios` timeout and graceful degradation when `YOUTUBE_API_KEY` is absent or offline.
