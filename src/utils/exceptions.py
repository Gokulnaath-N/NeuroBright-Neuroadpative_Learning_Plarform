"""Custom exceptions for NeuroBright with error codes and suggested fixes."""


class NeuroBrightBaseException(Exception):
    """Base exception for all NeuroBright errors."""
    
    def __init__(self, message, error_code, suggested_fix):
        self.message = message
        self.error_code = error_code
        self.suggested_fix = suggested_fix
        super().__init__(self.message)
    
    def __str__(self):
        return (f"\n[ERROR {self.error_code}] {self.message}\n"
                f"Suggested Fix: {self.suggested_fix}")


class HardwareConnectionError(NeuroBrightBaseException):
    """Arduino not found or disconnected."""
    
    def __init__(self, message="Failed to connect to Arduino"):
        super().__init__(
            message=message,
            error_code="HW001",
            suggested_fix="Check USB connection, verify COM port in config.yaml, ensure Arduino is powered on"
        )


class SignalQualityError(NeuroBrightBaseException):
    """Signal too noisy or flat."""
    
    def __init__(self, message="Signal quality below acceptable threshold"):
        super().__init__(
            message=message,
            error_code="SIG001",
            suggested_fix="Check electrode contact, apply conductive gel, reduce movement, check grounding"
        )


class ArtifactDetectedError(NeuroBrightBaseException):
    """Eye blink or movement contamination."""
    
    def __init__(self, message="Artifact detected in signal window"):
        super().__init__(
            message=message,
            error_code="SIG002",
            suggested_fix="Minimize eye blinks, reduce jaw clenching, stay still during recording"
        )


class ModelNotFoundError(NeuroBrightBaseException):
    """Saved model file missing."""
    
    def __init__(self, message="Model file not found"):
        super().__init__(
            message=message,
            error_code="MDL001",
            suggested_fix="Train a model first using: python app.py --mode train"
        )


class ModelLoadError(NeuroBrightBaseException):
    """Weights incompatible."""
    
    def __init__(self, message="Failed to load model weights"):
        super().__init__(
            message=message,
            error_code="MDL002",
            suggested_fix="Model architecture mismatch. Retrain model or check config.yaml parameters"
        )


class DataCollectionError(NeuroBrightBaseException):
    """Recording session failed."""
    
    def __init__(self, message="Data collection session failed"):
        super().__init__(
            message=message,
            error_code="DATA001",
            suggested_fix="Check hardware connection, ensure sufficient disk space, verify serial communication"
        )


class PreprocessingError(NeuroBrightBaseException):
    """Filter or windowing failed."""
    
    def __init__(self, message="Signal preprocessing failed"):
        super().__init__(
            message=message,
            error_code="DATA002",
            suggested_fix="Check signal parameters in config.yaml, ensure data format is correct"
        )


class InferenceError(NeuroBrightBaseException):
    """Real-time prediction failed."""
    
    def __init__(self, message="Real-time inference failed"):
        super().__init__(
            message=message,
            error_code="INF001",
            suggested_fix="Check model is loaded, verify input signal shape, ensure preprocessing is correct"
        )


class ConfigurationError(NeuroBrightBaseException):
    """config.yaml missing or invalid key."""
    
    def __init__(self, message="Configuration error"):
        super().__init__(
            message=message,
            error_code="CFG001",
            suggested_fix="Verify config/config.yaml exists and contains all required keys"
        )


class DatasetError(NeuroBrightBaseException):
    """Not enough data or wrong format."""
    
    def __init__(self, message="Dataset error"):
        super().__init__(
            message=message,
            error_code="DATA003",
            suggested_fix="Collect more training data, verify data format matches expected shape"
        )
