# diagnose.py — checks what your live signal looks like right now

import serial
import time
import numpy as np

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
                    if len(rest)==PKT_LEN-2 and rest[-1]==END:
                        ch = []
                        for i in range(3):
                            hi = rest[1 + i*2]
                            lo = rest[2 + i*2]
                            ch.append(adc_to_uv((hi<<8)|lo))
                        return ch
        except:
            return None
    return None

ser = serial.Serial(PORT, BAUD, timeout=3)
time.sleep(1)
ser.write(b"START\n")
time.sleep(0.3)

print("Testing 3 states — follow instructions\n")

for state_name, instruction in [
    ("FOCUSED",  "Solve math: 847x23, count 500,493,486..."),
    ("DROWSY",   "Close eyes, breathe slowly, relax"),
    ("STRESSED", "Type fast on typeracer.com RIGHT NOW"),
]:
    print(f"STATE: {state_name}")
    print(f"DO THIS: {instruction}")
    input("Press ENTER when doing the task...")

    samples = []
    start = time.time()
    while time.time() - start < 10:
        pkt = read_packet(ser)
        if pkt:
            samples.append(pkt)

    arr = np.array(samples)
    print(f"  CH1 std: {arr[:,0].std():.1f} µV")
    print(f"  CH2 std: {arr[:,1].std():.1f} µV")
    print(f"  CH3 std: {arr[:,2].std():.1f} µV")
    print()

ser.write(b"STOP\n")
ser.close()

print("If all 3 states show similar std values → electrode issue")
print("If std values differ across states → signal is good, re-record")