# Agent 06: Principal LLM Engineering & AI Tutor Architect Investigation

**Branch:** `dragon` (`cc693f2`, read-only)  
**Date:** 2026-11-30  
**Scope:** Complete audit of existing LLM providers, prompt engineering, AI tutor execution flow, and migration readiness for local-first models (`Qwen3-4B-Instruct-2507` / `Qwen3-1.7B`).

---

## 1. Existing LLM Architecture (`VERIFIED`)

All LLM invocations currently execute **exclusively inside the React browser bundle (`frontend/src/`)**. Neither `frontend/Backend/` (despite listing `@google/generative-ai` in `package.json`) nor `ml_service/` performs any LLM inference.

---

## 2. Provider Inventory (`VERIFIED`)

| Provider | SDK / Client | Model ID | API Key Env Var (Redacted) | Call Locations | Fallback / Retry / Timeout / Stream |
|---|---|---|---|---|---|
| **Google Gemini** | `@google/generative-ai` (`0.24.1`) | `'gemini-flash-latest'` | `import.meta.env.VITE_API_KEY` | `CourseChat.tsx` (7 calls), `GameifiedRoadmap.tsx` (2), `CollaborationPage.tsx` (1), `RoadmapCreatorPage.tsx` (1) | **No** retry, **no** timeout, **no** streaming (`generateContent` only). Only `CourseChat.tsx` has Groq fallback |
| **Groq** | Browser `fetch` (`https://api.groq.com/openai/v1/chat/completions`) | `"llama-3.3-70b-versatile"` | `import.meta.env.VITE_GROQ_API_KEY` | `CourseChat.tsx:233-269` (monkey-patched fallback) | Triggered on any Gemini error inside `CourseChat.tsx` only; **no** retry, **no** timeout, **no** streaming |
| **Local LLM** | — | — | — | — | **NOT FOUND** (`DOCUMENTATION ONLY` in `docs/ml/ai-model-benchmark-plan.md`) |

---

## 3. AI Tutor Execution Flow (`VERIFIED`)

Despite its filename, `CourseChat.tsx` is a **one-shot structured course/quiz generator**, not a conversational RAG tutor:

```mermaid
sequenceDiagram
    participant U as Learner
    participant CC as CourseChat.tsx (Browser)
    participant G as Gemini API (gemini-flash-latest)
    participant Q as Groq API (llama-3.3-70b-versatile)

    U->>CC: Enter topic & click "Generate Outline"
    alt topic === "optics"
        CC-->>U: Load hardcoded optics-data.ts
    else any other topic
        CC->>G: model.generateContent(inline prompt + responseSchema)
        alt Gemini succeeds
            G-->>CC: JSON string
        else Gemini throws
            CC->>Q: POST /openai/v1/chat/completions (json_object)
            Q-->>CC: JSON string
        end
        CC->>CC: JSON.parse(response.response.text())
        CC-->>U: Render outline / reading / quiz
    end
```

---

## 4. Prompt Inventory (`VERIFIED`)

All prompts are **inline template strings** inside React event handlers (no system prompt, no few-shot examples, no prompt versioning, no context injection from uploaded documents, and no unit tests):

| Location | Purpose | Output Format & Validation |
|---|---|---|
| `CourseChat.tsx:418-446` | Generate 5–7 module course outline + study time | `SchemaType.OBJECT` (`courseTitle`, `recommendedStudyTime`, `outline[]`); raw `JSON.parse()` |
| `CourseChat.tsx:466-494` | Condense/adjust outline to user-selected timeframe | `SchemaType.OBJECT` (`outline[]`); raw `JSON.parse()` |
| `CourseChat.tsx:520-524` | Generate `READING` explanation for module | Plain text (`response.text()`, "avoid markdown") |
| `CourseChat.tsx:548-550` | Generate `COMIC` panel scene description | Plain text (no image generator connected; displays text) |
| `CourseChat.tsx:589-609` | Suggest 3 hands-on projects (`fetchProjectSuggestions`) | `SchemaType.OBJECT` (`projects[]`); raw `JSON.parse()` |
| `CourseChat.tsx:627-630` | Translate reading text (`handleLanguageChange`) | Plain text |
| `CourseChat.tsx:715-744` | Generate 3-question MCQ quiz | `SchemaType.OBJECT` (`questions[]`); raw `JSON.parse()` |
| `GameifiedRoadmap.tsx:284-292,387-406` | Generate concept list & boss quiz | `SchemaType.OBJECT`; raw `JSON.parse()` |
| `CollaborationPage.tsx:165-190` | Generate 5-question group quiz | `SchemaType.OBJECT`; raw `JSON.parse()` |
| `RoadmapCreatorPage.tsx:146-177` | Generate 5-level roadmap + 3 boss questions | `SchemaType.OBJECT`; raw `JSON.parse()` |

---

## 5. Generation Capability Matrix

| Capability | Status | Evidence |
|---|---|---|
| Concept Explanations (`READING`) | **Implemented (Inline Prompt)** | `CourseChat.tsx:519-526` |
| Lesson / Outline Generation | **Implemented (Inline Prompt)** | `CourseChat.tsx:418-458` |
| Quiz Generation | **Implemented (Inline Prompt)** | `CourseChat.tsx:715-753`, `GameifiedRoadmap.tsx`, `CollaborationPage.tsx` |
| Structured JSON Outputs | **Partial (Unvalidated)** | Uses Gemini `responseSchema` / Groq `json_object` + raw `JSON.parse()` with no schema validator |
| Free-Form Q&A / Conversation History | **Not Found** | No chat input, message history, or follow-up Q&A exists in `CourseChat.tsx` |
| Summarisation / Revision Planning | **Not Found** | No summary or revision-plan prompt exists |
| RAG Grounding & Citations | **Not Found** | Zero document ingestion, vector retrieval, or source citations |
| Streaming Responses | **Not Found** | `generateContentStream` is unused |

---

## 6. Provider Coupling & Secret-Management Risks (`VERIFIED`)

1. **Critical Secret Exposure:** `VITE_API_KEY` and `VITE_GROQ_API_KEY` are injected into client-side Vite bundles (`import.meta.env.VITE_*`), exposing them in browser DevTools/network requests.
2. **SDK Coupling:** Components directly import `GoogleGenerativeAI` and `SchemaType` from `@google/generative-ai`. Replacing Gemini/Groq with local FastAPI inference requires abstracting these calls behind a backend REST client (`src/services/ai/`).
3. **Unvalidated JSON Parsing:** `JSON.parse(response.response.text())` assumes valid JSON; Groq fallback occasionally wraps JSON in prose/fences, which throws `SyntaxError` at runtime.

---

## 7. Local Model Migration Assessment (`Qwen3-4B-Instruct-2507` / `Qwen3-1.7B`)

- **Prompt & Context Fit:** Existing prompts are short (< 500 tokens), fitting comfortably within a conservative **4,096–8,192 token** context window on the RTX 4050 (6 GB VRAM).
- **Structured Output:** Gemini's `responseSchema` must be replaced by **server-side Pydantic v2 validation + bounded retry (max 2)** + grammar/JSON-mode in `llama-cpp-python` (or explicit JSON system instructions).
- **Latency & Concurrency:** Sequential `asyncio.Lock` + `ModelRegistry` is required so `Qwen3-4B` (~2.8–3.5 GB Q4_K_M) does not collide with `SmolVLM2-500M` or `whisper-small` in 6 GB VRAM.
- **Recommended Provider Abstraction:** Create a backend `LLMClient` interface in `ml_service/llm/runtime/` (`generate(prompt_id, variables, response_model)`) called by Node `/api/ai/*` routes, removing all `@google/generative-ai` imports from `frontend/src/`.
