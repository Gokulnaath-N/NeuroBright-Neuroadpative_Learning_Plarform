# process_data.py

import numpy as np
import pandas as pd
import os
import glob
from scipy.signal import butter, filtfilt, iirnotch
from scipy.signal import welch

print("="*55)
print("  NeuroBright — Data Processing Pipeline")
print("="*55)

RATE        = 500
WINDOW      = 1000   # 2 seconds × 500Hz
STEP        = 250    # 0.5 second step
NOTCH_FREQ  = 50.0
BANDPASS_LO = 1.0
BANDPASS_HI = 45.0

# ── FILTERS ───────────────────────────────────────────
def notch_filter(signal, freq=50.0, fs=500, Q=30):
    b, a = iirnotch(freq, Q, fs)
    return filtfilt(b, a, signal)

def bandpass_filter(signal, low=1.0, high=45.0, fs=500, order=4):
    nyq = fs / 2
    b, a = butter(order, [low/nyq, high/nyq], btype='band')
    return filtfilt(b, a, signal)

def preprocess_channel(ch_data):
    ch = notch_filter(ch_data)
    ch = bandpass_filter(ch)
    return ch

# ── ARTIFACT REJECTION ────────────────────────────────
def is_artifact(window, threshold=150, flatline=0.5):
    if np.max(np.abs(window)) > threshold:
        return True
    if np.std(window) < flatline:
        return True
    return False

# ── WINDOWING ─────────────────────────────────────────
def create_windows(data, label):
    """
    data shape: (n_samples, 3)
    returns X: (n_windows, 3, 1000)
            y: (n_windows,)
    """
    X, y = [], []
    n_samples = data.shape[0]
    rejected  = 0

    for start in range(0, n_samples - WINDOW, STEP):
        window = data[start:start + WINDOW]  # (1000, 3)
        window = window.T                     # (3, 1000)

        # Check each channel for artifacts
        bad = False
        for ch in range(3):
            if is_artifact(window[ch]):
                bad = True
                break

        if bad:
            rejected += 1
            continue

        # Normalize per channel
        for ch in range(3):
            mean = window[ch].mean()
            std  = window[ch].std()
            window[ch] = (window[ch] - mean) / (std + 1e-8)

        X.append(window)
        y.append(label)

    return np.array(X), np.array(y), rejected

# ── LOAD AND PROCESS ALL FILES ────────────────────────
raw_dir = "data/raw"
files   = glob.glob(os.path.join(raw_dir, "neurobright_*.csv"))

print(f"\nFound {len(files)} recording files:")
for f in files:
    print(f"  → {os.path.basename(f)}")

all_X, all_y = [], []
state_map = {
    "baseline": -1,
    "focused":   0,
    "drowsy":    1,
    "stressed":  2
}

for filepath in files:
    filename = os.path.basename(filepath)

    # Identify state from filename
    state = None
    for key in state_map:
        if key in filename:
            state = key
            break

    if state is None or state == "baseline":
        print(f"\n  Skipping: {filename} (baseline not used for training)")
        continue

    label = state_map[state]
    print(f"\nProcessing: {filename} (label={label}, state={state})")

    # Load CSV
    df = pd.read_csv(filepath)
    print(f"  Rows loaded: {len(df)}")

    # Get channel data
    data = df[["ch1_uv", "ch2_uv", "ch3_uv"]].values  # (n, 3)

    # Preprocess each channel
    for ch_idx in range(3):
        data[:, ch_idx] = preprocess_channel(data[:, ch_idx])

    # Create windows
    X, y, rejected = create_windows(data, label)
    print(f"  Windows created : {len(X)}")
    print(f"  Windows rejected: {rejected} (artifacts)")

    all_X.append(X)
    all_y.append(y)

# ── COMBINE ALL DATA ──────────────────────────────────
X_final = np.concatenate(all_X, axis=0)
y_final = np.concatenate(all_y, axis=0)

print(f"\n{'='*55}")
print(f"  DATASET SUMMARY")
print(f"{'='*55}")
print(f"Total windows : {len(X_final)}")
print(f"Shape         : {X_final.shape}  (windows, channels, samples)")
print(f"\nClass distribution:")
for label, name in [(0,"focused"), (1,"drowsy"), (2,"stressed")]:
    count = (y_final == label).sum()
    pct   = count / len(y_final) * 100
    print(f"  {name:<10}: {count:>5} windows ({pct:.1f}%)")

# ── SAVE ──────────────────────────────────────────────
os.makedirs("data/processed", exist_ok=True)
np.save("data/processed/X_windows.npy", X_final)
np.save("data/processed/y_labels.npy",  y_final)

print(f"\n✅ Saved: data/processed/X_windows.npy")
print(f"✅ Saved: data/processed/y_labels.npy")
print(f"\nNext step: python train_model.py")
print("="*55)