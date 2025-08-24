"""
FINAL cache manager with efficient statistical signatures
"""

import hashlib
import json
import time
import numpy as np
from functools import lru_cache
from typing import List, Tuple, Dict, Optional, Any
import threading
import logging

logger = logging.getLogger(__name__)

class FinalCacheManager:
    """
    Cache with statistical signatures instead of coordinate keys
    90% smaller keys, better performance
    """
    
    def __init__(self, max_size_mb: int = 50):
        self.max_size_mb = max_size_mb
        self.cache = {}
        self.access_times = {}
        self.cache_lock = threading.Lock()
        self.hits = 0
        self.misses = 0
        
        logger.info(f"FinalCacheManager initialized with {max_size_mb}MB limit")
    
    def generate_signature(
        self,
        strokes: List[List[Tuple[float, float]]],
        emotion: str,
        intensity: float,
        context: Optional[Dict] = None
    ) -> str:
        """
        Generate efficient statistical signature (90% smaller than coordinates)
        """
        # Statistical signature components
        signature_data = {
            'emotion': emotion,
            'intensity': round(intensity, 2),
            'stroke_count': len(strokes)
        }
        
        if strokes:
            # Flatten all points for statistics
            all_points = []
            for stroke in strokes:
                if stroke:
                    all_points.extend(stroke)
            
            if all_points:
                points_array = np.array(all_points)
                
                # Statistical features with higher precision for uniqueness
                signature_data.update({
                    'total_points': len(all_points),
                    'mean_x': round(float(np.mean(points_array[:, 0])), 4),
                    'mean_y': round(float(np.mean(points_array[:, 1])), 4),
                    'std_x': round(float(np.std(points_array[:, 0])), 4),
                    'std_y': round(float(np.std(points_array[:, 1])), 4),
                    'min_x': round(float(np.min(points_array[:, 0])), 3),
                    'max_x': round(float(np.max(points_array[:, 0])), 3),
                    'min_y': round(float(np.min(points_array[:, 1])), 3),
                    'max_y': round(float(np.max(points_array[:, 1])), 3)
                })
                
                # Add stroke length distribution
                stroke_lengths = [len(s) for s in strokes if s]
                if stroke_lengths:
                    signature_data['avg_stroke_len'] = round(np.mean(stroke_lengths), 1)
                    signature_data['max_stroke_len'] = max(stroke_lengths)
        
        # Add context if provided
        if context:
            signature_data['time_hours'] = context.get('time_hours', 0)
            signature_data['trauma'] = context.get('trauma_detected', False)
        
        # Create secure hash (32 chars for low collision probability)
        sig_str = json.dumps(signature_data, sort_keys=True)
        return hashlib.sha256(sig_str.encode()).hexdigest()[:32]
    
    def get(
        self,
        key: str,
        default: Optional[Any] = None
    ) -> Optional[Any]:
        """
        Thread-safe cache retrieval
        """
        with self.cache_lock:
            if key in self.cache:
                self.hits += 1
                self.access_times[key] = time.time()
                return self.cache[key]
            else:
                self.misses += 1
                return default
    
    def set(
        self,
        key: str,
        value: Any,
        metadata_only: bool = True
    ):
        """
        Thread-safe cache storage with size management
        """
        with self.cache_lock:
            # Store only metadata if requested (prevents memory bloat)
            if metadata_only and isinstance(value, dict):
                # Extract only essential metadata
                stored_value = {
                    'timestamp': value.get('timestamp', time.time()),
                    'emotion': value.get('emotion'),
                    'intensity': value.get('intensity'),
                    'stage_count': value.get('stage_count', 4),
                    'success': value.get('success', True),
                    'mutation_applied': value.get('mutation_applied', False),
                    'generation': value.get('generation', 0)
                }
            else:
                stored_value = value
            
            # Check size before adding
            if self._estimate_size() > self.max_size_mb * 1024 * 1024:
                self._evict_lru()
            
            self.cache[key] = stored_value
            self.access_times[key] = time.time()
    
    def _estimate_size(self) -> int:
        """
        Estimate cache size in bytes
        """
        # Rough estimation: serialize and measure
        try:
            return len(json.dumps(self.cache))
        except:
            # Fallback: assume 1KB per entry
            return len(self.cache) * 1024
    
    def _evict_lru(self):
        """
        Evict least recently used items
        """
        if not self.access_times:
            return
        
        # Sort by access time
        sorted_keys = sorted(self.access_times.items(), key=lambda x: x[1])
        
        # Remove oldest 20%
        to_remove = max(1, len(sorted_keys) // 5)
        
        for key, _ in sorted_keys[:to_remove]:
            del self.cache[key]
            del self.access_times[key]
        
        logger.debug(f"Evicted {to_remove} cache entries")
    
    def clear(self):
        """
        Clear entire cache
        """
        with self.cache_lock:
            self.cache.clear()
            self.access_times.clear()
            self.hits = 0
            self.misses = 0
    
    def get_stats(self) -> Dict:
        """
        Get cache statistics
        """
        with self.cache_lock:
            total = self.hits + self.misses
            hit_rate = self.hits / max(1, total)
            
            return {
                'entries': len(self.cache),
                'hits': self.hits,
                'misses': self.misses,
                'hit_rate': hit_rate,
                'size_estimate_mb': self._estimate_size() / (1024 * 1024),
                'max_size_mb': self.max_size_mb
            }

# Test efficient signatures
def test_efficient_signatures():
    """Test that signatures are much smaller than coordinate keys"""
    cache = FinalCacheManager()
    
    # Create test strokes
    strokes = []
    for i in range(100):  # 100 strokes
        stroke = [(j*10 + np.random.normal(0, 1), 
                   50 + np.random.normal(0, 2)) 
                  for j in range(50)]  # 50 points each
        strokes.append(stroke)
    
    # Generate signature
    signature = cache.generate_signature(strokes, 'anxiety', 0.7)
    
    # Compare sizes
    coord_key = str(strokes[:10])  # Old method (first 10 strokes)
    
    print(f"Coordinate key size: {len(coord_key)} chars")
    print(f"Statistical signature: {len(signature)} chars")
    print(f"Reduction: {100 * (1 - len(signature)/len(coord_key)):.1f}%")
    
    assert len(signature) == 32, "Signature should be 32 chars"
    assert len(signature) < len(coord_key) / 10, "Should be >90% smaller"
    
    print("✓ Efficient signatures verified!")

# Test thread safety
def test_cache_thread_safety():
    """Test thread-safe operations"""
    import threading
    
    cache = FinalCacheManager()
    errors = []
    
    def worker(thread_id):
        try:
            for i in range(100):
                key = f"key_{thread_id}_{i}"
                cache.set(key, {'value': i})
                result = cache.get(key)
                assert result is not None
        except Exception as e:
            errors.append(e)
    
    threads = []
    for i in range(10):
        t = threading.Thread(target=worker, args=(i,))
        threads.append(t)
        t.start()
    
    for t in threads:
        t.join()
    
    assert len(errors) == 0, f"Thread safety errors: {errors}"
    print("✓ Thread safety verified!")

# Test memory limits
def test_memory_limits():
    """Test that cache respects memory limits"""
    cache = FinalCacheManager(max_size_mb=1)  # 1MB limit
    
    # Add many entries
    for i in range(10000):
        cache.set(f"key_{i}", {'data': 'x' * 100})
    
    # Check size is under limit
    stats = cache.get_stats()
    assert stats['size_estimate_mb'] <= 1.5, "Cache exceeds limit"
    
    print(f"✓ Memory limit enforced: {stats['size_estimate_mb']:.2f}MB")

if __name__ == "__main__":
    test_efficient_signatures()
    test_cache_thread_safety()
    test_memory_limits()