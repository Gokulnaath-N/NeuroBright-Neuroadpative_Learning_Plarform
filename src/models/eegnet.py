"""EEGNet architecture for EEG classification."""

import torch
import torch.nn as nn
import torch.nn.functional as F

from ..utils.logger import get_logger

logger = get_logger(__name__)


class EEGNet(nn.Module):
    """
    EEGNet: Compact Convolutional Neural Network for EEG-based BCIs.
    
    Reference:
    Lawhern et al. (2018). EEGNet: A Compact Convolutional Neural Network for 
    EEG-based Brain-Computer Interfaces. Journal of Neural Engineering.
    """
    
    def __init__(self, n_classes=3, n_channels=3, n_samples=512, 
                 F1=8, D=2, F2=16, dropout=0.5):
        """
        Initialize EEGNet.
        
        Args:
            n_classes (int): Number of output classes
            n_channels (int): Number of EEG channels
            n_samples (int): Number of time samples per window
            F1 (int): Number of temporal filters
            D (int): Depth multiplier (spatial filters per temporal filter)
            F2 (int): Number of pointwise filters
            dropout (float): Dropout rate
        """
        super(EEGNet, self).__init__()
        
        self.n_classes = n_classes
        self.n_channels = n_channels
        self.n_samples = n_samples
        self.F1 = F1
        self.D = D
        self.F2 = F2
        self.dropout = dropout
        
        # Block 1: Temporal convolution
        self.conv1 = nn.Conv2d(1, F1, (1, 64), padding=(0, 32), bias=False)
        self.batchnorm1 = nn.BatchNorm2d(F1)
        
        # Block 1: Depthwise convolution (spatial filter)
        self.depthwise = nn.Conv2d(F1, F1 * D, (n_channels, 1), groups=F1, bias=False)
        self.batchnorm2 = nn.BatchNorm2d(F1 * D)
        self.pooling1 = nn.AvgPool2d((1, 4))
        self.dropout1 = nn.Dropout(dropout)
        
        # Block 2: Separable convolution
        self.separable1 = nn.Conv2d(F1 * D, F2, (1, 16), padding=(0, 8), bias=False)
        self.batchnorm3 = nn.BatchNorm2d(F2)
        self.pooling2 = nn.AvgPool2d((1, 8))
        self.dropout2 = nn.Dropout(dropout)
        
        # Calculate flattened size
        self.flatten_size = self._get_flatten_size()
        
        # Classification layer
        self.fc = nn.Linear(self.flatten_size, n_classes)
        
        logger.info(f"Initialized EEGNet: classes={n_classes}, channels={n_channels}, "
                   f"samples={n_samples}, F1={F1}, D={D}, F2={F2}, dropout={dropout}")
    
    def _get_flatten_size(self):
        """Calculate the size after convolutions and pooling."""
        with torch.no_grad():
            x = torch.zeros(1, 1, self.n_channels, self.n_samples)
            x = self.conv1(x)
            x = self.depthwise(x)
            x = self.pooling1(x)
            x = self.separable1(x)
            x = self.pooling2(x)
            return x.numel()
    
    def forward(self, x):
        """
        Forward pass.
        
        Args:
            x (torch.Tensor): Input tensor (batch, n_channels, n_samples)
        
        Returns:
            torch.Tensor: Output logits (batch, n_classes)
        """
        # Add channel dimension for Conv2d
        x = x.unsqueeze(1)  # (batch, 1, n_channels, n_samples)
        
        # Block 1
        x = self.conv1(x)
        x = self.batchnorm1(x)
        x = self.depthwise(x)
        x = self.batchnorm2(x)
        x = F.elu(x)
        x = self.pooling1(x)
        x = self.dropout1(x)
        
        # Block 2
        x = self.separable1(x)
        x = self.batchnorm3(x)
        x = F.elu(x)
        x = self.pooling2(x)
        x = self.dropout2(x)
        
        # Flatten and classify
        x = x.view(x.size(0), -1)
        x = self.fc(x)
        
        return x
    
    def get_model_info(self):
        """Get model architecture information."""
        total_params = sum(p.numel() for p in self.parameters())
        trainable_params = sum(p.numel() for p in self.parameters() if p.requires_grad)
        
        info = {
            'architecture': 'EEGNet',
            'n_classes': self.n_classes,
            'n_channels': self.n_channels,
            'n_samples': self.n_samples,
            'F1': self.F1,
            'D': self.D,
            'F2': self.F2,
            'dropout': self.dropout,
            'total_params': total_params,
            'trainable_params': trainable_params
        }
        
        return info


if __name__ == "__main__":
    # Test model
    model = EEGNet(n_classes=3, n_channels=3, n_samples=512)
    
    # Print model info
    info = model.get_model_info()
    print("\nModel Information:")
    for key, value in info.items():
        print(f"  {key}: {value}")
    
    # Test forward pass
    batch_size = 4
    x = torch.randn(batch_size, 3, 512)
    output = model(x)
    print(f"\nInput shape: {x.shape}")
    print(f"Output shape: {output.shape}")
