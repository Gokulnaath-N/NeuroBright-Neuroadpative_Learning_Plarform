# record_stressed.py — records ONLY stressed state

import serial
import time
import numpy as np
import csv
import os
from datetime import datetime

PORT    = "COM5"
BAUD    = 230400
SYNC1   = 0xC7
SYNC2   = 0x7C
END     = 0x01
PKT_LEN = 16
ADC_MAX = 16383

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
                        channels = []
                        for ch in range(3):
                            hi  = rest[1 + ch * 2]
                            lo  = rest[2 + ch * 2]
                            raw = (hi << 8) | lo
                            channels.append(adc_to_uv(raw))
                        return channels
        except Exception:
            return None
    return None

print("="*55)
print("  Re-Recording STRESSED State Only")
print("="*55)
print("\nBefore starting:")
print("  → Open typeracer.com in your browser NOW")
print("  → Set phone timer to 7 minutes")
print("  → Build up the pressure feeling")
print("  → Reconnect Arduino if LED is not ON")

input("\nPress ENTER when Arduino is connected and ready...")

try:
    ser = serial.Serial(PORT, BAUD, timeout=3)
    time.sleep(1)

    ser.write(b"WHORU\n")
    time.sleep(0.3)
    reply = ser.readline().decode(errors='ignore').strip()

    if "UNO-R4" not in reply:
        print("❌ Arduino not responding")
        print("   Unplug USB, plug back in, run again")
        ser.close()
        exit()

    print(f"✅ Arduino connected")
    ser.write(b"START\n")
    time.sleep(0.3)

    print("\nStarting in...")
    for i in range(3, 0, -1):
        print(f"  {i}...")
        time.sleep(1)
    print("  GO! — Type fast, feel the pressure!\n")

    samples  = []
    start    = time.time()
    last_log = time.time()
    duration = 420  # 7 minutes

    while time.time() - start < duration:
        try:
            pkt = read_packet(ser)
            if pkt:
                samples.append(pkt)

            # Save checkpoint every 60 seconds
            # In case of disconnection again
            elapsed = time.time() - start
            if time.time() - last_log >= 30:
                remaining = duration - elapsed
                print(f"  ⏱  {elapsed:.0f}s — "
                      f"{remaining:.0f}s left — "
                      f"{len(samples)} samples")
                last_log = time.time()

                # CHECKPOINT SAVE every 60 seconds
                if int(elapsed) % 60 == 0 and len(samples) > 0:
                    checkpoint = f"data/raw/checkpoint_stressed.csv"
                    with open(checkpoint, "w", newline="") as f:
                        w = csv.writer(f)
                        w.writerow(["ch1_uv","ch2_uv","ch3_uv","label"])
                        for s in samples:
                            w.writerow([s[0],s[1],s[2],2])

        except Exception as e:
            print(f"  ⚠️  Packet error (continuing): {e}")
            continue

    # Final save
    ser.write(b"STOP\n")
    ser.close()

    os.makedirs("data/raw", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename  = f"data/raw/neurobright_stressed_{timestamp}.csv"

    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["ch1_uv", "ch2_uv", "ch3_uv", "label"])
        for s in samples:
            writer.writerow([s[0], s[1], s[2], 2])

    print(f"\n✅ Stressed recording complete!")
    print(f"💾 Saved: {filename}")
    print(f"📊 Total samples: {len(samples)}")
    print(f"\nNext step: python process_data.py")

except serial.SerialException as e:
    print(f"\n❌ Connection error: {e}")
    print("   → Unplug Arduino USB cable")
    print("   → Wait 5 seconds")
    print("   → Plug back in")
    print("   → Run this script again")

    # Save whatever we got so far
    if len(samples) > 1000:
        os.makedirs("data/raw", exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename  = f"data/raw/neurobright_stressed_{timestamp}.csv"
        with open(filename, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["ch1_uv","ch2_uv","ch3_uv","label"])
            for s in samples:
                writer.writerow([s[0],s[1],s[2],2])
        print(f"\n⚠️  Partial save: {filename}")
        print(f"    {len(samples)} samples saved")
        print(f"    If > 100,000 samples this is usable")