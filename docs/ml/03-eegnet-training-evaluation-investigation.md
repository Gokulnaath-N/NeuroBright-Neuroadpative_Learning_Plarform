# Agent 03: Senior Deep Learning & EEGNet Model Architect Investigation

**Branch:** `dragon` (`cc693f2`, read-only)  
**Date:** 2026-11-30  
**Scope:** Complete deep-learning, dataset-splitting, training, evaluation, and artifact-compatibility audit of `ml_service/pipeline/training/`.

---

## 1. Model Architecture Overview (`VERIFIED`)

- **Framework:** PyTorch (`torch.nn.Module`).
- **Active Model Class:** `EEGNet` in `ml_service/pipeline/training/eegnet.py:7-99` (legacy incompatible 3-channel `EEGNet` exists in `src/models/eegnet.py:12-115`). Note: `braindecode` is listed in `requirements.txt` (`0.8.1`), but is **not** used by `ml_service/pipeline/training/eegnet.py`.
- **Is it canonical EEGNet?** It is a **custom EEGNet-inspired CNN**, not canonical Lawhern et al. (2018) EEGNet:
  1. **No `max_norm` constraints** on the spatial depthwise convolution (`max_norm=1`) or classifier (`max_norm=0.25`).
  2. **2-layer MLP head** (`Linear(1984, 64) → ReLU → Dropout → Linear(64, 3)`) instead of a single linear classifier, increasing parameters to **133,731** (mostly in `classifier.0.weight`: `64 × 1984 = 126,976` params, i.e., **94.9%** of all weights).
  3. **Even-sized kernels** `(1, 64)` with `padding=(0, 32)` and `(1, 16)` with `padding=(0, 8)` expand the temporal dimension by `+1` (`1000 → 1001`, `250 → 251`).
  4. **Single-channel spatial conv:** With `n_channels=1`, the `(1, 1)` depthwise conv acts purely as a per-filter scalar multiplier rather than cross-electrode spatial filtering.

---

## 2. Layer-by-Layer Explanation & Tensor Shapes (`VERIFIED`)

Verified by executing a forward pass with `ml_service/config/config.yaml` (`n_classes=3, n_channels=1, n_samples=1000, F1=16, D=4, F2=64, dropout=0.2765`):

| Stage / Layer | PyTorch Module | Config / Kernel | Output Shape (`B=batch`) |
|---|---|---|---|
| **Input** | — | — | `(B, 1, 1000)` |
| **Unsqueeze** | `x.unsqueeze(1)` | Adds spatial-conv channel dim | `(B, 1, 1, 1000)` |
| `block1[0]` | `Conv2d(1, 16, (1, 64), pad=(0, 32), bias=False)` | Temporal filter | `(B, 16, 1, 1001)` |
| `block1[1]` | `BatchNorm2d(16)` | Channel norm | `(B, 16, 1, 1001)` |
| `block1[2]` | `Conv2d(16, 64, (1, 1), groups=16, bias=False)` | Depthwise (`D=4`) | `(B, 64, 1, 1001)` |
| `block1[3..4]` | `BatchNorm2d(64)` → `ELU()` | Norm + activation | `(B, 64, 1, 1001)` |
| `block1[5..6]` | `AvgPool2d((1, 4))` → `Dropout(0.2765)` | Temporal pooling | `(B, 64, 1, 250)` |
| `block2[0]` | `Conv2d(64, 64, (1, 16), pad=(0, 8), groups=64, bias=False)` | Depthwise temporal | `(B, 64, 1, 251)` |
| `block2[1]` | `Conv2d(64, 64, (1, 1), bias=False)` | Pointwise (`F2=64`) | `(B, 64, 1, 251)` |
| `block2[2..3]` | `BatchNorm2d(64)` → `ELU()` | Norm + activation | `(B, 64, 1, 251)` |
| `block2[4..5]` | `AvgPool2d((1, 8))` → `Dropout(0.2765)` | Temporal pooling | `(B, 64, 1, 31)` |
| **Flatten** | `x.view(B, -1)` | `64 × 1 × 31 = 1984` | `(B, 1984)` |
| `classifier[0..2]` | `Linear(1984, 64)` → `ReLU()` → `Dropout(0.2765)` | Hidden MLP | `(B, 64)` |
| `classifier[3]` | `Linear(64, 3)` | Class logits | `(B, 3)` |

- **Total Trainable Parameters:** `133,731`.
- **Loss Function (`train.py:144`):** `nn.CrossEntropyLoss()` (unweighted; balanced dataset).

---

## 3. Dataset Construction & Data Splitting Strategy (`VERIFIED`)

- **Loader (`dataset.py:8-36`):** `EEGDataset` loads `X_windows.npy` (`(7191, 1, 1000)`) as `FloatTensor` and `y_labels.npy` (`(7191,)`, `{0: 2397, 1: 2397, 2: 2397}`) as `LongTensor`.
- **Dataloaders (`train.py:116-125`):** `batch_size=64`, `shuffle=True` (train), `shuffle=False` (val).
- **Splitting (`train.py:106-111`, `tune.py:31-33,94-99`):** Uses `torch.utils.data.random_split` (`80/20` → `5,753` train / `1,438` val).

### Data Leakage Assessment (`VERIFIED`)
Because `create_sliding_windows(1000, 250)` creates **75% overlap** between adjacent windows, `random_split` places overlapping windows from the same 2-second EEG segment into both train and validation sets.
- **Data Scope Reality:** The dataset consists of **3 single-session recordings** (1 per class: `focused`, `drowsy`, `neutral`, 20 min each), with no multi-subject or multi-session metadata.
- **Recommended Split Strategy:** Split each continuous 20-minute recording into **contiguous chronological blocks** (e.g., first 70% train, middle 10% purged gap or val, final 20% held-out test, with a **≥ 1,000-sample / 2-second guard gap** between splits) **before** sliding-window segmentation.

---

## 4. Training Pipeline & Reproducibility (`VERIFIED`)

| Parameter | `train.py` | `tune.py` (Optuna) |
|---|---|---|
| **Optimizer** | `Adam(lr=0.009923, weight_decay=0.000069)` | `Adam(lr=trial_lr)` (no weight decay) |
| **Scheduler** | `CosineAnnealingLR(T_max=194)` | None during search; `CosineAnnealingLR` on retrain |
| **Early Stopping** | `EarlyStopping(patience=50, min_delta=0.001)` on `val_loss` | MedianPruner during search; none on retrain |
| **Checkpoint Criterion** | Saves `eegnet_best.pth` on highest `val_acc` (while early-stopping on `val_loss`) | Saves `eegnet_tuned.pth` on highest `val_acc` |
| **Seeding** | `torch.Generator().manual_seed(42)` for `random_split` only; **no** `torch.manual_seed`, `np.random.seed`, or `cudnn.deterministic` | **Unseeded** `random_split` inside `objective()` |
| **Device & Gradients** | `cuda` if available else `cpu`; no gradient clipping | Same |

**Reproducibility Verdict:** **Partially Reproducible only** — model weight initialization and DataLoader shuffling are unseeded, and `tune.py` trials are unseeded.

---

## 5. Evaluation Methodology & Verified Performance Evidence (`VERIFIED`)

- **Metrics Computed (`train.py:211-217`):** Validation accuracy per epoch + `sklearn.metrics.classification_report` and `confusion_matrix` on `val_loader` at the end. **No dedicated held-out test set**, **no ROC-AUC**, **no cross-validation**, and **no confidence intervals** exist.
- **Logging Bug:** `train.py:214,217` uses `print()` instead of `logger.info()`, so the classification report and confusion matrix were **never saved** to `ml_service/logs/neurobright.log`.
- **Recorded Metrics in `ml_service/logs/neurobright.log` (from 2026-04-22):**
  - `train.py` (`line 582`): `Best validation accuracy: 0.6766` (early stopped epoch 126).
  - `tune.py` (`line 1774`): `Best tuned accuracy: 0.6864`.
- **Reliability Caveat:** Both numbers (`67.66%`, `68.64%`) were measured on the **leaked 80/20 `random_split`** over **unfiltered/artifact-contaminated** (`0%` rejected) windows from a single recording per class. They **cannot** be treated as valid generalization accuracy. All EEG outputs are strictly **experimental and non-diagnostic**.

---

## 6. Model Artifacts & Loading Compatibility (`VERIFIED`)

Inspected `ml_service/models/saved/` with `torch.load(..., map_location='cpu')`:
- **`eegnet_best.pth`:** Raw `OrderedDict` (23 weight/BN tensors only — **no** `config`, `epoch`, `metrics`, `label_mapping`, or `model_version`). **Loads cleanly** into `EEGNet` instantiated from `ml_service/config/config.yaml`.
- **`eegnet_tuned.pth`:** Raw `OrderedDict` trained with Optuna-selected `F1=32, D=6, F2=192` (`classifier.0.weight: (64, 5952)`). **FAILS TO LOAD** (`RuntimeError: size mismatch`) with `ml_service/config/config.yaml` (`F1=16, D=4, F2=64`) because `tune.py` does not persist model hyperparameters in the checkpoint or update `config.yaml`.
- **`RealtimeEngine` (`realtime_engine.py:34,48`):** Hardcodes `eegnet_best.pth` and assumes `config.yaml` matches it.

---

## 7. Technical Risks & Recommended Improvements

1. **Contiguous Chronological Split Before Windowing (`P0`):** Eliminate 75%-overlap leakage in `train.py` and `tune.py` (`ml_service/pipeline/training/{train.py, tune.py}`).
2. **Self-Describing Checkpoints + `.meta.json` (`P1`):** Save `{'state_dict', 'model_config', 'class_names', 'preprocessing_version', 'metrics'}` (or sidecar `.meta.json`) so `eegnet_tuned.pth` and `eegnet_best.pth` always load safely and expose `model_version`.
3. **Full Seed Determinism & Proper Metric Logging (`P1`):** Seed `torch`, `numpy`, `random`, and `DataLoader` generator; log per-class precision/recall/F1, macro-F1, and confusion matrix via `logger.info()`.
4. **Canonicalize / Regularize `EEGNet` (`P2`):** After establishing a clean leakage-free baseline with the existing architecture, evaluate removing the oversized `1984→64` MLP bottleneck (which accounts for 95% of parameters on 3 recordings) against a single linear head with `max_norm` constraints.
