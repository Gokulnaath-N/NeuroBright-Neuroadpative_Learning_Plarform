"""Adaptive learning engine for personalized content delivery."""

import numpy as np
from ..utils.logger import get_logger

logger = get_logger(__name__)


class AdaptiveLearningEngine:
    """
    Adaptive learning engine that adjusts content difficulty based on brain state.
    
    This module will be expanded in future versions to include:
    - Content difficulty adjustment based on focus levels
    - Break recommendations when drowsiness detected
    - Stress management interventions
    - Personalized learning path optimization
    """
    
    def __init__(self, config):
        """
        Initialize adaptive learning engine.
        
        Args:
            config (dict): Configuration dictionary
        """
        self.config = config
        self.class_names = config['model']['class_names']
        
        # State history
        self.state_history = []
        self.max_history = 100
        
        # Thresholds for interventions
        self.drowsy_threshold = 0.6  # Probability threshold
        self.stressed_threshold = 0.6
        self.focus_threshold = 0.5
        
        logger.info("Initialized AdaptiveLearningEngine")
    
    def update_state(self, predicted_class, probabilities):
        """
        Update brain state history.
        
        Args:
            predicted_class (int): Predicted class index
            probabilities (np.ndarray): Class probabilities
        """
        self.state_history.append({
            'class': predicted_class,
            'probs': probabilities,
            'class_name': self.class_names[predicted_class]
        })
        
        # Keep only recent history
        if len(self.state_history) > self.max_history:
            self.state_history.pop(0)
    
    def get_current_state_summary(self):
        """
        Get summary of recent brain states.
        
        Returns:
            dict: State summary with percentages
        """
        if len(self.state_history) == 0:
            return None
        
        recent_states = [s['class'] for s in self.state_history[-20:]]
        
        summary = {}
        for i, name in enumerate(self.class_names):
            count = recent_states.count(i)
            percentage = (count / len(recent_states)) * 100
            summary[name] = percentage
        
        return summary
    
    def recommend_action(self):
        """
        Recommend action based on current brain state.
        
        Returns:
            str: Recommended action
        """
        if len(self.state_history) < 5:
            return "Collecting baseline data..."
        
        # Get recent state
        recent = self.state_history[-1]
        probs = recent['probs']
        
        # Check for drowsiness
        if probs[1] > self.drowsy_threshold:  # Drowsy class
            return "RECOMMENDATION: Take a 5-minute break. Stand up and stretch."
        
        # Check for stress
        if probs[2] > self.stressed_threshold:  # Stressed class
            return "RECOMMENDATION: Practice deep breathing. Reduce task complexity."
        
        # Check for good focus
        if probs[0] > self.focus_threshold:  # Focused class
            return "STATUS: Good focus detected. Continue current activity."
        
        return "STATUS: Monitoring brain state..."
    
    def adjust_difficulty(self, current_difficulty):
        """
        Adjust content difficulty based on brain state.
        
        Args:
            current_difficulty (int): Current difficulty level (1-10)
        
        Returns:
            int: Recommended difficulty level
        """
        summary = self.get_current_state_summary()
        
        if summary is None:
            return current_difficulty
        
        # Increase difficulty if highly focused
        if summary.get('focused', 0) > 70:
            return min(current_difficulty + 1, 10)
        
        # Decrease difficulty if drowsy or stressed
        if summary.get('drowsy', 0) > 50 or summary.get('stressed', 0) > 50:
            return max(current_difficulty - 1, 1)
        
        return current_difficulty
    
    def should_take_break(self):
        """
        Determine if user should take a break.
        
        Returns:
            bool: True if break recommended
        """
        summary = self.get_current_state_summary()
        
        if summary is None:
            return False
        
        # Recommend break if drowsy or stressed for extended period
        if summary.get('drowsy', 0) > 60 or summary.get('stressed', 0) > 60:
            return True
        
        return False


if __name__ == "__main__":
    from ..utils.signal_utils import load_config
    
    config = load_config()
    engine = AdaptiveLearningEngine(config)
    
    # Simulate state updates
    for i in range(10):
        predicted_class = np.random.randint(0, 3)
        probs = np.random.dirichlet(np.ones(3))
        
        engine.update_state(predicted_class, probs)
        
        recommendation = engine.recommend_action()
        print(f"Step {i+1}: {recommendation}")
