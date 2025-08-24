"""
Simplified Phenomenological Engine for V5
Based on Merleau-Ponty's embodied cognition
"""

import numpy as np
from typing import List, Tuple, Dict, Any
import logging
from .emotions import STANDARD_EMOTIONS

logger = logging.getLogger(__name__)

class PhenomenologicalEngine:
    """
    Memory transformation through embodied experience
    """
    
    def __init__(self):
        self.emotional_horizons = STANDARD_EMOTIONS
        self.rng = np.random.RandomState(None)
        logger.info("PhenomenologicalEngine initialized")
    
    def transform(
        self,
        strokes: List[List[Tuple[float, float]]],
        emotion: str,
        intensity: float,
        time_hours: float = 0
    ) -> List[List[Tuple[float, float]]]:
        """
        Transform strokes through phenomenological principles
        """
        if not strokes or emotion not in self.emotional_horizons:
            return strokes
        
        horizon = self.emotional_horizons[emotion]
        
        # Apply body schema transformation
        transformed = self._apply_body_schema(
            strokes, 
            horizon["body_schema"],
            intensity
        )
        
        # Apply temporal flow
        transformed = self._apply_temporal_flow(
            transformed,
            horizon["temporal_flow"],
            intensity,
            time_hours
        )
        
        # Apply spatial coherence
        coherence = horizon["spatial_coherence"]
        if coherence < 0.5:
            transformed = self._fragment_space(transformed, 1.0 - coherence)
        
        return transformed
    
    def _apply_body_schema(
        self,
        strokes: List[List[Tuple[float, float]]],
        schema: str,
        intensity: float
    ) -> List[List[Tuple[float, float]]]:
        """Apply embodied transformation based on body schema"""
        
        result = []
        for stroke in strokes:
            if len(stroke) < 2:
                result.append(stroke)
                continue
                
            points = np.array(stroke)
            
            if schema == "contracted":
                # Anxiety - pull inward
                center = np.mean(points, axis=0)
                points = center + (points - center) * (1.0 - intensity * 0.3)
                
            elif schema == "expanded":
                # Euphoria - expand outward
                center = np.mean(points, axis=0)
                points = center + (points - center) * (1.0 + intensity * 0.5)
                
            elif schema == "sinking":
                # Melancholy - downward pull
                points[:, 1] += intensity * 20 * np.linspace(0, 1, len(points))
                
            elif schema == "reaching":
                # Longing - stretch forward
                points[:, 0] += intensity * 10 * np.linspace(0, 1, len(points))
            
            result.append([(x, y) for x, y in points])
        
        return result
    
    def _apply_temporal_flow(
        self,
        strokes: List[List[Tuple[float, float]]],
        flow: str,
        intensity: float,
        time_hours: float
    ) -> List[List[Tuple[float, float]]]:
        """Apply temporal transformation"""
        
        result = []
        time_factor = 1.0 + time_hours / 168.0  # Week normalization
        
        for stroke in strokes:
            if len(stroke) < 2:
                result.append(stroke)
                continue
                
            points = np.array(stroke)
            
            if flow == "fragmented":
                # Break into pieces
                if len(points) > 5 and self.rng.random() < intensity * 0.5:
                    mid = len(points) // 2
                    result.append([(x, y) for x, y in points[:mid]])
                    result.append([(x, y) for x, y in points[mid:]])
                else:
                    result.append([(x, y) for x, y in points])
                    
            elif flow == "liquefied":
                # Smooth and flow
                if len(points) > 3:
                    for dim in range(2):
                        points[:, dim] = np.convolve(
                            points[:, dim],
                            np.ones(3)/3,
                            mode='same'
                        )
                result.append([(x, y) for x, y in points])
                
            elif flow == "accelerated":
                # Skip points (speed up)
                step = max(1, int(1 + intensity * 2))
                result.append([(x, y) for x, y in points[::step]])
                
            else:
                result.append([(x, y) for x, y in points])
        
        return result
    
    def _fragment_space(
        self,
        strokes: List[List[Tuple[float, float]]],
        fragmentation: float
    ) -> List[List[Tuple[float, float]]]:
        """Fragment spatial coherence"""
        
        result = []
        for stroke in strokes:
            if len(stroke) < 3 or self.rng.random() > fragmentation:
                result.append(stroke)
            else:
                # Break into fragments
                num_fragments = min(5, int(2 + fragmentation * 3))
                fragment_size = len(stroke) // num_fragments
                
                for i in range(num_fragments):
                    start = i * fragment_size
                    end = min((i + 1) * fragment_size, len(stroke))
                    if end - start > 1:
                        fragment = stroke[start:end]
                        # Add slight displacement
                        offset = self.rng.normal(0, fragmentation * 10, 2)
                        fragment = [(p[0] + offset[0], p[1] + offset[1]) 
                                  for p in fragment]
                        result.append(fragment)
        
        return result
    
    def get_narrative(self, emotion: str, intensity: float) -> str:
        """Get narrative description of transformation"""
        if emotion in self.emotional_horizons:
            base = self.emotional_horizons[emotion]["narrative"]
            if intensity > 0.7:
                return f"Intensely: {base}"
            elif intensity < 0.3:
                return f"Subtly: {base}"
            return base
        return "Memory transforms through unknown territories"