"""Signal preprocessing: filtering, windowing, and artifact rejection."""

import numpy as np
import pandas as pd
from pathlib import Path
from tqdm import tqdm

from ..utils.logger import get_logger
from ..utils.exceptions import PreprocessingError
from ..utils.signal_utils import (
    notch_filter, bandpass_filter, normalize_window, artifact_check
)

logger = get_logger(__name__)


class SignalPreprocessor:
    """Preprocess raw EEG signals for model training."""
    
    def __init__(self, config):
        """
        Initialize preprocessor.
        
        Args:
            config (dict): Configuration dictionary
        """
        self.config = config
        self.signal_config = config['signal']
        self.window_config = config['windowing']
        self.hw_config = config['hardware']
        
        self.sample_rate = self.hw_config['sample_rate']
        self.n_channels = self.hw_config['n_channels']
        self.channel_names = self.hw_config['channel_names']
        
        self.window_samples = self.window_config['window_samples']
        self.step_samples = self.window_config['step_samples']
        
        logger.info(f"Initialized SignalPreprocessor: {self.n_channels} channels, {self.sample_rate} Hz")
    
    def preprocess_raw_file(self, filepath):
        """
        Load and preprocess a raw CSV file.
        
        Args:
            filepath (str or Path): Path to raw CSV file
        
        Returns:
            tuple: (clean_signal, label, rejection_rate)
                clean_signal: np.ndarray of shape (n_samples, n_channels)
                label: int
                rejection_rate: float (percentage of rejected windows)
        """
        try:
            logger.info(f"Preprocessing {filepath}...")
            
            # Load data
            df = pd.read_csv(filepath)
            label = df['label'].iloc[0]
            signal = df[self.channel_names].values
            
            logger.info(f"  Loaded: {signal.shape}, label={label}")
            
            # Apply notch filter (remove power line noise)
            signal = notch_filter(
                signal,
                self.signal_config['notch_freq'],
                self.sample_rate,
                self.signal_config['notch_quality']
            )
            logger.info("  ✓ Notch filter applied")
            
            # Apply bandpass filter
            signal = bandpass_filter(
                signal,
                self.signal_config['bandpass_low'],
                self.signal_config['bandpass_high'],
                self.sample_rate,
                self.signal_config['filter_order']
            )
            logger.info("  ✓ Bandpass filter applied")
            
            # Artifact rejection
            artifact_threshold = self.signal_config['artifact_threshold_uv']
            flatline_threshold = self.signal_config['flatline_threshold']
            
            n_windows = (len(signal) - self.window_samples) // self.step_samples + 1
            rejected = 0
            
            clean_segments = []
            current_segment = []
            
            for i in range(n_windows):
                start = i * self.step_samples
                end = start + self.window_samples
                window = signal[start:end]
                
                if not artifact_check(window, artifact_threshold, flatline_threshold):
                    current_segment.extend(window)
                else:
                    rejected += 1
                    if len(current_segment) > 0:
                        clean_segments.append(np.array(current_segment))
                        current_segment = []
            
            if len(current_segment) > 0:
                clean_segments.append(np.array(current_segment))
            
            if len(clean_segments) == 0:
                raise PreprocessingError("All windows rejected - signal quality too poor")
            
            clean_signal = np.vstack(clean_segments)
            rejection_rate = (rejected / n_windows) * 100
            
            logger.info(f"  ✓ Artifact rejection: {rejection_rate:.1f}% rejected")
            logger.info(f"  ✓ Clean signal: {clean_signal.shape}")
            
            return clean_signal, label, rejection_rate
            
        except Exception as e:
            raise PreprocessingError(f"Failed to preprocess {filepath}: {e}")
    
    def create_windows(self, signal, label):
        """
        Create sliding windows from signal.
        
        Args:
            signal (np.ndarray): Clean signal (n_samples, n_channels)
            label (int): State label
        
        Returns:
            tuple: (windows, labels)
                windows: np.ndarray of shape (n_windows, n_channels, window_samples)
                labels: np.ndarray of shape (n_windows,)
        """
        try:
            n_samples = len(signal)
            n_windows = (n_samples - self.window_samples) // self.step_samples + 1
            
            windows = []
            
            for i in range(n_windows):
                start = i * self.step_samples
                end = start + self.window_samples
                
                if end > n_samples:
                    break
                
                window = signal[start:end]  # (window_samples, n_channels)
                
                # Normalize
                window = normalize_window(window)
                
                # Transpose to (n_channels, window_samples) for EEGNet
                window = window.T
                
                windows.append(window)
            
            windows = np.array(windows)
            labels = np.full(len(windows), label, dtype=np.int64)
            
            logger.info(f"  Created {len(windows)} windows from signal")
            
            return windows, labels
            
        except Exception as e:
            raise PreprocessingError(f"Failed to create windows: {e}")
    
    def process_full_dataset(self, raw_data_dir=None):
        """
        Process all raw CSV files and create training dataset.
        
        Args:
            raw_data_dir (str or Path, optional): Directory with raw CSV files
        
        Returns:
            tuple: (X, y, statistics)
                X: np.ndarray of shape (n_windows, n_channels, window_samples)
                y: np.ndarray of shape (n_windows,)
                statistics: dict with dataset statistics
        """
        try:
            if raw_data_dir is None:
                raw_data_dir = Path(self.config['paths']['raw_data'])
            else:
                raw_data_dir = Path(raw_data_dir)
            
            logger.info(f"Processing dataset from {raw_data_dir}")
            
            # Find all CSV files (exclude metadata)
            csv_files = [f for f in raw_data_dir.glob("*.csv") if "metadata" not in f.name]
            
            if len(csv_files) == 0:
                raise PreprocessingError(f"No CSV files found in {raw_data_dir}")
            
            logger.info(f"Found {len(csv_files)} files to process")
            
            all_windows = []
            all_labels = []
            total_rejected = 0
            total_windows_checked = 0
            
            for csv_file in tqdm(csv_files, desc="Processing files"):
                # Preprocess
                clean_signal, label, rejection_rate = self.preprocess_raw_file(csv_file)
                
                # Create windows
                windows, labels = self.create_windows(clean_signal, label)
                
                all_windows.append(windows)
                all_labels.append(labels)
                
                n_windows = (len(clean_signal) - self.window_samples) // self.step_samples + 1
                total_windows_checked += n_windows
                total_rejected += int(n_windows * rejection_rate / 100)
            
            # Combine all data
            X = np.vstack(all_windows)
            y = np.concatenate(all_labels)
            
            # Calculate statistics
            unique, counts = np.unique(y, return_counts=True)
            class_distribution = dict(zip(unique, counts))
            
            overall_rejection_rate = (total_rejected / total_windows_checked * 100) if total_windows_checked > 0 else 0
            
            statistics = {
                'total_windows': len(X),
                'n_channels': X.shape[1],
                'window_samples': X.shape[2],
                'class_distribution': class_distribution,
                'rejection_rate': overall_rejection_rate,
                'files_processed': len(csv_files)
            }
            
            logger.info(f"\n{'='*60}")
            logger.info("Dataset Statistics:")
            logger.info(f"  Total windows: {statistics['total_windows']}")
            logger.info(f"  Shape: {X.shape}")
            logger.info(f"  Class distribution:")
            for class_idx, count in class_distribution.items():
                class_name = self.config['model']['class_names'][class_idx]
                logger.info(f"    {class_name} (label {class_idx}): {count} windows")
            logger.info(f"  Overall rejection rate: {overall_rejection_rate:.1f}%")
            logger.info(f"{'='*60}\n")
            
            # Save processed data
            processed_dir = Path(self.config['paths']['processed_data'])
            processed_dir.mkdir(parents=True, exist_ok=True)
            
            np.save(processed_dir / "X_windows.npy", X)
            np.save(processed_dir / "y_labels.npy", y)
            
            logger.info(f"✓ Saved to {processed_dir}/X_windows.npy and y_labels.npy")
            
            return X, y, statistics
            
        except Exception as e:
            raise PreprocessingError(f"Failed to process dataset: {e}")


if __name__ == "__main__":
    from ..utils.signal_utils import load_config
    
    config = load_config()
    preprocessor = SignalPreprocessor(config)
    
    # Process full dataset
    X, y, stats = preprocessor.process_full_dataset()
    
    print(f"\nProcessed dataset shape: X={X.shape}, y={y.shape}")
