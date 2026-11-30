# Agent 01: Senior EEG Pipeline & Data Architect Investigation

**Branch:** `dragon` (`cc693f2`, read-only)  
**Date:** 2026-11-30  
**Scope:** Complete single-channel (`Fp1`, 500 Hz) EEG pipeline & dataset audit (`ml_service/`). Legacy 3-channel `src/` is referenced only for disambiguation.

---

## 1. EEG Pipeline Overview

NeuroBright's active EEG pipeline (`ml_service/`) implements a single-channel (`Fp1`) 500 Hz EEG classification workflow targeting three cognitive states (`focused=0`, `drowsy=1`, `neutral=2`) using a 1-channel `EEGNet` CNN:
- **Offline CLI (`ml_service/app.py`):** Acquisition (`record_focused.py` / `record_session.py`) → Preprocessing (`process_pipeline.py`) → Training (`train.py` / `tune.py`) → CLI Inference (`realtime_engine.py`).
- **Online API (`ml_service/api/main.py`):** Intended to stream predictions over `/ws/brain-state`, but `/api/session/start` never starts the inference loop.

---

## 2. Existing Recording Format (`VERIFIED`)

Inspected all three raw files in `ml_service/data/raw/`:

| Filename | Rows | Columns | Labels (`value_counts`) | NaN / Inf | Min (µV) | Max (µV) | Mean (µV) | Std (µV) |
|---|---|---|---|---|---|---|---|---|
| `focused_20260422_092755.csv` | 600,000 | `['ch1_uv', 'label']` | `{0: 600000}` | 0 / 0 | -1647.99 | 1650.00 | 2.83 | 264.49 |
| `drowsy_20260422_014128.csv` | 600,000 | `['ch1_uv', 'label']` | `{1: 600000}` | 0 / 0 | -1650.00 | 1650.00 | -0.64 | 361.87 |
| `neutral_20260422_100220.csv` | 600,000 | `['ch1_uv', 'label']` | `{2: 600000}` | 0 / 0 | -1647.78 | 1650.00 | -2.18 | 233.11 |

- **Duration:** 600,000 samples / 500 Hz = **1,200 seconds (20 minutes)** per state.
- **Units & ADC Scaling:** `ArduinoReader.adc_to_microvolts()` (`arduino_reader.py:81-84`) computes `((raw / 16383) - 0.5) * 3.3 * 1e6 / 1000`, giving a theoretical range of **±1650.0 µV** (assuming BioAmp gain = 1000, 14-bit ADC). Both `drowsy` and `focused`/`neutral` hit `±1650.00 µV` (ADC rail clipping).
- **Timestamps & Metadata:** Raw CSVs contain **no timestamps**, **no sampling-rate column**, **no subject ID**, and **no session JSON** in `ml_service/data/raw/`. Sampling rate (`500 Hz`) and channel (`Fp1`) are assumed from `ml_service/config/config.yaml`.

---

## 3. Actual Dataset Structure (`VERIFIED`)

- **Raw:** `ml_service/data/raw/*.csv` (3 files, ~13.1 MB each).
- **Processed (`ml_service/data/processed/`):**
  - `X_windows.npy`: shape `(7191, 1, 1000)`, dtype `float64`, `0` NaNs, `0` Infs, `min=-10.751`, `max=10.216`, `mean=0.0000`, `std=1.0000`.
  - `y_labels.npy`: shape `(7191,)`, dtype `int64`, class counts `{0: 2397, 1: 2397, 2: 2397}`.
- **Legacy Root (`data/processed/`):** `X_windows.npy` shape `(2518, 3, 1000)`, `y_labels.npy` `{0: 840, 1: 840, 2: 838}` — 3-channel legacy dataset, incompatible with `ml_service`.

---

## 4. Data-Loading Implementation (`VERIFIED`)

Two incompatible recording producers exist:
1. **`ml_service/record_{focused,drowsy,stressed}.py`:** Writes columns `['ch1_uv', 'label']` (this is what produced the 3 CSVs in `ml_service/data/raw/`).
2. **`ml_service/pipeline/ingestion/record_session.py:107-108`:** Writes columns `self.channel_names + ['label']` → `['Fp1', 'label']`, plus `session_{id}.json`.
3. **Batch Loader (`ml_service/pipeline/preprocessing/process_pipeline.py:50-52`):** Hardcodes `df[['ch1_uv']].values` and `label = df['label'].iloc[0]` (assumes 1 label per entire file; crashes with `KeyError` on `record_session.py` outputs).
4. **PyTorch Dataset (`ml_service/pipeline/training/dataset.py:11-36`):** Loads `X_windows.npy` into `torch.FloatTensor` `(7191, 1, 1000)` and `y_labels.npy` into `torch.LongTensor` `(7191,)`.

---

## 5. Complete EEG Data Lifecycle & Schemas

### 5A. Offline Training Data Lifecycle

```mermaid
flowchart LR
    A["1. Arduino UNO R4<br/>COM5 @ 230400 baud<br/>16B binary packet"] --> B["2. record_*.py<br/>ch1_uv, label<br/>600k rows / file"]
    B --> C["3. Notch + Bandpass<br/>50 Hz + 1-45 Hz<br/>600k x 1"]
    C --> D["4. Sliding Window<br/>1000 samples, step 250<br/>75% overlap"]
    D --> E["5. Z-Score Norm<br/>mean=0, std=1<br/>BUG: runs too early"]
    E --> F["6. Artifact Check<br/>500 uV threshold<br/>BUG: 0% rejected"]
    F --> G["7. random_split 80/20<br/>7191 windows<br/>BUG: temporal leakage"]
    G --> H["8. EEGNet Training<br/>1 x 1000 -> 3 logits<br/>eegnet_best.pth"]

    style E fill:#5c1d1d,stroke:#ff6b6b,color:#fff
    style F fill:#5c1d1d,stroke:#ff6b6b,color:#fff
    style G fill:#5c1d1d,stroke:#ff6b6b,color:#fff
```

### 5B. Real-Time Inference & API Lifecycle

```mermaid
flowchart LR
    R1["ArduinoReader<br/>read_packet()"] --> R2["Buffer<br/>1000 samples (2s)"]
    R2 --> R3["preprocess_window()<br/>Notch -> BP -> Z-Score"]
    R3 --> R4["EEGNet.forward()<br/>(1, 1, 1000) -> 3 probs"]
    R4 --> R5["smooth_predictions()<br/>5-window majority vote"]
    R2 -.->|"BUG: unfiltered"| R6["compute_relative_band_powers()<br/>returns np.float64"]
    R5 --> R7["AdaptiveLearningEngine<br/>10s hysteresis FSM"]
    R7 -.->|"BUG: start_session never<br/>starts inference loop"| R8["FastAPI /ws/brain-state<br/>current_state stays None"]

    style R6 fill:#5c1d1d,stroke:#ff6b6b,color:#fff
    style R8 fill:#5c1d1d,stroke:#ff6b6b,color:#fff
```

### 5C. Stage-by-Stage Input / Output Schema Table

| Stage | File & Function | Input (Type / Shape / Units) | Output (Type / Shape / Units) | Status / Issue |
|---|---|---|---|---|
| **1. Hardware Read** | `arduino_reader.py` → `read_packet()` | 16B serial frame (14-bit ADC `0..16383`) | `np.ndarray` `(1,)` in `µV` (`±1650`) | **PARTIALLY VERIFIED** — checksum byte ignored |
| **2. Raw Recording** | `record_focused/drowsy/stressed.py` | Stream of `(1,)` `µV` packets @ `500 Hz` | CSV `(600000, 2)` `[ch1_uv, label]` | **VERIFIED** — `record_session.py` writes `Fp1` instead |
| **3. CSV Ingestion** | `process_pipeline.py` → `process_file()` | Raw CSV path | `np.ndarray` `(600000, 1)` `float64` (`µV`) | **VERIFIED** — hardcodes `ch1_uv`; no NaN/length check |
| **4. Filtering** | `filters.py` → `notch_filter()`, `bandpass_filter()` | `(N, 1)` `float64` (`µV`, `500 Hz`) | `(N, 1)` `float64` (`µV`, `1–45 Hz`) | **VERIFIED** — works cleanly |
| **5. Windowing** | `windowing.py` → `create_sliding_windows()` | `(600000, 1)` `float64` | `(2397, 1000, 1)` `float64` (75% overlap) | **VERIFIED** — 2s window, 0.5s step |
| **6. Normalization** | `windowing.py` → `normalize_windows()` | `(2397, 1000, 1)` `float64` (`µV`) | `(2397, 1000, 1)` z-scored (`µ=0, σ=1`) | **BUG** — runs *before* artifact rejection |
| **7. Artifact Check** | `artifact_rejection.py` → `reject_artifacts()` | `(7191, 1, 1000)` z-scored `float64` | `(7191, 1, 1000)` `X_windows.npy` | **BUG** — `500 µV` threshold fails on z-scored data (0% rejected) |
| **8. Train/Val Split** | `train.py` → `run_training()` | `EEGDataset` `(7191, 1, 1000)` | Train `(5753)` / Val `(1438)` | **BUG** — `random_split` leaks 75%-overlapping windows |
| **9. Model Forward** | `eegnet.py` → `EEGNet.forward()` | `torch.FloatTensor` `(B, 1, 1000)` | Logits `(B, 3)` (`focused, drowsy, neutral`) | **VERIFIED** |
| **10. CLI Inference** | `realtime_engine.py` → `predict_window()` | Raw window `(1000, 1)` `µV` | `(state_idx, confidence)` + `band_powers` | **BUG** — `band_powers` computed on raw window, `np.float64` |
| **11. FastAPI WS** | `ml_service/api/main.py` → `websocket_endpoint()` | `inference_engine.current_state` | JSON `{state, confidence, action, difficulty, band_powers}` | **BUG** — `/api/session/start` never starts inference loop |

---

## 6. Data Integrity Analysis (`VERIFIED`)

1. **0% Artifact Rejection (Silent Failure):** $(600,000 - 1,000)/250 + 1 = 2,397$ windows per file $\times 3 = 7,191$ total windows in `X_windows.npy`. **Zero** windows were rejected despite `±1650 µV` rail saturation in raw CSVs, because `normalize_windows()` z-scored every window (`std = 1.0`, `max = 10.216`) *before* `reject_artifacts(..., threshold_uv=500.0, flatline_threshold=0.5)`.
2. **Severe Temporal Data Leakage:** `window_samples=1000`, `step_samples=250` creates 75% overlap between consecutive windows. `train.py:108` and `tune.py:33` apply `random_split` *after* windowing, leaking overlapping time segments across train and validation sets.
3. **Training vs. Inference Discrepancy:** `RealtimeEngine.predict_window()` (`realtime_engine.py:117`) calls `compute_relative_band_powers(window, ...)` on the **unfiltered** raw `window` (and `get_current_state()` returns `np.float64` via `v.mean()`).
4. **No Input Validation:** `process_file()` does not check for empty CSVs, missing columns, NaNs/Infs, non-monotonic labels, or `len(signal) < window_samples` (which causes `create_sliding_windows` to compute negative `n_windows`).
5. **Overwriting:** `process_pipeline.py:141-145` and `train.py:182-184` overwrite `X_windows.npy`, `y_labels.npy`, and `eegnet_best.pth` without versioning or metadata.
6. **Raw Preservation:** Raw CSVs in `ml_service/data/raw/` are read-only during preprocessing and remain intact.

---

## 7. Dependency Map

- `config_loader.py` → `ml_service/config/config.yaml`
- `arduino_reader.py` → `pyserial`, `numpy`, `struct`
- `process_pipeline.py` → `filters.py`, `windowing.py`, `artifact_rejection.py`, `pandas`, `numpy`
- `train.py` / `tune.py` → `dataset.py`, `eegnet.py`, `torch`, `optuna`, `sklearn.metrics`
- `realtime_engine.py` → `arduino_reader.py`, `filters.py`, `band_powers.py`, `eegnet.py`
- `api/main.py` → `realtime_engine.py`, `learning_engine.py`, `websocket_manager.py`, `schemas.py`
- **Unused / Orphaned:** `features/hjorth_params.py`, `features/spectral_entropy.py`, `features/feature_extractor.py`, and `pipeline/evaluation/__init__.py` (empty).

---

## 8. Verified Implementation Status

| Module / File | Status | Notes |
|---|---|---|
| `arduino_reader.py` | **PARTIALLY VERIFIED** | Binary protocol implemented; checksum ignored; hardware not connected |
| `record_focused/drowsy/stressed.py` | **VERIFIED** | Produced the 3 raw CSVs (`ch1_uv,label`) |
| `record_session.py` | **VERIFIED (Disconnected)** | Writes `Fp1,label`, incompatible with `process_pipeline.py` |
| `filters.py`, `windowing.py`, `band_powers.py` | **VERIFIED** | Core DSP primitives work (`scipy.signal`) |
| `process_pipeline.py`, `artifact_rejection.py` | **VERIFIED (Broken Order)** | Normalizes before artifact rejection → 0% rejection |
| `train.py`, `tune.py`, `eegnet.py`, `dataset.py` | **VERIFIED (Leakage Bug)** | `random_split` leaks 75%-overlapping windows; `braindecode` not used by `EEGNet` |
| `realtime_engine.py` | **VERIFIED (Minor Bugs)** | Works in CLI; computes band powers on raw window & returns `np.float64` |
| `api/main.py` | **VERIFIED (Broken)** | Never starts `RealtimeEngine` loop; `/api/history` is stub |
| `learning_engine.py` | **VERIFIED (Config Mismatch)** | Handles `'stressed'` while `config.yaml` uses `'neutral'` |

---

## 9. Technical Issues Summary & Recommended Improvements

1. **Fix Preprocessing Order (`P0`):** Run `reject_artifacts()` on filtered µV windows *before* `normalize_windows()`, and add NaN/Inf/length/column validation.
2. **Eliminate Temporal Leakage (`P0`):** Split each continuous recording into contiguous train/val/test time blocks (with a guard gap $\ge 1000$ samples) *before* creating sliding windows; report macro-F1 and confusion matrix on the truly held-out block.
3. **Standardize Schema & Metadata (`P1`):** Support both `ch1_uv` and `Fp1` column names cleanly; save `eegnet_best.meta.json` (model version, split strategy, artifact rejection rate, metrics).
4. **Fix Inference & API (`P0`):** Compute `band_powers` on the filtered window, cast to Python `float`, and run `RealtimeEngine` on demand for offline `.csv` analysis (`/eeg/analyze`) with explicit `experimental: true, diagnostic: false` flags.
5. **Align Labels (`P1`):** Reconcile `neutral` vs `stressed` across `config.yaml`, `record_session.py`, and `learning_engine.py`.
6. **Add `pytest` Suite (`P1`):** Test malformed CSVs, NaN/Inf rejection, flatline/rail-saturation rejection, contiguous split non-overlap, and `EEGNet` `(1, 1, 1000)` inference.
