# test_hardware.py — delete everything and paste this

import serial
import time
import numpy as np
import yaml

# ── STEP 1: Load your COM port from config ──
with open("config/config.yaml", "r", encoding="utf-8") as f:
    config = yaml.safe_load(f)

PORT = config['hardware']['port']
BAUD = 230400

print(f"Trying to connect on {PORT} at {BAUD} baud...")

# ── STEP 2: Packet constants from firmware ──
SYNC1   = 0xC7
SYNC2   = 0x7C
END     = 0x01
PKT_LEN = 16        # 6 channels × 2 bytes + 3 header + 1 end
ADC_MAX = 16383     # 14-bit ADC

def adc_to_uv(raw):
    return ((raw / ADC_MAX) - 0.5) * 3.3 * 1_000_000 / 1000

def read_one_packet(ser):
    # Find sync bytes
    for _ in range(100):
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

try:
    ser = serial.Serial(PORT, BAUD, timeout=3)
    time.sleep(1)
    print(f"✅ Port opened successfully")

    # Ask Arduino who it is
    ser.write(b"WHORU\n")
    time.sleep(0.5)
    reply = ser.readline().decode(errors='ignore').strip()
    print(f"Arduino says: '{reply}'")

    if "UNO-R4" not in reply:
        print("⚠️  No UNO-R4 reply — firmware may not be uploaded yet")
        print("   → Click ✓ then → in PlatformIO to upload firmware")
        print("   → Then run this file again")
    else:
        print("✅ Arduino UNO R4 confirmed")

        # Start streaming
        ser.write(b"START\n")
        time.sleep(0.3)
        print("\nReading 5 seconds of data...")

        samples = []
        start = time.time()
        while time.time() - start < 5:
            pkt = read_one_packet(ser)
            if pkt:
                samples.append(pkt)

        ser.write(b"STOP\n")
        ser.close()

        samples = np.array(samples)
        print(f"\nPackets received: {len(samples)} (expected ~2500)")
        print(f"\n{'Channel':<12} {'Min':>8} {'Max':>8} {'Std':>8}")
        print("-" * 40)

        all_good = True
        for i, name in enumerate(["CH1 Fp1", "CH2 Fp2", "CH3 GND"]):
            ch  = samples[:, i]
            std = ch.std()
            status = "✅" if 1.0 < std < 500 else "❌"
            if std < 1.0 or std > 500:
                all_good = False
            print(f"{name:<12} {ch.min():>8.1f} {ch.max():>8.1f} "
                  f"{std:>8.1f}  {status}")

        print()
        if all_good:
            print("🎯 All channels good — ready to record brain data!")
        else:
            print("🔧 Fix electrode issues above before recording")

except serial.SerialException as e:
    print(f"\n❌ Connection failed: {e}")
    print("\nFix checklist:")
    print("  1. Open Device Manager → Ports (COM & LPT)")
    print("  2. Note the COM number shown there")
    print(f"  3. Your config.yaml says port: '{PORT}'")
    print("  4. If different, update config/config.yaml → port: 'COMx'")
    print("  5. Make sure Arduino is plugged in and LED is ON")
    print("  6. Make sure firmware was uploaded via PlatformIO → button")


## Now Do These 3 Things In Order

