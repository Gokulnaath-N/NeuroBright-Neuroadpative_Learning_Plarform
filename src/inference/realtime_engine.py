"""Real-time EEG classification engine."""

import torch
import numpy as np
import time
from collections import deque

from ..utils.logger import get_logger
from ..utils.exceptions import InferenceError, ModelNotFoundError
from ..utils.signal_utils import notch_filter, bandpass_filter, normalize_window
from ..models.model_loader import ModelLoader
from ..data.collector import BrainDataCollector

logger = get_logger(__name__)


class RealtimeEngine:
    """Real-time brain state classification engine."""
    
    def __init__(self, config):
        """
        Initialize real-time engine.
        
        Args:
            config (dict): Configuration dictionary
        """
        self.config = config
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        self.model = None
        self.collector = None
        
        self.sample_rate = config['hardware']['sample_rate']
        self.n_channels = config['hardware']['n_channels']
        self.window_samples = config['windowing']['window_samples']
        self.class_names = config['model']['class_names']
        
        # Buffer for incoming samples
        self.buffer = deque(maxlen=self.window_samples)
        
        logger.info(f"Initialized RealtimeEngine on device: {self.device}")
    
    def load_model(self, model_path=None):
        """
        Load trained model.
        
        Args:
            model_path (str or Path, optional): Path to model file
        """
        try:
            if model_path is None:
                model_path = ModelLoader.get_latest_model(self.config)
            
            self.model, checkpoint = ModelLoader.load_model(
                model_path,
                self.config,
                device=self.device
            )
            
            logger.info("✓ Model loaded and ready for inference")
            
        except Exception as e:
            raise ModelNotFoundError(f"Failed to load model: {e}")
    
    def connect_hardware(self):
        """Connect to Arduino."""
        try:
            self.collector = BrainDataCollector(self.config)
            self.collector._connect()
            logger.info("✓ Connected to hardware")
        except Exception as e:
            raise InferenceError(f"Failed to connect to hardware: {e}")
    
    def preprocess_window(self, window):
        """
        Preprocess a window for inference.
        
        Args:
            window (np.ndarray): Raw window (window_samples, n_channels)
        
        Returns:
            torch.Tensor: Preprocessed window (1, n_channels, window_samples)
        """
        try:
            # Apply filters
            window = notch_filter(
                window,
                self.config['signal']['notch_freq'],
                self.sample_rate,
                self.config['signal']['notch_quality']
            )
            
            window = bandpass_filter(
                window,
                self.config['signal']['bandpass_low'],
                self.config['signal']['bandpass_high'],
                self.sample_rate,
                self.config['signal']['filter_order']
            )
            
            # Normalize
            window = normalize_window(window)
            
            # Transpose to (n_channels, window_samples)
            window = window.T
            
            # Convert to tensor and add batch dimension
            window_tensor = torch.FloatTensor(window).unsqueeze(0).to(self.device)
            
            return window_tensor
            
        except Exception as e:
            raise InferenceError(f"Preprocessing failed: {e}")
    
    def predict(self, window):
        """
        Predict brain state from window.
        
        Args:
            window (np.ndarray): Raw window (window_samples, n_channels)
        
        Returns:
            tuple: (predicted_class, probabilities, class_name)
        """
        try:
            # Preprocess
            window_tensor = self.preprocess_window(window)
            
            # Inference
            with torch.no_grad():
                outputs = self.model(window_tensor)
                probabilities = torch.softmax(outputs, dim=1)
                predicted_class = outputs.argmax(dim=1).item()
            
            probs = probabilities[0].cpu().numpy()
            class_name = self.class_names[predicted_class]
            
            return predicted_class, probs, class_name
            
        except Exception as e:
            raise InferenceError(f"Prediction failed: {e}")
    
    def run(self):
        """Run real-time classification loop."""
        try:
            if self.model is None:
                raise InferenceError("Model not loaded. Call load_model() first.")
            
            if self.collector is None:
                self.connect_hardware()
            
            logger.info("\n" + "="*60)
            logger.info("REAL-TIME BRAIN STATE CLASSIFICATION")
            logger.info("="*60)
            logger.info("Filling buffer...")
            
            # Fill initial buffer
            while len(self.buffer) < self.window_samples:
                sample = self.collector._read_sample()
                if sample is not None:
                    self.buffer.append(sample)
            
            logger.info("✓ Buffer filled. Starting classification...\n")
            
            prediction_count = 0
            state_counts = {name: 0 for name in self.class_names}
            
            while True:
                # Read new sample
                sample = self.collector._read_sample()
                
                if sample is not None:
                    self.buffer.append(sample)
                    
                    # Predict every N samples (sliding window)
                    if len(self.buffer) == self.window_samples:
                        window = np.array(self.buffer)
                        
                        predicted_class, probs, class_name = self.predict(window)
                        
                        prediction_count += 1
                        state_counts[class_name] += 1
                        
                        # Display prediction
                        prob_str = " | ".join([f"{name}: {p*100:.1f}%" 
                                              for name, p in zip(self.class_names, probs)])
                        
                        logger.info(f"[{prediction_count:04d}] State: {class_name.upper():10s} | {prob_str}")
                        
                        # Show statistics every 50 predictions
                        if prediction_count % 50 == 0:
                            logger.info("\n" + "-"*60)
                            logger.info("Statistics:")
                            for name, count in state_counts.items():
                                percentage = (count / prediction_count) * 100
                                logger.info(f"  {name}: {count} ({percentage:.1f}%)")
                            logger.info("-"*60 + "\n")
                
                time.sleep(0.01)  # Small delay to prevent CPU overload
                
        except KeyboardInterrupt:
            logger.info("\n\nStopping real-time inference...")
            
            # Final statistics
            logger.info("\n" + "="*60)
            logger.info("FINAL STATISTICS")
            logger.info("="*60)
            logger.info(f"Total predictions: {prediction_count}")
            for name, count in state_counts.items():
                percentage = (count / prediction_count * 100) if prediction_count > 0 else 0
                logger.info(f"  {name}: {count} ({percentage:.1f}%)")
            logger.info("="*60)
            
        finally:
            if self.collector:
                self.collector._disconnect()


if __name__ == "__main__":
    from ..utils.signal_utils import load_config
    
    config = load_config()
    engine = RealtimeEngine(config)
    
    engine.load_model()
    engine.run()
