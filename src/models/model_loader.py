"""Model loading and saving utilities."""

import torch
from pathlib import Path
from datetime import datetime

from ..utils.logger import get_logger
from ..utils.exceptions import ModelNotFoundError, ModelLoadError
from .eegnet import EEGNet

logger = get_logger(__name__)


class ModelLoader:
    """Utility class for saving and loading models."""
    
    @staticmethod
    def save_model(model, optimizer, epoch, metrics, config, filename=None):
        """
        Save model checkpoint.
        
        Args:
            model (nn.Module): Model to save
            optimizer (torch.optim.Optimizer): Optimizer state
            epoch (int): Current epoch
            metrics (dict): Training metrics
            config (dict): Model configuration
            filename (str, optional): Custom filename
        
        Returns:
            Path: Path to saved model
        """
        try:
            save_dir = Path(config['paths']['saved_models'])
            save_dir.mkdir(parents=True, exist_ok=True)
            
            if filename is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"eegnet_{timestamp}.pth"
            
            filepath = save_dir / filename
            
            checkpoint = {
                'epoch': epoch,
                'model_state_dict': model.state_dict(),
                'optimizer_state_dict': optimizer.state_dict(),
                'metrics': metrics,
                'config': config,
                'model_info': model.get_model_info() if hasattr(model, 'get_model_info') else {}
            }
            
            torch.save(checkpoint, filepath)
            logger.info(f"✓ Model saved to {filepath}")
            
            return filepath
            
        except Exception as e:
            logger.error(f"Failed to save model: {e}")
            raise
    
    @staticmethod
    def load_model(filepath, config, device='cpu'):
        """
        Load model checkpoint.
        
        Args:
            filepath (str or Path): Path to model checkpoint
            config (dict): Configuration dictionary
            device (str): Device to load model on
        
        Returns:
            tuple: (model, checkpoint)
        """
        try:
            filepath = Path(filepath)
            
            if not filepath.exists():
                raise ModelNotFoundError(f"Model file not found: {filepath}")
            
            logger.info(f"Loading model from {filepath}...")
            
            checkpoint = torch.load(filepath, map_location=device)
            
            # Create model
            model_config = checkpoint.get('config', config)['model']
            model = EEGNet(
                n_classes=model_config['n_classes'],
                n_channels=model_config['n_channels'],
                n_samples=model_config['n_samples'],
                F1=model_config['F1'],
                D=model_config['D'],
                F2=model_config['F2'],
                dropout=model_config['dropout']
            )
            
            # Load weights
            model.load_state_dict(checkpoint['model_state_dict'])
            model.to(device)
            model.eval()
            
            logger.info(f"✓ Model loaded successfully")
            logger.info(f"  Epoch: {checkpoint.get('epoch', 'N/A')}")
            logger.info(f"  Metrics: {checkpoint.get('metrics', {})}")
            
            return model, checkpoint
            
        except Exception as e:
            raise ModelLoadError(f"Failed to load model: {e}")
    
    @staticmethod
    def get_latest_model(config):
        """
        Get path to the most recently saved model.
        
        Args:
            config (dict): Configuration dictionary
        
        Returns:
            Path: Path to latest model
        """
        try:
            save_dir = Path(config['paths']['saved_models'])
            
            if not save_dir.exists():
                raise ModelNotFoundError(f"Model directory not found: {save_dir}")
            
            model_files = list(save_dir.glob("*.pth"))
            
            if len(model_files) == 0:
                raise ModelNotFoundError(f"No model files found in {save_dir}")
            
            # Get most recent file
            latest_model = max(model_files, key=lambda p: p.stat().st_mtime)
            
            logger.info(f"Latest model: {latest_model}")
            
            return latest_model
            
        except Exception as e:
            raise ModelNotFoundError(f"Failed to find latest model: {e}")


if __name__ == "__main__":
    from ..utils.signal_utils import load_config
    
    config = load_config()
    
    # Test model creation and saving
    model = EEGNet(
        n_classes=config['model']['n_classes'],
        n_channels=config['model']['n_channels'],
        n_samples=config['model']['n_samples']
    )
    
    optimizer = torch.optim.Adam(model.parameters())
    
    # Save test model
    filepath = ModelLoader.save_model(
        model, optimizer, epoch=0,
        metrics={'accuracy': 0.85, 'loss': 0.45},
        config=config,
        filename="test_model.pth"
    )
    
    # Load test model
    loaded_model, checkpoint = ModelLoader.load_model(filepath, config)
    print(f"\nLoaded model metrics: {checkpoint['metrics']}")
