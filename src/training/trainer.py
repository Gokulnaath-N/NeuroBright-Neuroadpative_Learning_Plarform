"""Model training module."""

import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torch.optim.lr_scheduler import CosineAnnealingLR
from pathlib import Path
import numpy as np
from tqdm import tqdm

from ..utils.logger import get_logger
from ..utils.exceptions import DatasetError
from ..data.dataset import EEGDataset
from ..data.preprocessor import SignalPreprocessor
from ..models.eegnet import EEGNet
from ..models.model_loader import ModelLoader

logger = get_logger(__name__)


class ModelTrainer:
    """Train EEGNet model on EEG data."""
    
    def __init__(self, config):
        """
        Initialize trainer.
        
        Args:
            config (dict): Configuration dictionary
        """
        self.config = config
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        logger.info(f"Initialized ModelTrainer on device: {self.device}")
        
        self.model = None
        self.train_loader = None
        self.val_loader = None
        self.optimizer = None
        self.scheduler = None
        self.criterion = None
        
        self.best_val_acc = 0.0
        self.history = {'train_loss': [], 'train_acc': [], 'val_loss': [], 'val_acc': []}
    
    def prepare_data(self):
        """Load and prepare dataset."""
        try:
            logger.info("Preparing dataset...")
            
            processed_dir = Path(self.config['paths']['processed_data'])
            
            # Check if processed data exists
            if not (processed_dir / "X_windows.npy").exists():
                logger.info("Processed data not found. Running preprocessor...")
                preprocessor = SignalPreprocessor(self.config)
                preprocessor.process_full_dataset()
            
            # Load dataset
            dataset = EEGDataset.from_processed_dir(processed_dir)
            
            # Split into train and validation
            train_dataset, val_dataset = dataset.split(
                val_ratio=self.config['training']['val_split'],
                random_seed=self.config['training']['random_seed']
            )
            
            # Create data loaders
            batch_size = self.config['training']['batch_size']
            
            self.train_loader = DataLoader(
                train_dataset,
                batch_size=batch_size,
                shuffle=True,
                num_workers=0
            )
            
            self.val_loader = DataLoader(
                val_dataset,
                batch_size=batch_size,
                shuffle=False,
                num_workers=0
            )
            
            logger.info(f"✓ Data prepared: train={len(train_dataset)}, val={len(val_dataset)}")
            
            # Get class weights for imbalanced data
            class_weights = dataset.get_class_weights()
            if class_weights is not None:
                self.criterion = nn.CrossEntropyLoss(weight=class_weights.to(self.device))
            else:
                self.criterion = nn.CrossEntropyLoss()
            
        except Exception as e:
            raise DatasetError(f"Failed to prepare data: {e}")
    
    def build_model(self):
        """Build EEGNet model."""
        model_config = self.config['model']
        
        self.model = EEGNet(
            n_classes=model_config['n_classes'],
            n_channels=model_config['n_channels'],
            n_samples=model_config['n_samples'],
            F1=model_config['F1'],
            D=model_config['D'],
            F2=model_config['F2'],
            dropout=model_config['dropout']
        )
        
        self.model.to(self.device)
        
        # Print model info
        info = self.model.get_model_info()
        logger.info(f"Model built: {info['total_params']} parameters")
    
    def setup_optimizer(self):
        """Setup optimizer and scheduler."""
        train_config = self.config['training']
        
        self.optimizer = torch.optim.Adam(
            self.model.parameters(),
            lr=train_config['learning_rate'],
            weight_decay=train_config['weight_decay']
        )
        
        if train_config['scheduler'] == 'cosine':
            self.scheduler = CosineAnnealingLR(
                self.optimizer,
                T_max=train_config['epochs']
            )
        
        logger.info(f"Optimizer: Adam, LR={train_config['learning_rate']}")
    
    def train_epoch(self):
        """Train for one epoch."""
        self.model.train()
        
        running_loss = 0.0
        correct = 0
        total = 0
        
        pbar = tqdm(self.train_loader, desc="Training")
        
        for inputs, labels in pbar:
            inputs, labels = inputs.to(self.device), labels.to(self.device)
            
            self.optimizer.zero_grad()
            
            outputs = self.model(inputs)
            loss = self.criterion(outputs, labels)
            
            loss.backward()
            self.optimizer.step()
            
            running_loss += loss.item()
            _, predicted = outputs.max(1)
            total += labels.size(0)
            correct += predicted.eq(labels).sum().item()
            
            pbar.set_postfix({'loss': loss.item(), 'acc': 100. * correct / total})
        
        epoch_loss = running_loss / len(self.train_loader)
        epoch_acc = 100. * correct / total
        
        return epoch_loss, epoch_acc
    
    def validate(self):
        """Validate model."""
        self.model.eval()
        
        running_loss = 0.0
        correct = 0
        total = 0
        
        with torch.no_grad():
            for inputs, labels in self.val_loader:
                inputs, labels = inputs.to(self.device), labels.to(self.device)
                
                outputs = self.model(inputs)
                loss = self.criterion(outputs, labels)
                
                running_loss += loss.item()
                _, predicted = outputs.max(1)
                total += labels.size(0)
                correct += predicted.eq(labels).sum().item()
        
        val_loss = running_loss / len(self.val_loader)
        val_acc = 100. * correct / total
        
        return val_loss, val_acc
    
    def train(self):
        """Run full training loop."""
        logger.info("Starting training...")
        
        # Prepare data
        if self.train_loader is None:
            self.prepare_data()
        
        # Build model
        self.build_model()
        
        # Setup optimizer
        self.setup_optimizer()
        
        epochs = self.config['training']['epochs']
        patience = self.config['training']['patience']
        patience_counter = 0
        
        for epoch in range(epochs):
            logger.info(f"\nEpoch {epoch+1}/{epochs}")
            
            # Train
            train_loss, train_acc = self.train_epoch()
            
            # Validate
            val_loss, val_acc = self.validate()
            
            # Update scheduler
            if self.scheduler:
                self.scheduler.step()
            
            # Log metrics
            logger.info(f"Train Loss: {train_loss:.4f}, Train Acc: {train_acc:.2f}%")
            logger.info(f"Val Loss: {val_loss:.4f}, Val Acc: {val_acc:.2f}%")
            
            # Save history
            self.history['train_loss'].append(train_loss)
            self.history['train_acc'].append(train_acc)
            self.history['val_loss'].append(val_loss)
            self.history['val_acc'].append(val_acc)
            
            # Save best model
            if val_acc > self.best_val_acc:
                self.best_val_acc = val_acc
                patience_counter = 0
                
                metrics = {
                    'train_loss': train_loss,
                    'train_acc': train_acc,
                    'val_loss': val_loss,
                    'val_acc': val_acc
                }
                
                ModelLoader.save_model(
                    self.model, self.optimizer, epoch, metrics, self.config,
                    filename="eegnet_best.pth"
                )
                
                logger.info(f"✓ New best model saved! Val Acc: {val_acc:.2f}%")
            else:
                patience_counter += 1
                
                if patience_counter >= patience:
                    logger.info(f"Early stopping triggered after {epoch+1} epochs")
                    break
        
        logger.info(f"\n✓ Training complete! Best Val Acc: {self.best_val_acc:.2f}%")
        
        return self.history


if __name__ == "__main__":
    from ..utils.signal_utils import load_config
    
    config = load_config()
    trainer = ModelTrainer(config)
    
    history = trainer.train()
    
    print(f"\nFinal Results:")
    print(f"  Best Val Accuracy: {trainer.best_val_acc:.2f}%")
