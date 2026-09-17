# src/data/hardware_reader.py
# Reads binary packets from Upside Down Labs BioAmp firmware

import serial
import numpy as np
import struct
from src.utils.logger import get_logger
from src.utils.exceptions import HardwareConnectionError

logger = get_logger(__name__)

# Packet constants — must match firmware exactly
SYNC_BYTE_1  = 0xC7
SYNC_BYTE_2  = 0x7C
END_BYTE     = 0x01
NUM_CHANNELS = 6          # firmware sends 6, we use first 3
HEADER_LEN   = 3          # sync1 + sync2 + counter
PACKET_LEN   = (NUM_CHANNELS * 2) + HEADER_LEN + 1  # = 16 bytes total
OUR_CHANNELS = 3          # we only use channels 0,1,2

class UpsideDownLabsReader:
    """
    Reads binary EEG packets from BioAmp EXG Pill firmware.
    
    Packet format (16 bytes total):
      [0]    = 0xC7 (sync byte 1)
      [1]    = 0x7C (sync byte 2)
      [2]    = packet counter
      [3-4]  = channel 1 (high byte, low byte)
      [5-6]  = channel 2
      [7-8]  = channel 3
      [9-10] = channel 4 (ignored)
      [11-12]= channel 5 (ignored)
      [13-14]= channel 6 (ignored)
      [15]   = 0x01 (end byte)
    """
    
    def __init__(self, port, baud_rate=230400):
        self.port      = port
        self.baud_rate = baud_rate
        self.ser       = None
        self.adc_max   = (2**14) - 1   # 14-bit ADC = 16383
        self.vref      = 3.3           # Arduino R4 reference voltage
    
    def connect(self):
        """Connect to Arduino and send START command."""
        try:
            self.ser = serial.Serial(self.port, self.baud_rate, timeout=2)
            
            # Ask who it is
            self.ser.write(b"WHORU\n")
            response = self.ser.readline().decode().strip()
            
            if "UNO-R4" not in response:
                raise HardwareConnectionError(
                    f"Expected UNO-R4, got: {response}"
                )
            
            logger.info(f"✅ Connected to {response} on {self.port}")
            
            # Start data streaming
            self.ser.write(b"START\n")
            logger.info("✅ Data streaming started")
            return True
            
        except serial.SerialException as e:
            raise HardwareConnectionError(f"Cannot connect to {self.port}: {e}")
    
    def disconnect(self):
        """Send STOP and close connection."""
        if self.ser and self.ser.is_open:
            self.ser.write(b"STOP\n")
            self.ser.close()
            logger.info("Hardware disconnected")
    
    def adc_to_microvolts(self, raw_value):
        """Convert 14-bit ADC value to microvolts."""
        # Center around zero (ADC gives 0 to 16383, brain signal is centered)
        centered = (raw_value / self.adc_max) - 0.5
        # Convert to microvolts (3.3V range, gain of BioAmp ~1000)
        return centered * self.vref * 1_000_000 / 1000
    
    def read_packet(self):
        """
        Read one 16-byte packet from Arduino.
        Returns: numpy array of shape (3,) — one sample per channel in µV
        Returns: None if packet is corrupted
        """
        try:
            # Find sync bytes (in case we're mid-stream)
            byte = self.ser.read(1)
            while byte[0] != SYNC_BYTE_1:
                byte = self.ser.read(1)
            
            # Confirm second sync byte
            byte2 = self.ser.read(1)[0]
            if byte2 != SYNC_BYTE_2:
                return None
            
            # Read rest of packet (14 more bytes after 2 sync bytes)
            rest = self.ser.read(PACKET_LEN - 2)
            if len(rest) != PACKET_LEN - 2:
                return None
            
            # Verify end byte
            if rest[-1] != END_BYTE:
                return None
            
            # Parse first 3 channels only
            # counter = rest[0]  # byte index 2 in full packet
            # Channel data starts at index 1 of 'rest' (index 3 of full packet)
            samples = []
            for ch in range(OUR_CHANNELS):
                high_byte = rest[1 + (ch * 2)]      # high byte
                low_byte  = rest[1 + (ch * 2) + 1]  # low byte
                raw_value = (high_byte << 8) | low_byte  # combine to 14-bit
                uv = self.adc_to_microvolts(raw_value)
                samples.append(uv)
            
            return np.array(samples)  # shape: (3,)
            
        except Exception as e:
            logger.warning(f"Packet read error: {e}")
            return None
    
    def read_n_samples(self, n_samples):
        """
        Read exactly n_samples from hardware.
        Returns: numpy array of shape (n_samples, 3)
        """
        data = []
        while len(data) < n_samples:
            packet = self.read_packet()
            if packet is not None:
                data.append(packet)
        return np.array(data)  # shape: (n_samples, 3)
    
    def test_connection(self, n_test=50):
        """Quick connection test — reads 50 packets and reports."""
        logger.info("Testing hardware connection...")
        samples = []
        
        for i in range(n_test):
            packet = self.read_packet()
            if packet is not None:
                samples.append(packet)
        
        if len(samples) < 40:  # expect at least 40 of 50
            raise HardwareConnectionError("Too many corrupted packets")
        
        samples = np.array(samples)
        logger.info(f"✅ Received {len(samples)}/{n_test} valid packets")
        logger.info(f"   CH1 range: {samples[:,0].min():.1f} to {samples[:,0].max():.1f} µV")
        logger.info(f"   CH2 range: {samples[:,1].min():.1f} to {samples[:,1].max():.1f} µV")
        logger.info(f"   CH3 range: {samples[:,2].min():.1f} to {samples[:,2].max():.1f} µV")
        
        return True