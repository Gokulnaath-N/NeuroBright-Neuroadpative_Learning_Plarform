# Agent 02: Principal EEG Signal Processing & Feature Engineering Investigation

**Branch:** `dragon` (`cc693f2`, read-only)  
**Date:** 2026-11-30  
**Scope:** Complete DSP, filtering, artifact rejection, segmentation, PSD/FFT, feature engineering, and train/inference consistency audit of `ml_service/`.

---

## 1. Signal-Processing Architecture

All active 1-channel (`Fp1`, `500 Hz`) DSP lives in `ml_service/pipeline/`:
- **Filtering & Normalization:** `ml_service/pipeline/preprocessing/filters.py`
- **Windowing:** `ml_service/pipeline/preprocessing/windowing.py`
- **Artifact Rejection:** `ml_service/pipeline/preprocessing/artifact_rejection.py`
- **Batch Pipeline:** `ml_service/pipeline/preprocessing/process_pipeline.py`
- **Frequency & Time-Domain Features:** `ml_service/pipeline/features/{band_powers.py, hjorth_params.py, spectral_entropy.py, feature_extractor.py}`
- **Online Inference Preprocessing:** `ml_service/pipeline/inference/realtime_engine.py`
- **Configuration:** `ml_service/config/config.yaml`

---

## 2. Filtering Implementation (`VERIFIED`)

| Filter | File & Function | Design & Parameters | Config Source | Causal vs Zero-Phase |
|---|---|---|---|---|
| **Notch** | `filters.py:7-20` `notch_filter()` | `scipy.signal.iirnotch(freq=50.0, Q=30, fs=500)` → 2nd-order IIR | `signal.notch_freq`, `signal.notch_quality`, `hardware.sample_rate` | **Zero-phase** via `scipy.signal.filtfilt` (effective order 4) |
| **Bandpass** | `filters.py:23-39` `bandpass_filter()` | `scipy.signal.butter(N=4, [1.0/250, 45.0/250], btype='band')` → 4th-order Butterworth | `signal.bandpass_low`, `signal.bandpass_high`, `signal.filter_order` | **Zero-phase** via `filtfilt` (effective order 8, squared magnitude response) |
| **High-pass / Low-pass** | — | Not implemented separately; combined into `1.0–45.0 Hz` bandpass | — | — |

### Technical Observations
1. **Training vs. Inference Filtering Boundary:**
   - **Training (`process_pipeline.py:57-70`):** Filters the **entire 600,000-sample recording** at once, then windows into 1,000-sample segments.
   - **Inference (`realtime_engine.py:70-83`):** Filters **each 1,000-sample (2-second) window independently** using `filtfilt` (`padlen` default $= 3 \times \max(len(a), len(b)) \approx 27$ samples). This introduces **window-edge transient differences** near `t=0s` and `t=2s` compared to continuous filtering in training, especially at `1.0 Hz` (2 cycles per 2s window).
2. **Double-Filtering Check:** `process_pipeline.py` filters raw CSVs once; `RealtimeEngine.preprocess_window()` filters raw serial packets once. No accidental double-filtering occurs.
3. **Configurable:** All filter parameters are read from `config.yaml`, though `n_channels=1` squeezes `(N, 1)` inside `filters.py:12-15,31-34` and reshapes back.

---

## 3. Artifact-Rejection Implementation (`VERIFIED` — Bypassed in Batch Pipeline)

Implemented in `ml_service/pipeline/preprocessing/artifact_rejection.py:10-37` (`reject_artifacts`) and `filters.py:54-75` (`is_artifact`):

$$\text{is\_artifact}(w) = \left(\max |w| > \theta_{\text{amp}}\right) \;\lor\; \left(\exists c:\; \text{std}(w_c) < \theta_{\text{flat}}\right)$$

- Configured thresholds (`config.yaml:18-19`): $\theta_{\text{amp}} = 500.0\;\mu\text{V}$, $\theta_{\text{flat}} = 0.5$.
- **What it checks:** Only peak absolute amplitude and per-channel minimum standard deviation.
- **What it does NOT check:** Non-finite values (`NaN`/`Inf` — `np.max` returns `NaN`, and `NaN > 500.0` evaluates to `False`, so **NaN windows silently pass!**), abrupt step discontinuities (slew rate), or ADC rail saturation (`±1650 µV` would be caught only if checked *before* normalization).

### Mathematical & Empirical Proof of Bypass Bug
In `process_pipeline.py:75-125`:
1. `windows = create_sliding_windows(signal, 1000, 250)` → `(2397, 1000, 1)` in `µV`.
2. `windows = normalize_windows(windows)` → z-scores every window to $\mu = 0, \sigma = 1$.
3. `reject_artifacts(X, y, 500.0, 0.5)` runs **after** z-score normalization.

**Read-only verification executed on `ml_service/data/raw/focused_20260422_092755.csv`:**
- Total windows: **2,397**
- `is_artifact` **before** normalization: **242 windows rejected (10.10%)**
- `is_artifact` **after** normalization: **0 windows rejected (0.00%)**
- Confirmed in `ml_service/data/processed/X_windows.npy`: `7,191` windows ($2,397 \times 3$), **0% rejected**.

---

## 4. Segmentation and Windowing (`VERIFIED`)

Implemented in `ml_service/pipeline/preprocessing/windowing.py:7-29` (`create_sliding_windows`):

- **Configured Values (`config.yaml:21-25`):** $f_s = 500\text{ Hz}$, $T_w = 2.0\text{ s} \Rightarrow N_w = 1000\text{ samples}$; step $T_s = 0.5\text{ s} \Rightarrow N_s = 250\text{ samples}$.
- **Overlap Calculation:**
  $$\text{Overlap} = 1 - \frac{N_s}{N_w} = 1 - \frac{250}{1000} = 75.0\%$$
- **Window Count Formula (`windowing.py:20`):**
  $$N_{\text{win}} = \left\lfloor \frac{N_{\text{samples}} - N_w}{N_s} \right\rfloor + 1 = \frac{600,000 - 1,000}{250} + 1 = 2,397$$
- **Incomplete Final Window:** Truncated/dropped (integer floor division).
- **Boundary Bug:** If `n_samples < window_size`, `n_windows` becomes $\le 0$, raising `ValueError` in `np.zeros((n_windows, ...))`.
- **Label Propagation:** `process_pipeline.py:51,87` reads `df['label'].iloc[0]` and assigns that single label to all windows in the file.
- **Leakage:** Segmentation runs **before** `random_split` (`train.py:108`), leaking 75%-overlapping windows across train/val.

---

## 5. FFT and PSD Analysis (`VERIFIED`)

Implemented in `ml_service/pipeline/features/band_powers.py:7-64` (`compute_band_powers`, `compute_relative_band_powers`):
- **Method:** Welch's averaged periodogram (`scipy.signal.welch(ch_signal, fs=500, nperseg=min(256, len(ch_signal)))`) — Hann window (SciPy default), 50% segment overlap (`noverlap=128`), `nfft=256`.
- **Frequency Resolution (Verified):**
  $$\Delta f = \frac{f_s}{N_{\text{fft}}} = \frac{500}{256} = 1.953125\text{ Hz} \quad (129\text{ bins from } 0\text{ to } 250\text{ Hz})$$
- **Band Boundaries (`config.yaml:27-32`) & Bin Capture:**
  - `delta: [1, 4]` → captures only **2 bins** (`[1.953125, 3.90625]` Hz)! `np.trapz` over 2 bins underestimates delta power near 1–2 Hz.
  - `theta: [4, 8]`, `alpha: [8, 12]`, `beta: [13, 30]`, `gamma: [30, 45]` (note: `12–13 Hz` gap between alpha and beta).
  - DC (`0 Hz`) is excluded (`freqs >= 1`); Nyquist (`250 Hz`) is excluded (`freqs <= 45`).
- **Relative Power Bug (`band_powers.py:57`):** `total_power = sum(np.sum(powers) for powers in band_powers.values())` normalizes by the sum of the 5 configured bands `[1–45 Hz]` rather than total spectrum `[0–250 Hz]`, and `np.trapz` is deprecated in NumPy 2.x.

---

## 6. Feature Extraction & Normalization (`VERIFIED`)

- **Used by `EEGNet`:** **Raw normalized time-series only** — `(B, 1, 1000)` z-scored per window (`normalize_window`, `filters.py:42-51`: $(x - \mu) / \sigma$ when $\sigma > 0$, else $x - \mu$). `EEGNet` does **not** consume band powers, Hjorth parameters, or spectral entropy.
- **Used for Reporting/WebSocket only:** `compute_relative_band_powers()` in `RealtimeEngine.predict_window()` (`realtime_engine.py:117`) — **bug:** receives the **unfiltered** raw `window` instead of the filtered window, and `get_current_state()` (`line 158`) returns `np.float64` instead of Python `float`.
- **Unused Modules:** `hjorth_params.py`, `spectral_entropy.py`, and `feature_extractor.py` are not called anywhere in training, inference, or the API.

---

## 7. Training vs. Inference Consistency (`VERIFIED`)

| Aspect | Batch Training (`process_pipeline.py`) | CLI Inference (`realtime_engine.py`) | Match? |
|---|---|---|---|
| **Notch + Bandpass** | Applied on full 20-min signal | Applied per 2s (1000-sample) window | **Partial** (edge-transient mismatch) |
| **Artifact Rejection** | Runs *after* z-score (0% rejected) | **Not called at all** during inference | **Mismatch** |
| **Normalization** | Per-window z-score | Per-window z-score | **Match** |
| **Tensor Shape** | `(B, 1, 1000)` `FloatTensor` | `(1, 1, 1000)` `FloatTensor` | **Match** |
| **Band Powers** | Not computed | Computed on **unfiltered** raw window | **Bug** |

---

## 8. Confirmed Issues & Recommended Corrections

1. **Move `reject_artifacts()` before `normalize_windows()`** in `process_pipeline.py` and reject `NaN`/`Inf` in `is_artifact()` (`P0`).
2. **Split contiguous time blocks before `create_sliding_windows()`** in `train.py`/`tune.py` to eliminate 75%-overlap leakage (`P0`).
3. **Compute `band_powers` on the filtered window** in `RealtimeEngine.predict_window()`, cast to `float()`, and expose signal-quality/artifact flags during inference (`P0`).
4. **Increase Welch `nperseg` to `500` or `1000`** ($\Delta f = 1.0\text{ or }0.5\text{ Hz}$) for accurate `delta [1, 4]` Hz integration (`P1`).
5. **Add `n_samples < window_size` guard** in `create_sliding_windows()` and support `Fp1` / `ch1_uv` column detection in `process_file()` (`P1`).
6. **Files requiring attention:** `ml_service/pipeline/preprocessing/{process_pipeline.py, filters.py, windowing.py}`, `ml_service/pipeline/features/band_powers.py`, `ml_service/pipeline/training/{train.py, tune.py}`, `ml_service/pipeline/inference/realtime_engine.py`.
