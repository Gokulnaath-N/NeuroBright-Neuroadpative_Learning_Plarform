"""Hyperparameter tuning with Optuna."""

import torch
import torch.nn as nn
from torch.utils.data import DataLoader
import optuna
from pathlib import Path

from ..utils.logger import get_logger
from ..data.dataset import EEGDataset
from ..data.preprocessor import SignalPreprocessor
from ..models.eegnet import EEGNet

logger = get_logger(__name__)


class HyperparameterTuner:
    """Hyperparameter optimization using Optuna."""
    
    def __init__(self, config):
        """
        Initialize tuner.
        
        Args:
            config (dict): Configuration dictionary
        """
        self.config = config
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        logger.info(f"Initialized HyperparameterTuner on device: {self.device}")
        
        # Load dataset
        self._prepare_data()
    
    def _prepare_data(self):
        """Load and prepare dataset."""
        processed_dir = Path(self.config['paths']['processed_data'])
        
        if not (processed_dir / "X_windows.npy").exists():
            logger.info("Processed data not found. Running preprocessor...")
            preprocessor = SignalPreprocessor(self.config)
            preprocessor.process_full_dataset()
        
        dataset = EEGDataset.from_processed_dir(processed_dir)
        
        self.train_dataset, self.val_dataset = dataset.split(
            val_ratio=self.config['training']['val_split'],
            random_seed=self.config['training']['random_seed']
        )
        
        logger.info(f"Data prepared: train={len(self.train_dataset)}, val={len(self.val_dataset)}")
    
    def objective(self, trial):
        """
        Optuna objective function.
        
        Args:
            trial (optuna.Trial): Optuna trial object
        
        Returns:
            float: Validation accuracy
        """
        # Suggest hyperparameters
        F1 = trial.suggest_int('F1', 4, 16, step=4)
        D = trial.suggest_int('D', 1, 4)
        F2 = trial.suggest_int('F2', 8, 32, step=8)
        dropout = trial.suggest_float('dropout', 0.3, 0.7)
        lr = trial.suggest_loguniform('lr', 1e-4, 1e-2)
        batch_size = trial.suggest_categorical('batch_size', [16, 32, 64])
        
        logger.info(f"\nTrial {trial.number}: F1={F1}, D={D}, F2={F2}, "
                   f"dropout={dropout:.3f}, lr={lr:.5f}, batch_size={batch_size}")
        
        # Create data loaders
        train_loader = DataLoader(
            self.train_dataset,
            batch_size=batch_size,
            shuffle=True,
            num_workers=0
        )
        
        val_loader = DataLoader(
            self.val_dataset,
            batch_size=batch_size,
            shuffle=False,
            num_workers=0
        )
        
        # Create model
        model = EEGNet(
            n_classes=self.config['model']['n_classes'],
            n_channels=self.config['model']['n_channels'],
            n_samples=self.config['model']['n_samples'],
            F1=F1,
            D=D,
            F2=F2,
            dropout=dropout
        ).to(self.device)
        
        # Setup training
        optimizer = torch.optim.Adam(model.parameters(), lr=lr)
        criterion = nn.CrossEntropyLoss()
        
        # Train for limited epochs
        n_epochs = 10
        best_val_acc = 0.0
        
        for epoch in range(n_epochs):
            # Train
            model.train()
            for inputs, labels in train_loader:
                inputs, labels = inputs.to(self.device), labels.to(self.device)
                
                optimizer.zero_grad()
                outputs = model(inputs)
                loss = criterion(outputs, labels)
                loss.backward()
                optimizer.step()
            
            # Validate
            model.eval()
            correct = 0
            total = 0
            
            with torch.no_grad():
                for inputs, labels in val_loader:
                    inputs, labels = inputs.to(self.device), labels.to(self.device)
                    outputs = model(inputs)
                    _, predicted = outputs.max(1)
                    total += labels.size(0)
                    correct += predicted.eq(labels).sum().item()
            
            val_acc = 100. * correct / total
            best_val_acc = max(best_val_acc, val_acc)
            
            # Report intermediate value
            trial.report(val_acc, epoch)
            
            # Prune trial if not promising
            if trial.should_prune():
                raise optuna.TrialPruned()
        
        logger.info(f"Trial {trial.number} completed: Val Acc = {best_val_acc:.2f}%")
        
        return best_val_acc
    
    def optimize(self):
        """
        Run hyperparameter optimization.
        
        Returns:
            dict: Best hyperparameters
        """
        logger.info("Starting hyperparameter optimization...")
        
        study = optuna.create_study(
            direction=self.config['optuna']['direction'],
            pruner=optuna.pruners.MedianPruner()
        )
        
        study.optimize(
            self.objective,
            n_trials=self.config['optuna']['n_trials'],
            show_progress_bar=True
        )
        
        logger.info(f"\n{'='*60}")
        logger.info("Optimization Results:")
        logger.info(f"  Best trial: {study.best_trial.number}")
        logger.info(f"  Best value: {study.best_value:.2f}%")
        logger.info(f"  Best parameters:")
        for key, value in study.best_params.items():
            logger.info(f"    {key}: {value}")
        logger.info(f"{'='*60}\n")
        
        return study.best_params


if __name__ == "__main__":
    from ..utils.signal_utils import load_config
    
    config = load_config()
    tuner = HyperparameterTuner(config)
    
    best_params = tuner.optimize()
    
    print(f"\nBest hyperparameters: {best_params}")
