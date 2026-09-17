"""PyTorch Dataset for EEG data."""

import numpy as np
import torch
from torch.utils.data import Dataset
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.utils.class_weight import compute_class_weight

from ..utils.logger import get_logger
from ..utils.exceptions import DatasetError

logger = get_logger(__name__)


class EEGDataset(Dataset):
    """PyTorch Dataset for EEG windows."""
    
    def __init__(self, X, y, augment=False, noise_std=0.01):
        """
        Initialize EEG dataset.
        
        Args:
            X (np.ndarray): Windows array (n_windows, n_channels, window_samples)
            y (np.ndarray): Labels array (n_windows,)
            augment (bool): Whether to apply data augmentation
            noise_std (float): Standard deviation of Gaussian noise for augmentation
        """
        if len(X) != len(y):
            raise DatasetError(f"X and y length mismatch: {len(X)} vs {len(y)}")
        
        self.X = torch.FloatTensor(X)
        self.y = torch.LongTensor(y)
        self.augment = augment
        self.noise_std = noise_std
        
        logger.info(f"Initialized EEGDataset: {len(self)} samples, augment={augment}")
    
    def __len__(self):
        """Return dataset size."""
        return len(self.X)
    
    def __getitem__(self, idx):
        """
        Get a single sample.
        
        Args:
            idx (int): Sample index
        
        Returns:
            tuple: (window, label)
        """
        window = self.X[idx]
        label = self.y[idx]
        
        # Apply augmentation if enabled
        if self.augment:
            noise = torch.randn_like(window) * self.noise_std
            window = window + noise
        
        return window, label
    
    @classmethod
    def from_processed_dir(cls, processed_dir, augment=False):
        """
        Load dataset from processed .npy files.
        
        Args:
            processed_dir (str or Path): Directory containing X_windows.npy and y_labels.npy
            augment (bool): Whether to apply augmentation
        
        Returns:
            EEGDataset: Loaded dataset
        """
        try:
            processed_dir = Path(processed_dir)
            
            X_path = processed_dir / "X_windows.npy"
            y_path = processed_dir / "y_labels.npy"
            
            if not X_path.exists() or not y_path.exists():
                raise DatasetError(f"Processed files not found in {processed_dir}")
            
            X = np.load(X_path)
            y = np.load(y_path)
            
            logger.info(f"Loaded dataset from {processed_dir}: X={X.shape}, y={y.shape}")
            
            return cls(X, y, augment=augment)
            
        except Exception as e:
            raise DatasetError(f"Failed to load dataset: {e}")
    
    def get_class_weights(self):
        """
        Compute class weights for handling class imbalance.
        
        Returns:
            torch.Tensor: Class weights
        """
        try:
            y_numpy = self.y.numpy()
            classes = np.unique(y_numpy)
            
            weights = compute_class_weight(
                class_weight='balanced',
                classes=classes,
                y=y_numpy
            )
            
            class_weights = torch.FloatTensor(weights)
            
            logger.info(f"Computed class weights: {class_weights}")
            
            return class_weights
            
        except Exception as e:
            logger.warning(f"Failed to compute class weights: {e}")
            return None
    
    def split(self, val_ratio=0.2, random_seed=42):
        """
        Split dataset into training and validation sets.
        
        Args:
            val_ratio (float): Validation set ratio (default: 0.2)
            random_seed (int): Random seed for reproducibility
        
        Returns:
            tuple: (train_dataset, val_dataset)
        """
        try:
            X_numpy = self.X.numpy()
            y_numpy = self.y.numpy()
            
            X_train, X_val, y_train, y_val = train_test_split(
                X_numpy, y_numpy,
                test_size=val_ratio,
                random_state=random_seed,
                stratify=y_numpy
            )
            
            train_dataset = EEGDataset(X_train, y_train, augment=True)
            val_dataset = EEGDataset(X_val, y_val, augment=False)
            
            logger.info(f"Split dataset: train={len(train_dataset)}, val={len(val_dataset)}")
            
            return train_dataset, val_dataset
            
        except Exception as e:
            raise DatasetError(f"Failed to split dataset: {e}")
    
    def get_statistics(self):
        """
        Get dataset statistics.
        
        Returns:
            dict: Statistics dictionary
        """
        unique, counts = torch.unique(self.y, return_counts=True)
        
        stats = {
            'n_samples': len(self),
            'n_channels': self.X.shape[1],
            'window_samples': self.X.shape[2],
            'n_classes': len(unique),
            'class_distribution': dict(zip(unique.tolist(), counts.tolist())),
            'mean': self.X.mean().item(),
            'std': self.X.std().item(),
            'min': self.X.min().item(),
            'max': self.X.max().item()
        }
        
        return stats


if __name__ == "__main__":
    from ..utils.signal_utils import load_config
    
    config = load_config()
    
    # Load dataset
    dataset = EEGDataset.from_processed_dir(config['paths']['processed_data'])
    
    # Print statistics
    stats = dataset.get_statistics()
    print("\nDataset Statistics:")
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    # Test split
    train_ds, val_ds = dataset.split(val_ratio=0.2)
    print(f"\nTrain: {len(train_ds)}, Val: {len(val_ds)}")
    
    # Test sample
    window, label = dataset[0]
    print(f"\nSample shape: {window.shape}, label: {label}")
