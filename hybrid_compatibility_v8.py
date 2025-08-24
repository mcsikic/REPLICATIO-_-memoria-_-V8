"""
Ensures V8 hybrid engine output matches V7 expectations
Critical for backward compatibility
"""

import logging
from typing import List, Tuple, Dict, Any

logger = logging.getLogger(__name__)

def ensure_v7_format(strokes_list):
    """
    Ensure strokes are in V7 format:
    List[List[Tuple[float, float]]]
    
    Args:
        strokes_list: Raw strokes from any source
        
    Returns:
        Formatted strokes compatible with V7
    """
    formatted = []
    
    # Handle different input types
    if not strokes_list:
        return []
    
    for stroke in strokes_list:
        if stroke and len(stroke) > 0:
            # Ensure each point is a tuple
            formatted_stroke = []
            for point in stroke:
                # Handle various point formats
                if isinstance(point, (list, tuple)) and len(point) >= 2:
                    # Convert to float tuple
                    try:
                        x = float(point[0])
                        y = float(point[1])
                        formatted_stroke.append((x, y))
                    except (TypeError, ValueError) as e:
                        logger.warning(f"Skipping invalid point {point}: {e}")
                        continue
                elif hasattr(point, 'x') and hasattr(point, 'y'):
                    # Handle point objects
                    try:
                        formatted_stroke.append((float(point.x), float(point.y)))
                    except (TypeError, ValueError) as e:
                        logger.warning(f"Skipping invalid point object: {e}")
                        continue
            
            # Only add non-empty strokes
            if formatted_stroke:
                formatted.append(formatted_stroke)
    
    return formatted

def create_v7_metadata(v8_metadata, emotion, intensity, stages):
    """
    Convert V8 hybrid metadata to V7 format
    
    Args:
        v8_metadata: Metadata from V8 engine
        emotion: Emotion string (may include +)
        intensity: Intensity value
        stages: Number of stages
        
    Returns:
        V7-compatible metadata dictionary
    """
    # Start with V7 required fields
    v7_meta = {
        "mode": "neurological",
        "emotion": emotion,
        "intensity": intensity,
        "stages": stages,
        "narratives": [],
        "metadata": {},
        "engine_version": "V8"
    }
    
    # Merge V8 metadata if available
    if isinstance(v8_metadata, dict):
        # Copy narratives if present
        if "narratives" in v8_metadata:
            v7_meta["narratives"] = v8_metadata["narratives"]
        
        # Add V8-specific metadata under metadata key
        v7_meta["metadata"] = {
            k: v for k, v in v8_metadata.items() 
            if k not in ["mode", "emotion", "intensity", "stages", "narratives"]
        }
        
        # Preserve engine info
        if "engine_version" in v8_metadata:
            v7_meta["engine_version"] = v8_metadata["engine_version"]
        
        # Add device info if present
        if "device" in v8_metadata:
            v7_meta["metadata"]["device"] = v8_metadata["device"]
    
    # Ensure narratives exist for each stage
    if not v7_meta["narratives"]:
        v7_meta["narratives"] = [
            f"Stage {i+1}: {emotion} transformation" 
            for i in range(stages)
        ]
    
    return v7_meta

def validate_strokes_for_plotter(strokes):
    """
    Ensure strokes are safe for V7's plotter system
    
    Args:
        strokes: List of strokes to validate
        
    Returns:
        Validated strokes safe for plotting
    """
    MAX_POINTS_PER_STROKE = 1000
    MAX_STROKES = 500
    MIN_STROKE_LENGTH = 2
    
    validated = []
    
    for stroke in strokes[:MAX_STROKES]:  # Limit total strokes
        if not stroke or len(stroke) < MIN_STROKE_LENGTH:
            continue
            
        # Downsample if too many points
        if len(stroke) > MAX_POINTS_PER_STROKE:
            # Intelligent downsampling - keep start/end points
            step = len(stroke) // MAX_POINTS_PER_STROKE + 1
            downsampled = [stroke[0]]  # Keep first point
            downsampled.extend(stroke[1:-1:step])  # Sample middle points
            downsampled.append(stroke[-1])  # Keep last point
            stroke = downsampled
            logger.debug(f"Downsampled stroke from {len(stroke)} to {len(downsampled)} points")
        
        validated.append(stroke)
    
    if len(strokes) > MAX_STROKES:
        logger.warning(f"Reduced strokes from {len(strokes)} to {MAX_STROKES} for plotter safety")
    
    return validated

def validate_v7_compatibility(results, metadata):
    """
    Final validation to ensure V8 output is V7-compatible
    
    Args:
        results: Processing results (list of stroke lists)
        metadata: Metadata dictionary
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    errors = []
    
    # Check results structure
    if not isinstance(results, list):
        errors.append("Results must be a list")
    else:
        for i, stage_strokes in enumerate(results):
            if not isinstance(stage_strokes, list):
                errors.append(f"Stage {i} strokes must be a list")
            else:
                for j, stroke in enumerate(stage_strokes):
                    if not isinstance(stroke, list):
                        errors.append(f"Stage {i}, stroke {j} must be a list")
                    elif stroke:  # Non-empty stroke
                        for k, point in enumerate(stroke):
                            if not isinstance(point, tuple) or len(point) != 2:
                                errors.append(f"Stage {i}, stroke {j}, point {k} must be (x, y) tuple")
                                break  # Don't check all points
    
    # Check metadata structure
    if not isinstance(metadata, dict):
        errors.append("Metadata must be a dictionary")
    else:
        required_keys = ["mode", "emotion", "intensity", "stages", "narratives"]
        for key in required_keys:
            if key not in metadata:
                errors.append(f"Metadata missing required key: {key}")
    
    if errors:
        error_msg = "; ".join(errors[:5])  # Limit error messages
        if len(errors) > 5:
            error_msg += f" ... and {len(errors) - 5} more errors"
        return False, error_msg
    
    return True, None

def convert_v8_to_v7(v8_results, v8_metadata, emotion, intensity, stages):
    """
    Complete conversion pipeline from V8 to V7 format
    
    Args:
        v8_results: Results from V8 hybrid engine
        v8_metadata: Metadata from V8 hybrid engine
        emotion: Original emotion parameter
        intensity: Original intensity parameter
        stages: Number of stages
        
    Returns:
        Tuple of (v7_results, v7_metadata) fully compatible with V7
    """
    # Convert results
    v7_results = []
    for stage_strokes in v8_results:
        formatted_strokes = ensure_v7_format(stage_strokes)
        validated_strokes = validate_strokes_for_plotter(formatted_strokes)
        v7_results.append(validated_strokes)
    
    # Convert metadata
    v7_metadata = create_v7_metadata(v8_metadata, emotion, intensity, stages)
    
    # Final validation
    is_valid, error_msg = validate_v7_compatibility(v7_results, v7_metadata)
    
    if not is_valid:
        logger.error(f"V8 to V7 conversion failed validation: {error_msg}")
        # Return safe defaults
        return [[] for _ in range(stages)], {
            "mode": "neurological",
            "emotion": emotion,
            "intensity": intensity,
            "stages": stages,
            "narratives": [f"Stage {i+1}" for i in range(stages)],
            "error": error_msg,
            "engine_version": "V8-fallback"
        }
    
    return v7_results, v7_metadata

def safe_v8_wrapper(v8_function, fallback_function=None):
    """
    Decorator to safely wrap V8 functions with V7 fallback
    
    Usage:
        @safe_v8_wrapper(fallback_function=v7_process)
        def v8_process(...):
            ...
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            try:
                # Try V8 function
                results, metadata = func(*args, **kwargs)
                
                # Ensure V7 compatibility
                if "emotion" in kwargs and "intensity" in kwargs:
                    stages = len(kwargs.get("time_stages", [4]))
                    results, metadata = convert_v8_to_v7(
                        results, metadata,
                        kwargs["emotion"], kwargs["intensity"], stages
                    )
                
                return results, metadata
                
            except Exception as e:
                logger.error(f"V8 function failed: {e}")
                
                # Try fallback if available
                if fallback_function:
                    logger.info("Falling back to V7 function")
                    return fallback_function(*args, **kwargs)
                
                # Return safe defaults
                stages = len(kwargs.get("time_stages", [4]))
                return [kwargs.get("strokes", [])] * stages, {
                    "mode": "neurological",
                    "emotion": kwargs.get("emotion", "unknown"),
                    "intensity": kwargs.get("intensity", 0.5),
                    "stages": stages,
                    "narratives": [f"Stage {i+1}" for i in range(stages)],
                    "error": str(e),
                    "engine_version": "V8-error"
                }
        
        return wrapper
    return decorator