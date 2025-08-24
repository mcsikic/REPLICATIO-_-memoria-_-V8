"""
Optimizations for V8 to handle complex SVGs
"""

# Configuration for complex drawings
COMPLEX_SVG_CONFIG = {
    # Processing limits
    'MAX_STROKES_PER_BATCH': 50,  # Reduced from 100
    'MAX_POINTS_PER_STROKE': 500,  # Reduced from 1000
    'CHUNK_SIZE': 30,  # Smaller chunks for complex drawings
    
    # Memory management
    'ENABLE_GARBAGE_COLLECTION': True,
    'CLEAR_CACHE_AFTER_STAGES': True,
    
    # Timeout settings
    'PROCESSING_TIMEOUT': 600,  # 10 minutes
    'RESPONSE_TIMEOUT': 300,    # 5 minutes
    
    # Simplification
    'SIMPLIFY_COMPLEX_PATHS': True,
    'SIMPLIFICATION_TOLERANCE': 0.5,
    
    # V8 specific
    'VAE_BATCH_SIZE': 1,  # Process one at a time for complex drawings
    'USE_HALF_PRECISION': True,  # Use float16 to save memory
    'ENABLE_GRADIENT_CHECKPOINTING': True
}

def optimize_complex_strokes(strokes, max_complexity=10000):
    """
    Optimize strokes for processing
    """
    import numpy as np
    
    total_points = sum(len(stroke) for stroke in strokes)
    
    if total_points > max_complexity:
        # Downsample ratio
        ratio = max_complexity / total_points
        
        optimized = []
        for stroke in strokes:
            if len(stroke) < 3:
                optimized.append(stroke)
                continue
                
            # Intelligent downsampling
            keep_every = max(1, int(1 / ratio))
            
            # Always keep first and last points
            downsampled = [stroke[0]]
            downsampled.extend(stroke[1:-1:keep_every])
            downsampled.append(stroke[-1])
            
            optimized.append(downsampled)
        
        print(f"Optimized: {total_points} points -> {sum(len(s) for s in optimized)} points")
        return optimized
    
    return strokes

def process_in_batches(strokes, batch_size=30):
    """
    Process strokes in smaller batches to avoid memory issues
    """
    batches = []
    for i in range(0, len(strokes), batch_size):
        batches.append(strokes[i:i+batch_size])
    return batches