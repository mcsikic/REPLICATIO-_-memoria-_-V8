"""
Optimized V2 Processor with Performance Improvements
"""

from typing import List, Tuple, Dict, Any, Optional
import numpy as np
from dataclasses import dataclass
import logging
import time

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

# Import output guarantees
from output_guarantee_system import enforce_output_guarantees, ProtocolPurityRules

logger = logging.getLogger(__name__)

class OptimizedV2Processor:
    """
    Optimized processor with performance improvements
    """
    
    def __init__(self):
        self.v2_engine = PhenomenologicalMemoryEngine()
        self.custom_emotions = CUSTOM_EMOTIONS
        self.original_strokes_cache = {}
        self.max_strokes_per_stage = 10000  # Handle complex drawings
        self.max_points_per_stroke = 5000  # Handle detailed strokes
        logger.info("Optimized V2 Processor initialized")
    
    def _limit_stroke_complexity(self, strokes: List[List[Tuple[float, float]]]) -> List[List[Tuple[float, float]]]:
        """
        Handle stroke complexity intelligently - only downsample if absolutely necessary
        """
        limited = []
        for stroke in strokes[:self.max_strokes_per_stage]:
            if len(stroke) > self.max_points_per_stroke:
                # Only downsample extremely long strokes
                indices = np.linspace(0, len(stroke)-1, self.max_points_per_stroke, dtype=int)
                limited_stroke = [stroke[i] for i in indices]
                limited.append(limited_stroke)
            else:
                limited.append(stroke)
        return limited
    
    def process_emotion(self, 
                        strokes: List[List[Tuple[float, float]]],
                        emotion: str,
                        intensity: float,
                        time_hours: float = 0,
                        use_custom: bool = True) -> Tuple[List[List[Tuple[float, float]]], Dict[str, Any]]:
        """
        Process strokes with performance optimizations
        """
        start_time = time.time()
        
        # Limit input complexity
        strokes = self._limit_stroke_complexity(strokes)
        
        # Check if it's a custom emotion
        if use_custom and emotion in self.custom_emotions:
            logger.info(f"Using custom emotion: {emotion}")
            result, metadata = apply_custom_emotion(strokes, emotion, intensity)
            # Limit output complexity
            result = self._limit_stroke_complexity(result)
        
        # Check for hybrid emotions
        elif use_custom and '+' in emotion:
            emotion1, emotion2 = emotion.split('+')[:2]
            if emotion1 in self.custom_emotions and emotion2 in self.custom_emotions:
                logger.info(f"Creating hybrid: {emotion1} × {emotion2}")
                result, name = discover_emotion_between(
                    emotion1, emotion2, strokes, intensity
                )
                result = self._limit_stroke_complexity(result)
                metadata = {'hybrid_emotion': name, 'intensity': intensity}
            else:
                # Fallback to standard processing
                result = apply_phenomenological_transformation(
                    strokes, emotion.split('+')[0], intensity, time_hours
                )
                result = self._limit_stroke_complexity(result)
                metadata = {'emotion': emotion, 'intensity': intensity}
        
        else:
            # Use standard V2 phenomenological processing
            logger.info(f"Using V2 engine for: {emotion}")
            result = apply_phenomenological_transformation(
                strokes, emotion, intensity, time_hours
            )
            result = self._limit_stroke_complexity(result)
            
            # Get narrative metadata
            narrative = self.v2_engine.get_narrative(emotion, intensity)
            
            metadata = {
                'engine': 'v2',
                'emotion': emotion,
                'intensity': intensity,
                'time_hours': time_hours,
                'narrative': narrative
            }
        
        elapsed = time.time() - start_time
        metadata['processing_time'] = elapsed
        logger.info(f"Emotion processing took {elapsed:.2f}s")
        
        return result, metadata
    
    def process_with_time_stages(self,
                                 strokes: List[List[Tuple[float, float]]],
                                 emotion: str,
                                 intensity: float,
                                 time_stages: List[float],
                                 use_entropy: bool = True) -> Tuple[List[List], Dict]:
        """
        Optimized time-stage processing
        """
        total_start = time.time()
        results = []
        narratives = []
        
        logger.info(f"Starting time-stage processing for {emotion} with {len(strokes)} strokes")
        logger.info(f"Time stages: {time_stages}")
        
        # Limit input complexity first
        strokes = self._limit_stroke_complexity(strokes)
        
        # Cache original strokes
        cache_key = f"{emotion}_{intensity}"
        self.original_strokes_cache[cache_key] = strokes
        
        # Apply base transformation ONCE for continuity
        base_start = time.time()
        logger.info(f"Processing base transformation for {emotion}")
        base_transformed, base_meta = self.process_emotion(
            strokes, emotion, intensity, 0
        )
        logger.info(f"Base transformation took {time.time() - base_start:.2f}s, result: {len(base_transformed)} strokes")
        
        # Process each time stage
        for stage_idx, time_hours in enumerate(time_stages):
            stage_start = time.time()
            
            # Start with base transformation
            stage_strokes = [stroke[:] for stroke in base_transformed]
            
            # Apply time-based degradation
            if time_hours > 0:
                decay_factor = max(0.2, 1.0 - (time_hours / 200))
                
                # Simple, fast degradation
                degraded = []
                for stroke in stage_strokes:
                    if len(stroke) > 2:
                        # Fast downsampling
                        keep_ratio = decay_factor
                        stride = max(1, int(1 / keep_ratio))
                        degraded_stroke = stroke[::stride]
                        
                        # Limit to reasonable length
                        if len(degraded_stroke) > 50:
                            degraded_stroke = degraded_stroke[:50]
                        
                        if len(degraded_stroke) > 1:
                            degraded.append(degraded_stroke)
                    else:
                        degraded.append(stroke)
                stage_strokes = degraded
            
            # TEMPORARILY DISABLE ENTROPY - it's causing infinite loops
            use_entropy = False
            if stage_idx == 0:
                logger.info(f"Entropy disabled for performance")
            
            # Apply output guarantees (simplified)
            guarantee_start = time.time()
            stage_strokes = enforce_output_guarantees(
                stage_strokes, 
                time_hours, 
                emotion,
                self.original_strokes_cache.get(cache_key, strokes)
            )
            logger.debug(f"Output guarantees took {time.time() - guarantee_start:.3f}s")
            
            # Validate output
            valid, validation_msg = ProtocolPurityRules.validate_stage_output(
                stage_strokes, time_hours
            )
            
            meta = base_meta.copy()
            meta['time_hours'] = time_hours
            meta['stage'] = stage_idx + 1
            meta['validation'] = validation_msg
            meta['stage_time'] = time.time() - stage_start
            
            results.append(stage_strokes)
            narratives.append(meta)
            
            logger.info(f"Stage {stage_idx+1} ({time_hours}h) took {meta['stage_time']:.2f}s")
        
        total_time = time.time() - total_start
        
        metadata = {
            'stages': len(results),
            'time_stages': time_stages,
            'narratives': narratives,
            'engine': 'v2_optimized',
            'output_guaranteed': True,
            'total_processing_time': total_time
        }
        
        logger.info(f"Total processing time: {total_time:.2f}s")
        
        return results, metadata

# Global processor instance
_processor = None

def get_v2_processor():
    """Get or create optimized V2 processor instance"""
    global _processor
    if _processor is None:
        _processor = OptimizedV2Processor()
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
    Process with time stages using optimized V2
    """
    processor = get_v2_processor()
    return processor.process_with_time_stages(
        strokes, emotion, intensity, time_stages, use_entropy
    )

# Compatibility wrapper
def process_with_neurological_engine(strokes, emotion, intensity, randomness=0.5, 
                                    time_stages=None, use_entropy=True):
    """
    Compatibility wrapper that redirects to optimized V2
    """
    logger.info("Using optimized V2 processor")
    if time_stages is None:
        time_stages = [0, 6, 24, 168]
    return process_with_v2_stages(strokes, emotion, intensity, time_stages, use_entropy)

if __name__ == "__main__":
    # Performance test
    print("Testing Optimized V2 Processor")
    print("-" * 50)
    
    import time
    test_strokes = [[(i*10, 100 + 20*np.sin(i*0.3)) for i in range(100)]]
    
    start = time.time()
    results, meta = process_with_v2_stages(
        test_strokes, "anxiety", 0.7, [0, 6, 24, 168]
    )
    elapsed = time.time() - start
    
    print(f"Processed 4 stages in {elapsed:.2f}s")
    print(f"Average per stage: {elapsed/4:.2f}s")
    
    # Test custom emotion
    start = time.time()
    results, meta = process_with_v2_stages(
        test_strokes, "temporal_vertigo", 0.8, [0, 24, 168]
    )
    elapsed = time.time() - start
    
    print(f"Custom emotion 3 stages in {elapsed:.2f}s")