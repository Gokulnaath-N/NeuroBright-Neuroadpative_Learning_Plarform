# Agent 04: Principal ML Inference & Backend Integration Architect Investigation

**Branch:** `dragon` (`cc693f2`, read-only)  
**Date:** 2026-11-30  
**Scope:** End-to-end trace of ML model serving (`ml_service/api/`), real-time inference (`RealtimeEngine`), Node.js/Express integration (`frontend/Backend/`), WebSockets, and React frontend (`CourseChat.tsx`).

---

## 1. FastAPI Service Architecture (`VERIFIED`)

- **Entry Point:** `ml_service/api/main.py` (invoked via `ml_service/app.py --mode server` → `uvicorn.run(app, host='0.0.0.0', port=8000)`).
- **Routers:** None (all routes registered directly on `app = FastAPI(...)` at `main.py:48`).
- **Startup (`lifespan`, `main.py:27-45`):**
  - Loads `config = load_config()` (`line 19`, module import time).
  - Instantiates `ws_manager = WebSocketManager()` (`line 20`).
  - Instantiates `inference_engine = RealtimeEngine(config)` (`line 36`) — **loads `eegnet_best.pth` once at startup** onto `cuda` if available else `cpu`, and sets `self.current_state = None`.
  - Instantiates `adaptive_engine = AdaptiveLearningEngine()` (`line 37`).
  - Swallows any startup exception with `logger.error(f"Startup failed: {e}")` (`line 41`), leaving `inference_engine = None` without failing server startup.
- **CORS (`main.py:55-61`):** Allows `[config['api']['frontend_url']]` (`http://localhost:3000`), `allow_credentials=True`, `allow_methods=["*"]`, `allow_headers=["*"]`.

---

## 2. FastAPI Endpoint Inventory (`VERIFIED`)

| Method & Path | Request Schema | Response Schema | Auth | Model Dependency | Actual Behavior & Bugs |
|---|---|---|---|---|---|
| `GET /api/health` | None | `HealthResponse` (`{status, version}`) | None | None | Returns `{'status': 'ok', 'version': '1.0.0'}` (`main.py:108-114`); does not check model/GPU/serial health |
| `GET /api/status` | None | `StatusResponse` (`{hardware_connected, model_loaded, current_state, uptime}`) | None | `inference_engine` | `current_state` is `'unknown'` while `inference_engine.current_state is None` (`main.py:117-125`). Triggers Pydantic `model_` namespace warning |
| `GET /api/session/start` | None | Untyped `dict` | None | `inference_engine.reader` | Mutates server state via `GET`; calls `reader.connect()` (`line 137`) **only** — never starts `inference_engine.start()`. Returns HTTP `200` on error |
| `GET /api/session/stop` | None | Untyped `dict` | None | `inference_engine.reader` | Mutates server state via `GET`; calls `reader.disconnect()`. Returns HTTP `200` on error |
| `GET /api/history` | None | Untyped `dict` | None | None | **Placeholder stub** returning `{'predictions': [], 'total_count': 0}` (`main.py:164-170`) |
| `WS /ws/brain-state` | None | JSON (`BrainStateResponse` shape) | None | `inference_engine`, `adaptive_engine` | Loops every `0.5s`; checks `inference_engine.current_state is not None` (always `None` in server mode). Calls `adaptive_engine.update()` per client |

---

## 3. Model Inference Flow (`VERIFIED`)

Inside `ml_service/pipeline/inference/realtime_engine.py`:
1. **Model Loading (`__init__`, `lines 34-49`):** Loads `models/saved/eegnet_best.pth` once at `RealtimeEngine` instantiation, calls `self.model.eval()`. No `ModelRegistry`, no explicit memory cleanup, no timeout.
2. **Preprocessing (`preprocess_window`, `lines 59-91`):**
   - Applies `notch_filter` (50 Hz) and `bandpass_filter` (1–45 Hz) on the 1,000-sample window, then `normalize_window` (z-score), then `.transpose(0, 1).unsqueeze(0)` → `(1, 1, 1000)` `FloatTensor`.
   - **No artifact rejection** and **no NaN/Inf validation** are performed before tensor creation.
3. **Prediction (`predict_window`, `lines 93-126`):**
   - `with torch.no_grad(): outputs = self.model(window_tensor)` → `torch.softmax(outputs, dim=1)` → `torch.max(probs, 1)`.
   - Computes `self.band_powers = compute_relative_band_powers(window, ...)` on the **unfiltered** `window` (`line 117`).
4. **Smoothing (`smooth_predictions`, `lines 128-145`):** 5-window majority vote (`deque(maxlen=5)`, `np.bincount(..., minlength=3)`).
5. **Serialization (`get_current_state`, `lines 147-159`):** Returns `band_powers: {k: v.mean() ...}` where `v.mean()` is `np.float64` (risk of `TypeError` in `websocket.send_json(data)`).
6. **Blocking Loop (`start`, `lines 161-202`):** Synchronous `while True:` reading `ArduinoReader.read_packet()`. Because `api/main.py` never calls `start()` in a thread/async task, **zero predictions are ever produced in FastAPI server mode**.

---

## 4. Node.js Backend Integration (`VERIFIED`)

Inspected `frontend/Backend/server.js`, `routes/{auth.js, userRoutes.js}`, and `middleware/authMiddleware.js`:
- **Does Node.js call FastAPI?** **No.** `server.js` has zero references to `8000`, `ML_SERVICE`, or `ml_service`.
- **HTTP Client:** `axios` is used only for YouTube Data API v3 (`GET /api/videos`) and Meta WhatsApp Graph API (`POST /api/reminders/whatsapp*`), with **no timeouts** and **no retry logic**.
- **Duplicate Inference Logic:** None in Node.js.
- **Auth & Security:** `protect` middleware (`authMiddleware.js`) secures `/api/user/study-session`, but `/api/reminders/whatsapp*` and `/api/videos` are **unauthenticated**. `auth.js:9` and `authMiddleware.js:12` contain hardcoded JWT fallback `'supersecretjwtkey_for_neurobright_2026'`, and `auth.js:52` leaks `error.stack` on HTTP 500.

---

## 5. WebSocket & React Frontend Integration (`VERIFIED`)

- **WebSocket Server (`ml_service/api/websocket_manager.py`):** Initialized in `main.py:20` (`ws_manager`). `websocket_endpoint()` accepts connections and loops every `0.5s`, calling `websocket.send_json(data)` directly (not `ws_manager.broadcast()`).
- **Frontend (`frontend/src/features/course-chat/CourseChat.tsx`):**
  - **Line 298:** `const [isAutoCycling, setIsAutoCycling] = useState(true);` — by default, BCI status in the UI (`lines 1079-1101`) is **100% simulated** via a 15-second `setInterval(cycleStatus, 15000)` (`lines 330-347`).
  - **Lines 351-389 (`fetchRealBCIState`):** When the user toggles `"Auto-cycle demo"` off, `CourseChat.tsx:359` polls `fetch("http://localhost:8000/api/bci-state")` every 5 seconds and reads `data.emotion` (`line 366`).
  - **Why Predictions Never Reach Frontend:**
    1. `ml_service/api/main.py` has **no** `/api/bci-state` route (returns `404`).
    2. `CourseChat.tsx` has **no WebSocket client** for `/ws/brain-state`.
    3. Even if a WebSocket client connected to `/ws/brain-state`, `ml_service` never starts `RealtimeEngine.start()`, so `current_state` stays `None`.
    4. `CourseChat.tsx:377` only logs `console.error("BCI Connection Error:", error)` with no UI error state.

### Sequence Diagram: Actual vs. Broken EEG Prediction Path

```mermaid
sequenceDiagram
    participant FE as React (CourseChat.tsx)
    participant FA as FastAPI (ml_service/api/main.py :8000)
    participant RE as RealtimeEngine
    participant HW as Arduino (COM5)

    Note over FE: Default: isAutoCycling = true (15s simulated cycle)
    FE->>FE: setBciState(FOCUSED -> NEUTRAL -> DROWSY)

    Note over FE,FA: When user disables Auto-cycle demo:
    FE->>FA: GET http://localhost:8000/api/bci-state (every 5s)
    FA-->>FE: 404 Not Found (route does not exist)
    FE->>FE: console.error("BCI Connection Error")

    Note over FA,HW: Even if WS /ws/brain-state client connects:
    FE->>FA: WS /ws/brain-state
    FA->>FA: GET /api/session/start -> reader.connect() ONLY
    Note right of RE: RealtimeEngine.start() is NEVER called!
    loop every 0.5s
        FA->>RE: check current_state != None
        RE-->>FA: None (no data sent to WS client)
    end
```

---

## 6. API Contract Comparison (`docs/api/api-contracts.md` vs Code)

| Area | `docs/api/api-contracts.md` (Target) | Actual Code (`dragon`) | Mismatch |
|---|---|---|---|
| **Frontend → ML** | Frontend calls Node (`:5000`); Node proxies to `:8000` | Frontend polls `:8000/api/bci-state` directly; Node has no ML proxy | **Path & Architecture** |
| **EEG Analysis** | `GET /api/eeg/recordings`, `POST /api/eeg/analyze` (offline CSV) | Not implemented in Node or FastAPI | **Missing Endpoints** |
| **Session Control** | Standard REST (`POST` for mutations) | `GET /api/session/start`, `GET /api/session/stop` | **HTTP Verb** |
| **WS Payload** | `state, confidence, action, difficulty, band_powers, timestamp` | `CourseChat.tsx:366` expects `data.emotion` | **Schema Mismatch** |
| **Health** | `GET /api/health` with `db`, `ml_service`, `gpu_available`, `vram_free_mb` | Node has no `/api/health`; FastAPI returns `{status, version}` only | **Missing Fields** |

---

## 7. Security & Reliability Summary + Recommended Fixes

1. **P0 — Fix FastAPI Inference & Offline Analysis:** Add `POST /eeg/analyze` and `GET /eeg/recordings` for safe, reproducible analysis of existing CSV recordings (returning `experimental: true, diagnostic: false, model_version, signal_quality`), and if live serial streaming is retained, run `RealtimeEngine` in a dedicated background thread started/stopped via `POST` endpoints with `np.float64 → float` casting.
2. **P0 — Align Frontend ↔ Node ↔ ML Contract:** Route all frontend requests through `frontend/Backend/` (`:5000`), remove direct `:8000/api/bci-state` polling from `CourseChat.tsx`, and clearly label experimental EEG insights as non-diagnostic.
3. **P0 — Harden Node Backend:** Remove JWT fallback secret, sanitize 500 responses, add `protect` middleware to WhatsApp routes, and add `axios` timeouts.
4. **P1 — Fix `WS /ws/brain-state` Shared State:** Move `adaptive_engine.update()` out of the per-client WebSocket loop so multiple clients do not double-mutate `difficulty`.
