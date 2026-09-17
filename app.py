"""Main entry point for NeuroBright application."""

import argparse
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.utils.logger import get_logger, log_section_header
from src.utils.exceptions import *
from src.utils.signal_utils import load_config


def print_banner(mode):
    """Print startup banner."""
    banner = """
    ╔═══════════════════════════════════════════════════════════════╗
    ║                                                               ║
    ║              🧠  NEUROBRIGHT  ✨                             ║
    ║                                                               ║
    ║        Neuroadaptive Learning Platform                        ║
    ║        Real-Time EEG Brain State Classification               ║
    ║                                                               ║
    ╚═══════════════════════════════════════════════════════════════╝
    """
    print(banner)
    print(f"    Mode: {mode.upper()}")
    print(f"    {'=' * 63}\n")


def mode_test(config, logger):
    """Test hardware connection."""
    log_section_header("Hardware Connection Test")
    
    try:
        from src.data.collector import BrainDataCollector
        
        collector = BrainDataCollector(config)
        logger.info("Initializing connection to Arduino...")
        
        if collector.test_connection():
            logger.info("✓ Hardware connection successful!")
            logger.info("✓ Signal acquisition working")
            logger.info("✓ Ready for data collection")
            return True
        else:
            logger.error("✗ Hardware connection failed")
            return False
            
    except Exception as e:
        logger.error(f"Hardware test failed: {e}")
        raise


def mode_collect(config, logger):
    """Run data collection session."""
    log_section_header("Data Collection Session")
    
    try:
        from src.data.collector import BrainDataCollector
        
        collector = BrainDataCollector(config)
        logger.info("Starting full data collection session...")
        logger.info("This will record all 3 brain states (Focused, Drowsy, Stressed)")
        logger.info("Total duration: ~21 minutes + breaks\n")
        
        collector.run_full_collection_session()
        
        logger.info("✓ Data collection complete!")
        logger.info(f"✓ Files saved to {config['paths']['raw_data']}")
        
    except Exception as e:
        logger.error(f"Data collection failed: {e}")
        raise


def mode_train(config, logger):
    """Run model training."""
    log_section_header("Model Training")
    
    try:
        from src.training.trainer import ModelTrainer
        
        logger.info("Initializing model trainer...")
        trainer = ModelTrainer(config)
        
        logger.info("Loading and preprocessing data...")
        trainer.prepare_data()
        
        logger.info("Starting training...")
        trainer.train()
        
        logger.info("✓ Training complete!")
        logger.info(f"✓ Model saved to {config['paths']['saved_models']}")
        
    except Exception as e:
        logger.error(f"Training failed: {e}")
        raise


def mode_tune(config, logger):
    """Run hyperparameter tuning with Optuna."""
    log_section_header("Hyperparameter Tuning")
    
    try:
        from src.training.hyperparameter_tuner import HyperparameterTuner
        
        logger.info("Initializing Optuna hyperparameter tuner...")
        tuner = HyperparameterTuner(config)
        
        logger.info(f"Running {config['optuna']['n_trials']} trials...")
        best_params = tuner.optimize()
        
        logger.info("✓ Hyperparameter tuning complete!")
        logger.info(f"✓ Best parameters: {best_params}")
        
    except Exception as e:
        logger.error(f"Hyperparameter tuning failed: {e}")
        raise


def mode_infer(config, logger):
    """Run real-time inference."""
    log_section_header("Real-Time Inference")
    
    try:
        from src.inference.realtime_engine import RealtimeEngine
        
        logger.info("Initializing real-time inference engine...")
        engine = RealtimeEngine(config)
        
        logger.info("Loading trained model...")
        engine.load_model()
        
        logger.info("Starting real-time classification...")
        logger.info("Press Ctrl+C to stop\n")
        
        engine.run()
        
    except KeyboardInterrupt:
        logger.info("\n✓ Inference stopped by user")
    except Exception as e:
        logger.error(f"Inference failed: {e}")
        raise


def main():
    """Main application entry point."""
    parser = argparse.ArgumentParser(
        description="NeuroBright: Neuroadaptive Learning Platform",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python app.py --mode test      Test hardware connection
  python app.py --mode collect   Collect training data
  python app.py --mode train     Train the model
  python app.py --mode tune      Hyperparameter optimization
  python app.py --mode infer     Real-time inference
        """
    )
    
    parser.add_argument(
        '--mode',
        type=str,
        required=True,
        choices=['test', 'collect', 'train', 'tune', 'infer'],
        help='Operation mode'
    )
    
    args = parser.parse_args()
    
    # Print banner
    print_banner(args.mode)
    
    # Initialize logger
    logger = get_logger(__name__)
    
    try:
        # Load configuration
        logger.info("Loading configuration...")
        config = load_config()
        logger.info("✓ Configuration loaded successfully\n")
        
        # Execute selected mode
        mode_functions = {
            'test': mode_test,
            'collect': mode_collect,
            'train': mode_train,
            'tune': mode_tune,
            'infer': mode_infer
        }
        
        mode_functions[args.mode](config, logger)
        
        logger.info("\n✓ Operation completed successfully!")
        
    except ConfigurationError as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)
    except HardwareConnectionError as e:
        logger.error(f"Hardware error: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        logger.exception("Full traceback:")
        sys.exit(1)


if __name__ == "__main__":
    main()
