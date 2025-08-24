"""
Simplified Neurological Engine for V5
Based on neuroscience principles
"""

import numpy as np
from typing import List, Tuple, Dict, Any
import logging

logger = logging.getLogger(__name__)

class NeurologicalEngine:
    """
    Memory transformation based on neuroscience
    """
    
    def __init__(self):
        self.rng = np.random.RandomState(None)
        logger.info("NeurologicalEngine initialized")
    
    def apply_hebbian_learning(
        self,
        strokes: List[List[Tuple[float, float]]],
        strength: float = 0.5
    ) -> List[List[Tuple[float, float]]]:
        """
        Apply Hebbian learning: neurons that fire together wire together
        Strengthens frequently used pathways
        """
        if not strokes:
            return strokes
        
        result = []
        for stroke in strokes:
            if len(stroke) < 3:
                result.append(stroke)
                continue
            
            points = np.array(stroke)
            
            # Strengthen connections between nearby points
            for i in range(1, len(points) - 1):
                prev_dist = np.linalg.norm(points[i] - points[i-1])
                next_dist = np.linalg.norm(points[i+1] - points[i])
                
                if prev_dist < 10 and next_dist < 10:  # Strong connection
                    # Pull points slightly closer
                    points[i] = points[i] * (1 - strength * 0.1) + \
                               (points[i-1] + points[i+1]) / 2 * (strength * 0.1)
            
            result.append([(x, y) for x, y in points])
        
        return result
    
    def apply_forgetting_curve(
        self,
        strokes: List[List[Tuple[float, float]]],
        time_hours: float
    ) -> List[List[Tuple[float, float]]]:
        """
        Apply Ebbinghaus forgetting curve
        Memory decays exponentially over time
        """
        if not strokes or time_hours <= 0:
            return strokes
        
        # Calculate retention rate
        retention = np.exp(-time_hours / 24.0)  # Half-life of 24 hours
        
        result = []
        for stroke in strokes:
            if len(stroke) < 2:
                result.append(stroke)
                continue
            
            # Randomly drop points based on retention
            kept_points = []
            for point in stroke:
                if self.rng.random() < retention:
                    kept_points.append(point)
            
            # Ensure at least 2 points remain
            if len(kept_points) < 2 and len(stroke) >= 2:
                kept_points = [stroke[0], stroke[-1]]
            
            if kept_points:
                result.append(kept_points)
        
        return result
    
    def apply_attention_saccades(
        self,
        strokes: List[List[Tuple[float, float]]],
        focus_points: int = 3
    ) -> List[List[Tuple[float, float]]]:
        """
        Apply attention saccades - eye movement patterns
        Memory emphasizes focal points
        """
        if not strokes:
            return strokes
        
        result = []
        for stroke in strokes:
            if len(stroke) <= focus_points:
                result.append(stroke)
                continue
            
            points = np.array(stroke)
            
            # Find points of maximum curvature (attention points)
            curvatures = []
            for i in range(1, len(points) - 1):
                v1 = points[i] - points[i-1]
                v2 = points[i+1] - points[i]
                angle = np.arccos(np.clip(np.dot(v1, v2) / 
                                         (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-10),
                                         -1, 1))
                curvatures.append(angle)
            
            # Keep points with high curvature
            if curvatures:
                threshold = np.percentile(curvatures, 70)
                focal_indices = [0] + [i+1 for i, c in enumerate(curvatures) 
                                      if c > threshold] + [len(points)-1]
                focal_indices = sorted(set(focal_indices))
                
                focal_points = [points[i] for i in focal_indices]
                result.append([(x, y) for x, y in focal_points])
            else:
                result.append([(x, y) for x, y in points])
        
        return result