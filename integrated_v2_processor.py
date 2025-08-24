"""
Integrated V2 Emotional Processing System
Combines emotional_engine_v2 with neurological memory
"""

from typing import List, Tuple, Dict, Any, Optional
import numpy as np
from dataclasses import dataclass
import logging

# Import V2 engine directly
from emotional_engine_v2 import (
    PhenomenologicalMemoryEngine,
    apply_phenomenological_transformation
)

# Import custom emotions
from custom_emotional_territories import (
    apply_custom_emotion,
    CUSTOM_EMOTIONS,
    discover_emotion_between
)

# Import neurological engine for time-based processing
from neurological_memory_engine import process_with_neurological_engine
from entropy_memory_engine import ENTROPY_ENGINE
from output_guarantee_system import enforce_output_guarantees, ProtocolPurityRules

logger = logging.getLogger(__name__)

class IntegratedV2Processor:
    """
    Unified processor using V2 engine for all emotional transformations
    """
    
    def __init__(self):
        self.v2_engine = PhenomenologicalMemoryEngine()
        self.custom_emotions = CUSTOM_EMOTIONS
        self.original_strokes_cache = {}  # Cache original strokes for guarantee system
        logger.info("V2 Processor initialized with output guarantees")
    
    def process_emotion(self, 
                        strokes: List[List[Tuple[float, float]]],
                        emotion: str,
                        intensity: float,
                        time_hours: float = 0,
                        use_custom: bool = True) -> Tuple[List[List[Tuple[float, float]]], Dict[str, Any]]:
        """
        Process strokes with V2 engine or custom emotions
        
        Args:
            strokes: Input strokes
            emotion: Emotion name (standard or custom)
            intensity: Emotion intensity (0-1)
            time_hours: Time since memory formation
            use_custom: Whether to check for custom emotions
        
        Returns:
            Tuple of (transformed_strokes, metadata)
        """
        
        # Check if it's a custom emotion
        if use_custom and emotion in self.custom_emotions:
            logger.info(f"Using custom emotion: {emotion}")
            return apply_custom_emotion(strokes, emotion, intensity)
        
        # Check for hybrid emotions (emotion1+emotion2)
        if use_custom and '+' in emotion:
            emotion1, emotion2 = emotion.split('+')[:2]
            if emotion1 in self.custom_emotions and emotion2 in self.custom_emotions:
                logger.info(f"Creating hybrid: {emotion1} × {emotion2}")
                result, name = discover_emotion_between(
                    emotion1, emotion2, strokes, intensity
                )
                return result, {'hybrid_emotion': name, 'intensity': intensity}
        
        # Use standard V2 phenomenological processing
        logger.info(f"Using V2 engine for: {emotion}")
        transformed = apply_phenomenological_transformation(
            strokes, emotion, intensity, time_hours
        )
        
        # Get narrative metadata
        narrative = self.v2_engine.get_narrative(emotion, intensity)
        
        metadata = {
            'engine': 'v2',
            'emotion': emotion,
            'intensity': intensity,
            'time_hours': time_hours,
            'narrative': narrative
        }
        
        return transformed, metadata
    
    def process_with_time_stages(self,
                                 strokes: List[List[Tuple[float, float]]],
                                 emotion: str,
                                 intensity: float,
                                 time_stages: List[float],
                                 use_entropy: bool = True) -> Tuple[List[List], Dict]:
        """
        Process through multiple time stages with output guarantees
        IMPORTANT: Each stage builds on the SAME base transformation for continuity
        """
        results = []
        narratives = []
        
        # Cache original strokes for guarantee system
        cache_key = f"{emotion}_{intensity}"
        self.original_strokes_cache[cache_key] = strokes
        
        # CRITICAL: Apply base emotional transformation ONCE
        # This ensures all stages tell the same story
        base_transformed, base_meta = self.process_emotion(
            strokes, emotion, intensity, 0  # Always use time=0 for base
        )
        
        # Now apply time-based degradation to the SAME base
        for time_hours in time_stages:
            # Start with base transformation for continuity
            stage_strokes = [stroke[:] for stroke in base_transformed]  # Deep copy
            
            # Apply progressive degradation based on time
            decay_factor = max(0.1, 1.0 - (time_hours / 200))
            
            # Degrade the base transformation progressively
            if time_hours > 0:
                degraded = []
                for stroke in stage_strokes:
                    if len(stroke) > 2:
                        # Progressive point reduction
                        keep_ratio = decay_factor
                        num_keep = max(2, int(len(stroke) * keep_ratio))
                        
                        # Keep evenly spaced points for continuity
                        indices = np.linspace(0, len(stroke)-1, num_keep, dtype=int)
                        degraded_stroke = [stroke[i] for i in indices]
                        
                        # Add slight drift for organic decay
                        drift = time_hours * 0.1
                        degraded_stroke = [
                            (p[0] + np.random.normal(0, drift), 
                             p[1] + np.random.normal(0, drift))
                            for p in degraded_stroke
                        ]
                        degraded.append(degraded_stroke)
                    else:
                        degraded.append(stroke)
                stage_strokes = degraded
            
            meta = base_meta.copy()
            meta['time_hours'] = time_hours
            meta['decay_factor'] = decay_factor
            
            # Apply entropy if requested (with protection against infinite loops)
            # SKIP entropy for euphoria to prevent freezing
            if use_entropy and time_hours > 0 and emotion != 'euphoria':
                entropy_level = min(time_hours / 24, 1.0)  # Scale entropy with time
                try:
                    stage_strokes = ENTROPY_ENGINE.entropy_driven_transformation(
                        stage_strokes, entropy_level
                    )
                    meta['entropy_applied'] = entropy_level
                except Exception as e:
                    logger.warning(f"Entropy processing failed for {emotion}: {e}")
                    # Continue without entropy rather than failing
                    meta['entropy_applied'] = 0
            elif emotion == 'euphoria':
                # For euphoria, use simpler degradation
                meta['entropy_applied'] = 0
                logger.info("Skipping entropy for euphoria to prevent freezing")
            
            # CRITICAL: Apply output guarantees to ensure meaningful output
            stage_strokes = enforce_output_guarantees(
                stage_strokes, 
                time_hours, 
                emotion,
                self.original_strokes_cache.get(cache_key, strokes)
            )
            
            # Validate output meets stage requirements
            valid, validation_msg = ProtocolPurityRules.validate_stage_output(
                stage_strokes, time_hours
            )
            
            if not valid:
                logger.warning(f"Stage {time_hours}h failed validation: {validation_msg}")
                # Apply additional reinforcement
                stage_strokes = self._reinforce_output(
                    stage_strokes, time_hours, emotion, strokes
                )
            
            meta['output_guaranteed'] = True
            meta['validation'] = validation_msg
            meta['stage_character'] = ProtocolPurityRules.get_stage_character(time_hours)
            
            results.append(stage_strokes)
            narratives.append(meta)
        
        metadata = {
            'stages': len(results),
            'time_stages': time_stages,
            'narratives': narratives,
            'engine': 'v2_integrated',
            'output_guaranteed': True
        }
        
        return results, metadata
    
    def _reinforce_output(self, 
                         strokes: List[List[Tuple[float, float]]], 
                         time_hours: float,
                         emotion: str,
                         original: List[List[Tuple[float, float]]]) -> List[List[Tuple[float, float]]]:
        """
        Emergency reinforcement when output is too sparse
        This maintains artistic integrity while ensuring visibility
        """
        import numpy as np
        
        # Different reinforcement strategies based on time
        if time_hours <= 6:
            # Early stages: add trembling echoes
            reinforced = list(strokes)
            for orig_stroke in original[:2]:  # Use first 2 original strokes
                if len(orig_stroke) > 5:
                    echo = []
                    for i in range(0, len(orig_stroke), 3):
                        if i < len(orig_stroke):
                            p = orig_stroke[i]
                            tremor = np.random.normal(0, 3)
                            echo.append((p[0] + tremor, p[1] + tremor))
                    if len(echo) > 3:
                        reinforced.append(echo)
            return reinforced
            
        elif time_hours <= 24:
            # Mid stages: add memory fragments
            reinforced = list(strokes)
            # Extract key points from original
            for orig_stroke in original:
                if len(orig_stroke) > 10:
                    # Sample key points (peaks, turns)
                    fragment = []
                    for i in range(0, len(orig_stroke), len(orig_stroke)//5):
                        if i < len(orig_stroke):
                            p = orig_stroke[i]
                            drift = time_hours * 0.5
                            fragment.append((
                                p[0] + np.random.uniform(-drift, drift),
                                p[1] + np.random.uniform(-drift, drift)
                            ))
                    if len(fragment) > 2:
                        reinforced.append(fragment)
            return reinforced
            
        else:
            # Late stages: add ghost traces
            reinforced = list(strokes)
            # Create minimal ghost representation
            if original:
                # Find bounding box of original
                all_points = [p for s in original for p in s]
                if all_points:
                    xs = [p[0] for p in all_points]
                    ys = [p[1] for p in all_points]
                    cx, cy = np.mean(xs), np.mean(ys)
                    
                    # Create circular ghost trace around memory center
                    ghost = []
                    for angle in np.linspace(0, 2*np.pi, 8):
                        r = 30 + np.random.uniform(-10, 10)
                        ghost.append((
                            cx + r * np.cos(angle),
                            cy + r * np.sin(angle)
                        ))
                    reinforced.append(ghost[:5])  # Incomplete circle = fading memory
            
            return reinforced

# Global processor instance
_processor = None

def get_v2_processor():
    """Get or create V2 processor instance"""
    global _processor
    if _processor is None:
        _processor = IntegratedV2Processor()
    return _processor

def process_with_v2(strokes: List[List[Tuple[float, float]]],
                    emotion: str,
                    intensity: float,
                    time_hours: float = 0) -> Tuple[List[List[Tuple[float, float]]], Dict[str, Any]]:
    """
    Main entry point for V2 processing
    """
    processor = get_v2_processor()
    return processor.process_emotion(strokes, emotion, intensity, time_hours)

def process_with_v2_stages(strokes: List[List[Tuple[float, float]]],
                           emotion: str,
                           intensity: float,
                           time_stages: List[float],
                           use_entropy: bool = True) -> Tuple[List[List], Dict]:
    """
    Process with time stages using V2
    """
    processor = get_v2_processor()
    return processor.process_with_time_stages(
        strokes, emotion, intensity, time_stages, use_entropy
    )

# Compatibility wrapper for neurological engine calls
def process_with_neurological_engine(strokes, emotion, intensity, randomness=0.5, 
                                    time_stages=None, use_entropy=True):
    """
    Compatibility wrapper that redirects to V2
    Note: randomness parameter is ignored in V2 (kept for compatibility)
    """
    logger.info("Redirecting neurological engine call to V2")
    if time_stages is None:
        time_stages = [0, 6, 24, 168]
    return process_with_v2_stages(strokes, emotion, intensity, time_stages, use_entropy)

if __name__ == "__main__":
    # Test the integrated processor
    print("Testing Integrated V2 Processor")
    print("-" * 50)
    
    test_strokes = [[(i*10, 100 + 20*np.sin(i*0.3)) for i in range(20)]]
    
    # Test standard emotion
    result, meta = process_with_v2(test_strokes, "anxiety", 0.7, 24)
    print(f"Standard emotion: {len(result)} strokes")
    print(f"Metadata: {meta.get('engine')}")
    
    # Test custom emotion
    result, meta = process_with_v2(test_strokes, "temporal_vertigo", 0.8)
    print(f"Custom emotion: {len(result)} strokes") 
    print(f"Description: {meta.get('description')}")
    
    # Test with stages
    results, meta = process_with_v2_stages(
        test_strokes, "phantom_touch", 0.6, [0, 24, 168]
    )
    print(f"Time stages: {len(results)} stages")
    print(f"Final stage: {len(results[-1])} strokes")
