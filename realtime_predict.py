# realtime_predict.py

import serial
import time
import numpy as np
import torch
import torch.nn as nn
import collections
from scipy.signal import butter, filtfilt, iirnotch

# ── CONFIG ────────────────────────────────────────────
PORT       = "COM5"
BAUD       = 230400
RATE       = 500
WINDOW     = 1000       # 2 seconds
STEP       = 250        # 0.5 second step
SYNC1      = 0xC7
SYNC2      = 0x7C
END        = 0x01
PKT_LEN    = 16
ADC_MAX    = 16383
DEVICE     = torch.device("cuda" if torch.cuda.is_available() else "cpu")
STATES     = {0: "🟢 FOCUSED", 1: "🟡 DROWSY", 2: "🔴 STRESSED"}
ACTIONS    = {
    0: "Increasing difficulty — you are in the zone!",
    1: "Triggering break — rest your mind",
    2: "Simplifying content — reducing cognitive load"
}

# ── EEGNET ────────────────────────────────────────────
class EEGNet(nn.Module):
    def __init__(self, n_classes=3, n_channels=3, n_samples=1000,
                 F1=16, D=4, F2=64, dropout=0.2765):
        super().__init__()
        self.block1 = nn.Sequential(
            nn.Conv2d(1, F1, (1, 125), padding=(0, 62), bias=False),
            nn.BatchNorm2d(F1),
            nn.Conv2d(F1, F1*D, (n_channels, 1), groups=F1, bias=False),
            nn.BatchNorm2d(F1*D),
            nn.ELU(),
            nn.AvgPool2d((1, 4)),
            nn.Dropout(dropout)
        )
        self.block2 = nn.Sequential(
            nn.Conv2d(F1*D, F1*D, (1, 31), padding=(0, 15),
                      groups=F1*D, bias=False),
            nn.Conv2d(F1*D, F2, (1, 1), bias=False),
            nn.BatchNorm2d(F2),
            nn.ELU(),
            nn.AvgPool2d((1, 8)),
            nn.Dropout(dropout)
        )
        dummy = torch.zeros(1, 1, n_channels, n_samples)
        dummy = self.block1(dummy)
        dummy = self.block2(dummy)
        flat  = dummy.view(1, -1).shape[1]
        self.classifier = nn.Sequential(
            nn.Linear(flat, 64),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(64, n_classes)
        )

    def forward(self, x):
        x = x.unsqueeze(1)
        x = self.block1(x)
        x = self.block2(x)
        x = x.view(x.size(0), -1)
        return self.classifier(x)

# ── FILTERS ───────────────────────────────────────────
def notch(sig, freq=50, fs=500, Q=30):
    b, a = iirnotch(freq, Q, fs)
    return filtfilt(b, a, sig)

def bandpass(sig, lo=1, hi=45, fs=500, order=4):
    nyq = fs / 2
    b, a = butter(order, [lo/nyq, hi/nyq], btype='band')
    return filtfilt(b, a, sig)

def preprocess(window):
    """window shape: (3, 1000)"""
    out = np.zeros_like(window)
    for ch in range(3):
        sig      = notch(window[ch])
        sig      = bandpass(sig)
        sig      = (sig - sig.mean()) / (sig.std() + 1e-8)
        out[ch]  = sig
    return out

# ── PACKET READER ─────────────────────────────────────
def adc_to_uv(raw):
    return ((raw / ADC_MAX) - 0.5) * 3.3 * 1_000_000 / 1000

def read_packet(ser):
    for _ in range(200):
        try:
            b = ser.read(1)
            if b and b[0] == SYNC1:
                b2 = ser.read(1)
                if b2 and b2[0] == SYNC2:
                    rest = ser.read(PKT_LEN - 2)
                    if len(rest) == PKT_LEN-2 and rest[-1] == END:
                        ch = []
                        for i in range(3):
                            hi  = rest[1 + i*2]
                            lo  = rest[2 + i*2]
                            ch.append(adc_to_uv((hi << 8) | lo))
                        return ch
        except Exception:
            return None
    return None

# ── ADAPTIVE ENGINE ───────────────────────────────────
class AdaptiveEngine:
    def __init__(self):
        self.difficulty    = 5
        self.recent_states = collections.deque(maxlen=5)

    def update(self, state):
        self.recent_states.append(state)

        # Only act if same state for 3+ predictions in a row
        if len(self.recent_states) < 3:
            return

        counts  = collections.Counter(self.recent_states)
        dominant, count = counts.most_common(1)[0]

        if count < 3:
            return

        if dominant == 0:    # focused
            self.difficulty = min(10, self.difficulty + 0.5)
        elif dominant == 2:  # stressed
            self.difficulty = max(1, self.difficulty - 1)

        return dominant

# ── MAIN LOOP ─────────────────────────────────────────
print("="*55)
print("  NeuroBright — Real-Time Brain State Detection")
print(f"  Device: {DEVICE}")
print("="*55)

# Load model
print("\nLoading trained model...")
model = EEGNet().to(DEVICE)
model.load_state_dict(
    torch.load("models/saved/eegnet_tuned.pth",
               map_location=DEVICE,
               weights_only=True)
)
model.eval()
print("✅ Model loaded (83.5% accuracy)")

# Connect hardware
print(f"\nConnecting to Arduino on {PORT}...")
ser = serial.Serial(PORT, BAUD, timeout=3)
time.sleep(1)
ser.write(b"WHORU\n")
time.sleep(0.3)
reply = ser.readline().decode(errors='ignore').strip()

if "UNO-R4" not in reply:
    print("❌ Arduino not found — check USB connection")
    ser.close()
    exit()

print("✅ Arduino connected")
ser.write(b"START\n")
time.sleep(0.3)

# Ring buffer
ring_buffer = collections.deque(maxlen=WINDOW)
engine      = AdaptiveEngine()
sample_count = 0

print("\n" + "="*55)
print("  LIVE PREDICTIONS — Ctrl+C to stop")
print("="*55)
print(f"\n{'State':<20} {'Confidence':<15} {'Difficulty':<12} Action")
print("-"*75)

try:
    while True:
        pkt = read_packet(ser)
        if pkt is None:
            continue

        ring_buffer.append(pkt)
        sample_count += 1

        # Predict every STEP samples (every 0.5 seconds)
        if sample_count % STEP == 0 and len(ring_buffer) == WINDOW:
            window = np.array(ring_buffer).T   # (3, 1000)
            window = preprocess(window)

            x   = torch.FloatTensor(window).unsqueeze(0).to(DEVICE)
            with torch.no_grad():
                out   = model(x)
                proba = torch.softmax(out, dim=1)[0].cpu().numpy()

            state      = int(proba.argmax())
            confidence = float(proba.max())

            # Only show if confidence is reasonable
            if confidence > 0.45:
                engine.update(state)
                action = ACTIONS[state]
                print(
                    f"{STATES[state]:<20} "
                    f"{confidence*100:.1f}%{'':<9} "
                    f"{engine.difficulty:<12.1f} "
                    f"{action}"
                )

except KeyboardInterrupt:
    print("\n\nStopping...")
finally:
    ser.write(b"STOP\n")
    ser.close()
    print("Hardware disconnected")
    print("\n✅ Session complete")