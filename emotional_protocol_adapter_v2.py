"""
emotional_protocol_adapter_v2.py
---------------------------------
V2 adapter that uses the integrated V2 processor
Supports both standard and custom emotions

Usage:
    from emotional_protocol_adapter_v2 import process_svg_file
    
    generated_files, explanation = process_svg_file(
        input_path=uploaded_svg_path,
        emotion="temporal_vertigo",  # Can use custom emotions!
        intensity=0.7,
        out_dir="generated_svgs",
        stages=4
    )
"""

from pathlib import Path
from typing import List, Tuple
from emotional_engine import load_svg_polylines, save_svg_polylines, SVGDocument
from integrated_v2_processor import process_with_v2_stages
import logging

logger = logging.getLogger(__name__)

def process_svg_file(
    input_path: str,
    emotion: str,
    intensity: float = 0.7,
    randomness: float = 0.5,  # Kept for compatibility but not used in V2
    stages: int = 4,
    out_dir: str = "generated_svgs"
) -> Tuple[List[str], str]:
    """
    Process SVG file with V2 engine
    
    Args:
        input_path: Path to input SVG
        emotion: Emotion name (standard or custom)
        intensity: Emotion intensity (0-1)
        randomness: Legacy parameter (ignored)
        stages: Number of time stages
        out_dir: Output directory
    
    Returns:
        Tuple of (filenames, explanation)
    """
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    
    # Load SVG
    with open(input_path, "rb") as f:
        svg_bytes = f.read()
    
    doc = load_svg_polylines(svg_bytes)
    
    # Convert to strokes
    strokes = []
    for polyline in doc.polylines:
        if polyline:
            stroke = [(p[0], p[1]) for p in polyline]
            strokes.append(stroke)
    
    # Define time stages based on requested stages
    if stages <= 4:
        time_stages = [0, 6, 24, 168][:stages]  # immediate, 6h, 1day, 1week
    else:
        # For more stages, create exponential progression
        time_stages = [0] + [6 * (2**i) for i in range(stages-1)]
    
    # Process with V2
    try:
        results, metadata = process_with_v2_stages(
            strokes, emotion, intensity, time_stages, use_entropy=True
        )
        
        # Generate filenames and save
        basenm = Path(input_path).stem
        filenames = []
        intensity_str = f"{int(intensity*100):03d}"
        
        for i, stroke_set in enumerate(results):
            # Convert back to SVG
            new_doc = SVGDocument(
                width=doc.width,
                height=doc.height,
                polylines=stroke_set,
                viewbox=doc.viewbox
            )
            
            # Generate filename with time label
            time_label = ["immediate", "6h", "1day", "1week"][i] if i < 4 else f"stage{i}"
            fname = f"{basenm}__{emotion}_i{intensity_str}_{time_label}.svg"
            outp = Path(out_dir) / fname
            save_svg_polylines(new_doc, str(outp))
            filenames.append(fname)
        
        # Create explanation
        engine_type = "V2 Phenomenological"
        if emotion in ['temporal_vertigo', 'emotional_parallax', 'phantom_touch', 
                      'pre_language_howl', 'gravitational_longing']:
            engine_type = "V2 Custom Museum Emotion"
        
        explanation = (
            f"{engine_type}: {emotion.upper()} @ {intensity:.1f} intensity | "
            f"{stages} temporal stages | "
            f"Time points: {', '.join([f'{t}h' for t in time_stages])}"
        )
        
        return filenames, explanation
        
    except Exception as e:
        logger.error(f"V2 processing failed: {e}")
        # Fallback explanation
        return [], f"Error: {str(e)}"