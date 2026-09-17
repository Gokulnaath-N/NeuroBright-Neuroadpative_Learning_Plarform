"""Signal processing utilities for EEG data."""

import numpy as np
import yaml
from pathlib import Path
from scipy import signal
from scipy.stats import entropy
from .logger import get_logger
from .exceptions import PreprocessingError, ConfigurationError

logger = get_logger(__name__)


def load_config():
    """
    Load configuration from config.yaml.
    
    Returns:
        dict: Configuration dictionary
    
    Raises:
        ConfigurationError: If config file not found or invalid
    """
    config_path = Path(__file__).parent.parent.parent / "config" / "config.yaml"
    
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
            logger.debug(f"Configuration loaded from {config_path}")
            return config
    except FileNotFoundError:
        raise ConfigurationError(f"Config file not found at {config_path}")
    except yaml.YAMLError as e:
        raise ConfigurationError(f"Invalid YAML in config file: {e}")


def adc_to_microvolts(raw_value, resolution=14, vref=3.3):
    """
    Convert Arduino ADC value to microvolts.
    
    Args:
        raw_value (int or np.ndarray): Raw ADC reading(s)
        resolution (int): ADC resolution in bits (default: 14)
        vref (float): Reference voltage (default: 3.3V)
    
    Returns:
        float or np.ndarray: Value(s) in microvolts
    """
    try:
        max_adc = 2 ** resolution
        voltage = (raw_value / max_adc) * vref
        microvolts = voltage * 1000000
        return microvolts
    except Exception as e:
        logger.error(f"ADC conversion failed: {e}")
        raise PreprocessingError(f"ADC to microvolts conversion failed: {e}")


def bandpass_filter(signal_data, low, high, fs, order=4):
    """
    Apply Butterworth bandpass filter.
    
    Args:
        signal_data (np.ndarray): Input signal (samples,) or (samples, channels)
        low (float): Low cutoff frequency in Hz
        high (float): High cutoff frequency in Hz
        fs (float): Sampling frequency in Hz
        order (int): Filter order (default: 4)
    
    Returns:
        np.ndarray: Filtered signal
    
    Raises:
        PreprocessingError: If filtering fails
    """
    try:
        nyquist = fs / 2
        low_norm = low / nyquist
        high_norm = high / nyquist
        
        b, a = signal.butter(order, [low_norm, high_norm], btype='band')
        
        if signal_data.ndim == 1:
            filtered = signal.filtfilt(b, a, signal_data)
        else:
            filtered = np.apply_along_axis(lambda x: signal.filtfilt(b, a, x), 0, signal_data)
        
        logger.debug(f"Bandpass filter applied: {low}-{high} Hz")
        return filtered
    except Exception as e:
        logger.error(f"Bandpass filtering failed: {e}")
        raise PreprocessingError(f"Bandpass filter failed: {e}")


def notch_filter(signal_data, freq, fs, quality=30):
    """
    Remove power line noise using notch filter.
    
    Args:
        signal_data (np.ndarray): Input signal (samples,) or (samples, channels)
        freq (float): Frequency to remove (e.g., 50 or 60 Hz)
        fs (float): Sampling frequency in Hz
        quality (float): Quality factor (default: 30)
    
    Returns:
        np.ndarray: Filtered signal
    
    Raises:
        PreprocessingError: If filtering fails
    """
    try:
        b, a = signal.iirnotch(freq, quality, fs)
        
        if signal_data.ndim == 1:
            filtered = signal.filtfilt(b, a, signal_data)
        else:
            filtered = np.apply_along_axis(lambda x: signal.filtfilt(b, a, x), 0, signal_data)
        
        logger.debug(f"Notch filter applied at {freq} Hz")
        return filtered
    except Exception as e:
        logger.error(f"Notch filtering failed: {e}")
        raise PreprocessingError(f"Notch filter failed: {e}")


def band_power(signal_data, fs, low, high):
    """
    Compute power in a specific frequency band using Welch's method.
    
    Args:
        signal_data (np.ndarray): Input signal (samples,)
        fs (float): Sampling frequency in Hz
        low (float): Lower frequency bound in Hz
        high (float): Upper frequency bound in Hz
    
    Returns:
        float: Power in the specified band
    """
    try:
        freqs, psd = signal.welch(signal_data, fs, nperseg=min(256, len(signal_data)))
        idx_band = np.logical_and(freqs >= low, freqs <= high)
        power = np.trapz(psd[idx_band], freqs[idx_band])
        return power
    except Exception as e:
        logger.error(f"Band power computation failed: {e}")
        raise PreprocessingError(f"Band power calculation failed: {e}")


def extract_band_powers(window, fs, bands_dict):
    """
    Extract power in all frequency bands for all channels.
    
    Args:
        window (np.ndarray): Signal window (samples, channels)
        fs (float): Sampling frequency in Hz
        bands_dict (dict): Dictionary of band names and [low, high] frequencies
    
    Returns:
        dict: Band powers for each channel
            Format: {band_name: [ch1_power, ch2_power, ch3_power]}
    """
    try:
        n_channels = window.shape[1] if window.ndim > 1 else 1
        band_powers = {}
        
        for band_name, (low, high) in bands_dict.items():
            powers = []
            for ch in range(n_channels):
                ch_signal = window[:, ch] if window.ndim > 1 else window
                power = band_power(ch_signal, fs, low, high)
                powers.append(power)
            band_powers[band_name] = powers
        
        return band_powers
    except Exception as e:
        logger.error(f"Band power extraction failed: {e}")
        raise PreprocessingError(f"Band power extraction failed: {e}")


def hjorth_parameters(signal_data):
    """
    Calculate Hjorth parameters: activity, mobility, complexity.
    
    Args:
        signal_data (np.ndarray): Input signal (samples,)
    
    Returns:
        tuple: (activity, mobility, complexity)
    """
    try:
        # Activity: variance
        activity = np.var(signal_data)
        
        # Mobility: sqrt(variance of first derivative / variance of signal)
        first_deriv = np.diff(signal_data)
        mobility = np.sqrt(np.var(first_deriv) / activity)
        
        # Complexity: mobility of first derivative / mobility of signal
        second_deriv = np.diff(first_deriv)
        mobility_deriv = np.sqrt(np.var(second_deriv) / np.var(first_deriv))
        complexity = mobility_deriv / mobility
        
        return activity, mobility, complexity
    except Exception as e:
        logger.error(f"Hjorth parameter calculation failed: {e}")
        raise PreprocessingError(f"Hjorth parameters failed: {e}")


def spectral_entropy(signal_data, fs):
    """
    Calculate spectral entropy as a measure of signal randomness.
    
    Args:
        signal_data (np.ndarray): Input signal (samples,)
        fs (float): Sampling frequency in Hz
    
    Returns:
        float: Spectral entropy value
    """
    try:
        freqs, psd = signal.welch(signal_data, fs, nperseg=min(256, len(signal_data)))
        psd_norm = psd / np.sum(psd)
        spec_entropy = entropy(psd_norm)
        return spec_entropy
    except Exception as e:
        logger.error(f"Spectral entropy calculation failed: {e}")
        raise PreprocessingError(f"Spectral entropy failed: {e}")


def normalize_window(window):
    """
    Normalize window to zero mean and unit variance per channel.
    
    Args:
        window (np.ndarray): Signal window (samples, channels)
    
    Returns:
        np.ndarray: Normalized window
    """
    try:
        if window.ndim == 1:
            mean = np.mean(window)
            std = np.std(window)
            return (window - mean) / (std + 1e-8)
        else:
            normalized = np.zeros_like(window)
            for ch in range(window.shape[1]):
                mean = np.mean(window[:, ch])
                std = np.std(window[:, ch])
                normalized[:, ch] = (window[:, ch] - mean) / (std + 1e-8)
            return normalized
    except Exception as e:
        logger.error(f"Window normalization failed: {e}")
        raise PreprocessingError(f"Normalization failed: {e}")


def artifact_check(window, threshold=80.0, flatline_thresh=0.5):
    """
    Check if window contains artifacts (high amplitude or flatline).
    
    Args:
        window (np.ndarray): Signal window (samples, channels)
        threshold (float): Amplitude threshold in microvolts (default: 80.0)
        flatline_thresh (float): Flatline detection threshold (default: 0.5)
    
    Returns:
        bool: True if artifact detected, False otherwise
    """
    try:
        # Check amplitude threshold
        if np.max(np.abs(window)) > threshold:
            logger.debug("Artifact detected: amplitude exceeds threshold")
            return True
        
        # Check for flatline (very low variance)
        if window.ndim == 1:
            if np.std(window) < flatline_thresh:
                logger.debug("Artifact detected: flatline signal")
                return True
        else:
            for ch in range(window.shape[1]):
                if np.std(window[:, ch]) < flatline_thresh:
                    logger.debug(f"Artifact detected: flatline in channel {ch}")
                    return True
        
        return False
    except Exception as e:
        logger.error(f"Artifact check failed: {e}")
        return True  # Conservative: treat as artifact if check fails


def compute_engagement_index(theta_power, alpha_power, beta_power):
    """
    Compute engagement index: β/(α+θ) ratio.
    
    Args:
        theta_power (float): Power in theta band
        alpha_power (float): Power in alpha band
        beta_power (float): Power in beta band
    
    Returns:
        float: Engagement index
    """
    try:
        engagement = beta_power / (alpha_power + theta_power + 1e-8)
        return engagement
    except Exception as e:
        logger.error(f"Engagement index calculation failed: {e}")
        return 0.0


if __name__ == "__main__":
    # Test signal utilities
    logger.info("Testing signal utilities...")
    
    # Test ADC conversion
    raw_adc = 8192  # Mid-range for 14-bit ADC
    uv = adc_to_microvolts(raw_adc)
    logger.info(f"ADC {raw_adc} -> {uv:.2f} µV")
    
    # Test filters
    fs = 256
    t = np.linspace(0, 2, fs * 2)
    test_signal = np.sin(2 * np.pi * 10 * t) + 0.5 * np.sin(2 * np.pi * 50 * t)
    
    filtered = bandpass_filter(test_signal, 1, 45, fs)
    logger.info(f"Bandpass filter: input shape {test_signal.shape} -> output shape {filtered.shape}")
    
    notched = notch_filter(test_signal, 50, fs)
    logger.info(f"Notch filter: input shape {test_signal.shape} -> output shape {notched.shape}")
    
    logger.info("Signal utilities test complete!")
