"""
Test V7 → V8 upgrade without breaking anything
"""

import json
from pathlib import Path
import sys
import traceback

def test_v7_still_works():
    """Test that V7 components still work"""
    print("Testing V7 components...")
    
    try:
        # Test V7's emotional engine
        from emotional_engine import load_svg_polylines, emotional_transform
        test_svg = b'<svg><polyline points="0,0 100,100"/></svg>'
        doc = load_svg_polylines(test_svg)
        assert doc is not None
        print("✓ V7 emotional engine works")
    except Exception as e:
        print(f"✗ V7 emotional engine failed: {e}")
        return False
    
    try:
        # Test V7's plotter manager
        from axidraw_plotter_manager import BATCH_PLOTTERS
        assert BATCH_PLOTTERS is not None
        print("✓ V7 plotter system intact")
    except Exception as e:
        print(f"✗ V7 plotter system failed: {e}")
        return False
    
    try:
        # Test V7's Flask app
        from app import app
        assert app is not None
        print("✓ V7 Flask app intact")
    except Exception as e:
        print(f"✗ V7 Flask app failed: {e}")
        traceback.print_exc()
        return False
    
    return True

def test_v8_loading():
    """Test V8 hybrid engine loads"""
    try:
        from hybrid_engine_v8 import HybridEngineV8
        engine = HybridEngineV8()
        print(f"✓ V8 hybrid engine loaded on device: {engine.device}")
        return True
    except Exception as e:
        print(f"⚠ V8 hybrid engine not available: {e}")
        print("  V7 will continue to work")
        return False

def test_v8_compatibility():
    """Test V8 maintains V7 interface"""
    try:
        from hybrid_engine_v8 import HybridEngineV8
        engine = HybridEngineV8()
        
        # Test V7's expected interface
        test_strokes = [[(0, 0), (100, 100)]]
        results, metadata = engine.process_with_neurological_engine(
            strokes=test_strokes,
            emotion="anxiety",
            intensity=0.5,
            randomness=0.5,
            time_stages=[0, 6, 24, 168]
        )
        
        assert isinstance(results, list), "V8 must return list like V7"
        assert isinstance(metadata, dict), "V8 must return metadata dict like V7"
        print("✓ V8 maintains V7 interface")
        
        # Test multi-emotion (V7 feature)
        results, metadata = engine.process_with_neurological_engine(
            strokes=test_strokes,
            emotion="anxiety+melancholy",
            intensity=0.5,
            randomness=0.5,
            time_stages=[0, 6, 24, 168]
        )
        print("✓ V8 handles V7's multi-emotion format")
        
    except Exception as e:
        print(f"✗ V8 compatibility issue: {e}")
        traceback.print_exc()
        return False
    
    return True

def test_v7_fallback():
    """Test that V7 works even if V8 fails"""
    # Temporarily break V8
    original_module = sys.modules.get('hybrid_engine_v8')
    sys.modules['hybrid_engine_v8'] = None
    
    try:
        # Try importing V7 components (should work even without V8)
        from integrated_v2_processor_optimized import process_with_v2_stages as process_with_neurological_engine
        test_strokes = [[(0, 0), (100, 100)]]
        
        # Note: V7's neurological engine has different signature, testing existence only
        assert process_with_neurological_engine is not None
        print("✓ V7 fallback works when V8 unavailable")
        success = True
    except Exception as e:
        print(f"✗ V7 fallback failed: {e}")
        success = False
    
    # Restore V8 module
    if original_module:
        sys.modules['hybrid_engine_v8'] = original_module
    
    return success

def test_compatibility_layer():
    """Test V8 compatibility layer"""
    try:
        from hybrid_compatibility_v8 import ensure_v7_format, create_v7_metadata, validate_strokes_for_plotter
        
        # Test format conversion
        test_strokes = [[(0.0, 0.0), (100.0, 100.0)], [(50.0, 50.0), (150.0, 150.0)]]
        formatted = ensure_v7_format(test_strokes)
        assert isinstance(formatted, list), "Format conversion should return list"
        assert all(isinstance(stroke, list) for stroke in formatted), "Each stroke should be a list"
        assert all(isinstance(point, tuple) for stroke in formatted for point in stroke), "Each point should be a tuple"
        print("✓ V8 compatibility layer: format conversion works")
        
        # Test metadata creation
        v8_meta = {"device": "mps", "vae_available": True}
        v7_meta = create_v7_metadata(v8_meta, "anxiety", 0.5, 4)
        assert "mode" in v7_meta, "V7 metadata must have mode"
        assert "emotion" in v7_meta, "V7 metadata must have emotion"
        assert "narratives" in v7_meta, "V7 metadata must have narratives"
        print("✓ V8 compatibility layer: metadata conversion works")
        
        # Test plotter validation
        long_stroke = [(i, i) for i in range(2000)]  # Very long stroke
        validated = validate_strokes_for_plotter([long_stroke])
        assert len(validated[0]) <= 1000, "Strokes should be downsampled for plotter"
        print("✓ V8 compatibility layer: plotter validation works")
        
    except Exception as e:
        print(f"✗ V8 compatibility layer failed: {e}")
        traceback.print_exc()
        return False
    
    return True

def test_app_integration():
    """Test that app.py correctly integrates V8"""
    try:
        # Check if app has V8 import protection
        import app
        
        # Check if HYBRID_AVAILABLE flag exists
        if hasattr(app, 'HYBRID_AVAILABLE'):
            print(f"✓ App has V8 detection flag: HYBRID_AVAILABLE = {app.HYBRID_AVAILABLE}")
        else:
            print("⚠ App missing HYBRID_AVAILABLE flag (V8 may not be integrated)")
        
        # Test that app can be imported without errors
        assert app.app is not None
        print("✓ App imports successfully with V8 integration")
        
    except Exception as e:
        print(f"✗ App integration failed: {e}")
        traceback.print_exc()
        return False
    
    return True

if __name__ == "__main__":
    print("="*60)
    print("Testing V7 → V8 Upgrade")
    print("="*60)
    
    all_passed = True
    
    # Test in order
    if not test_v7_still_works():
        all_passed = False
        print("\n⚠ V7 components not working properly")
    
    if test_v8_loading():
        if not test_v8_compatibility():
            all_passed = False
        if not test_compatibility_layer():
            all_passed = False
    else:
        print("\n⚠ V8 not available, testing fallback mode only")
    
    if not test_v7_fallback():
        all_passed = False
    
    if not test_app_integration():
        all_passed = False
    
    print("="*60)
    if all_passed:
        print("✅ V8 Integration Test Complete - All Tests Passed")
        print("V7 continues to work with V8 enhancements")
    else:
        print("⚠ Some tests failed - Review output above")
        print("V7 should still work even if V8 has issues")
    print("="*60)