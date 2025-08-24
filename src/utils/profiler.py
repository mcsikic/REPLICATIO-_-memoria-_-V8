"""
Performance monitoring to ensure museum-grade responsiveness
"""

import time
import functools
import logging
from contextlib import contextmanager
from typing import Dict, Optional

logger = logging.getLogger(__name__)

class PerformanceMonitor:
    """Track and enforce performance standards"""
    
    def __init__(self):
        self.metrics: Dict[str, float] = {}
        self.thresholds = {
            'stroke_processing': 0.1,  # 100ms per stroke max
            'stage_generation': 2.0,    # 2s per stage max
            'total_processing': 10.0    # 10s total max
        }
        self.warnings = []
    
    @contextmanager
    def measure(self, operation: str):
        """Context manager for timing operations"""
        start = time.perf_counter()
        try:
            yield
        finally:
            elapsed = time.perf_counter() - start
            self.metrics[operation] = elapsed
            
            # Warn if threshold exceeded
            if operation in self.thresholds:
                if elapsed > self.thresholds[operation]:
                    warning = (
                        f"Performance warning: {operation} took {elapsed:.2f}s "
                        f"(threshold: {self.thresholds[operation]}s)"
                    )
                    logger.warning(warning)
                    self.warnings.append(warning)
    
    def profile_function(self, func):
        """Decorator for profiling functions"""
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            with self.measure(func.__name__):
                return func(*args, **kwargs)
        return wrapper
    
    def get_report(self) -> Dict:
        """Get performance report"""
        return {
            'metrics': self.metrics.copy(),
            'warnings': self.warnings.copy(),
            'total_time': sum(self.metrics.values())
        }
    
    def reset(self):
        """Reset metrics and warnings"""
        self.metrics.clear()
        self.warnings.clear()
    
    def check_health(self) -> bool:
        """Check if performance is within acceptable limits"""
        for operation, threshold in self.thresholds.items():
            if operation in self.metrics:
                if self.metrics[operation] > threshold:
                    return False
        return True

# Global monitor instance
PERF_MONITOR = PerformanceMonitor()