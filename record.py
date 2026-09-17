# record.py — direct recording without collector.py issues

import serial
import time
import numpy as np
import csv
import os
from datetime import datetime

# ── CONFIG ──
PORT      = "COM5"
BAUD      = 230400
RATE      = 500
SYNC1     = 0xC7
SYNC2     = 0x7C
END       = 0x01
PKT_LEN   = 16
ADC_MAX   = 16383

def adc_to_uv(raw):
    return ((raw / ADC_MAX) - 0.5) * 3.3 * 1_000_000 / 1000

def read_packet(ser):
    for _ in range(200):
        b = ser.read(1)
        if b and b[0] == SYNC1:
            b2 = ser.read(1)
            if b2 and b2[0] == SYNC2:
                rest = ser.read(PKT_LEN - 2)
                if len(rest) == PKT_LEN - 2 and rest[-1] == END:
                    channels = []
                    for ch in range(3):
                        hi  = rest[1 + ch * 2]
                        lo  = rest[2 + ch * 2]
                        raw = (hi << 8) | lo
                        channels.append(adc_to_uv(raw))
                    return channels
    return None

def record_state(ser, label_name, label_num, duration_seconds):
    print(f"\n{'='*55}")
    print(f"  STATE: {label_name.upper()}")
    print(f"  Duration: {duration_seconds} seconds")
    print(f"{'='*55}")
    
    # Instructions
    if label_name == "baseline":
        print("  → Sit still, blank mind, look at wall")
        print("  → Breathe normally, do not move")
    elif label_name == "focused":
        print("  → Solve math problems in your head")
        print("  → 847×23, count back from 500 by 7")
        print("  → Stay genuinely mentally engaged")
    elif label_name == "drowsy":
        print("  → Eyes half closed")
        print("  → Breathe: IN 4sec, HOLD 2sec, OUT 6sec")
        print("  → Let mind wander, feel heavy and slow")
    elif label_name == "stressed":
        print("  → Open typeracer.com and race NOW")
        print("  → Timer is running, feel the pressure")
        print("  → Go as fast as possible, feel urgency")
    
    # Countdown
    print(f"\nStarting in...")
    for i in range(3, 0, -1):
        print(f"  {i}...")
        time.sleep(1)
    print("  GO!\n")
    
    # Record
    samples  = []
    start    = time.time()
    last_log = time.time()
    
    while time.time() - start < duration_seconds:
        pkt = read_packet(ser)
        if pkt:
            samples.append(pkt)
        
        # Progress every 30 seconds
        elapsed = time.time() - start
        if time.time() - last_log >= 30:
            remaining = duration_seconds - elapsed
            print(f"  ⏱  {elapsed:.0f}s done — "
                  f"{remaining:.0f}s remaining — "
                  f"{len(samples)} samples collected")
            last_log = time.time()
    
    print(f"\n  ✅ Recording complete — {len(samples)} samples")
    
    # Save to CSV
    os.makedirs("data/raw", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename  = f"data/raw/neurobright_{label_name}_{timestamp}.csv"
    
    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["ch1_uv", "ch2_uv", "ch3_uv", "label"])
        for s in samples:
            writer.writerow([s[0], s[1], s[2], label_num])
    
    print(f"  💾 Saved: {filename}")
    return filename

# ── MAIN ──
print("="*55)
print("   NeuroBright — Brain Recording Session")
print("="*55)

ser = serial.Serial(PORT, BAUD, timeout=3)
time.sleep(1)
ser.write(b"WHORU\n")
time.sleep(0.3)
reply = ser.readline().decode(errors='ignore').strip()

if "UNO-R4" not in reply:
    print("❌ Arduino not responding — check connection")
    ser.close()
    exit()

print(f"✅ Arduino connected on {PORT}")
ser.write(b"START\n")
time.sleep(0.3)

saved_files = []

try:
    # ── BASELINE ──────────────────────────────────
    input("\nPress ENTER when you are sitting still "
          "and ready for BASELINE recording...")
    f = record_state(ser, "baseline", -1, 120)
    saved_files.append(f)

    # ── FOCUSED ───────────────────────────────────
    print("\n" + "="*55)
    print("  BREAK — 3 minutes")
    print("  → Stay seated, relax your eyes")
    print("  → Prepare to do mental math")
    print("="*55)
    input("\nPress ENTER when ready for FOCUSED recording...")
    f = record_state(ser, "focused", 0, 420)
    saved_files.append(f)

    # ── DROWSY ────────────────────────────────────
    print("\n" + "="*55)
    print("  BREAK — 5 minutes")
    print("  → Stand up, walk around")
    print("  → Drink water")
    print("  → Come back and get into drowsy state")
    print("  → Dim screen, breathe slowly")
    print("="*55)
    input("\nPress ENTER when you feel drowsy and ready...")
    f = record_state(ser, "drowsy", 1, 420)
    saved_files.append(f)

    # ── STRESSED ──────────────────────────────────
    print("\n" + "="*55)
    print("  BREAK — 5 minutes")
    print("  → Stand up, move around")
    print("  → Open typeracer.com in browser NOW")
    print("  → Build up pressure mindset")
    print("="*55)
    input("\nPress ENTER when you feel pressure and ready...")
    f = record_state(ser, "stressed", 2, 420)
    saved_files.append(f)

finally:
    ser.write(b"STOP\n")
    ser.close()

# ── SUMMARY ───────────────────────────────────────
print("\n" + "="*55)
print("  🎉 RECORDING SESSION COMPLETE")
print("="*55)
print("\nFiles saved:")
for f in saved_files:
    print(f"  ✅ {f}")
print("\nNext step:")
print("  python process_data.py")
print("="*55)