# app.py
from __future__ import annotations
import os
from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename

from emotional_protocol_adapter_v2 import process_svg_file
from integrated_v2_processor_optimized import process_with_v2_stages as process_with_neurological_engine
# Legacy batch processor - can be removed if not needed
try:
    from neurological_batch_processor import process_with_batch_neurological_engine
except ImportError:
    process_with_batch_neurological_engine = None
from emotional_engine import load_svg_polylines
from axidraw_plotter_manager import BATCH_PLOTTERS
import json
import logging

# Try to import V8 hybrid engine with fallback
try:
    from hybrid_engine_v8 import HybridEngineV8
    HYBRID_AVAILABLE = True
except ImportError:
    HYBRID_AVAILABLE = False
    logging.warning("V8 hybrid engine not available, using V7 neurological")

# Configure logging
logging.basicConfig(level=logging.INFO)

UPLOAD_DIR = Path("uploads")
OUT_DIR = Path("generated_svgs")
UPLOAD_DIR.mkdir(exist_ok=True)
OUT_DIR.mkdir(exist_ok=True)

app = Flask(__name__, static_folder='.')
CORS(app)  # Enable CORS for all routes

# Configure for large file processing
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size
app.config['TIMEOUT'] = 600  # 10 minutes timeout
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0  # Disable caching for development

# Import optimizations for complex SVGs
try:
    from optimize_v8_complex import optimize_complex_strokes, COMPLEX_SVG_CONFIG
except ImportError:
    optimize_complex_strokes = None
    COMPLEX_SVG_CONFIG = {}

# Serve HTML interface
@app.route('/')
def index():
    return send_from_directory('.', 'multi_emotion_interface.html')

@app.route('/multi_emotion_interface.html')
def interface():
    return send_from_directory('.', 'multi_emotion_interface.html')

@app.route('/multi_emotion_interface_test.html')
def interface_test():
    return send_from_directory('.', 'multi_emotion_interface_test.html')

@app.route("/process_svg", methods=["POST"])
def process_svg():
    try:
        if "svg_file" not in request.files:
            return jsonify({"error": "Missing file field 'svg_file'"}), 400
        f = request.files["svg_file"]
        
        # Add validation for empty file
        if f.filename == '':
            return jsonify({"error": "No file selected"}), 400
        
        # Check if multi-emotion mode
        mode = request.form.get("mode", "single")
        
        if mode == "multi":
            emotion1 = request.form.get("emotion1", "anxiety")
            emotion2 = request.form.get("emotion2", "melancholy")
            # Create combined emotion identifier
            emotion = f"{emotion1}+{emotion2}"
        else:
            emotion = request.form.get("emotion", "anxiety")
        
        try:
            intensity = float(request.form.get("intensity", 0.7))
        except (ValueError, TypeError):
            intensity = 0.7
        
        try:
            randomness = float(request.form.get("randomness", 0.5))
        except (ValueError, TypeError):
            randomness = 0.5
        
        try:
            stages = int(request.form.get("stages", 4))
        except (ValueError, TypeError):
            stages = 4

        filename = secure_filename(f.filename or "upload.svg")
        in_path = UPLOAD_DIR / filename
        f.save(in_path)

        # Check if neurological mode is requested
        use_neurological = request.form.get("neurological", "false").lower() == "true"
        app.logger.info(f"Processing mode: {'neurological' if use_neurological else 'emotional'}")
        
        if use_neurological:
            # Use the neurological memory engine
            try:
                with open(in_path, "rb") as svg_file:
                    svg_bytes = svg_file.read()
                
                # Parse SVG to get strokes
                doc = load_svg_polylines(svg_bytes)
                strokes = []
                total_points = 0
                for polyline in doc.polylines:
                    # Convert but keep all points for accuracy
                    stroke = [(x, y) for x, y in polyline]
                    # Downsample very long strokes to prevent memory issues
                    if len(stroke) > 300:  # Reduced threshold for complex drawings
                        step = len(stroke) // 300
                        stroke = stroke[::step]
                    strokes.append(stroke)
                    total_points += len(stroke)
                
                app.logger.info(f"Neurological processing: {len(strokes)} strokes, {total_points} total points")
                
                # Optimize if too complex
                if optimize_complex_strokes and total_points > 5000:
                    app.logger.info(f"Optimizing complex drawing with {total_points} points")
                    strokes = optimize_complex_strokes(strokes, max_complexity=5000)
                
                # Check if entropy is enabled
                use_entropy = request.form.get("use_entropy", "true").lower() == "true"
                app.logger.info(f"Entropy enabled: {use_entropy}")
                
                # Process with neurological engine
                # Time stages: immediate, 6 hours, 1 day, 1 week
                time_stages = [0, 6, 24, 168]
                app.logger.info(f"Starting neurological processing...")
                
                # Process with error handling
                engine_used = "V7"
                metadata = {}
                
                # Try V8 hybrid engine first, fall back to V7 if needed
                if HYBRID_AVAILABLE:
                    try:
                        # Use V8 hybrid engine
                        app.logger.info("Attempting to use V8 hybrid engine")
                        engine = HybridEngineV8()
                        
                        # Use EXACT SAME interface as V7
                        results, metadata = engine.process_with_neurological_engine(
                            strokes=strokes,
                            emotion=emotion,  # V8 handles multi-emotion internally
                            intensity=intensity,
                            randomness=randomness,
                            time_stages=time_stages[:stages] if stages <= 4 else time_stages
                        )
                        engine_used = "V8"
                        app.logger.info("V8 hybrid engine processing successful")
                        
                    except Exception as e:
                        app.logger.error(f"V8 hybrid engine failed: {e}, falling back to V7")
                        # Fall back to V7's original processing below
                        engine_used = "V7"
                        results = None
                
                # If V8 not available or failed, use V7
                if engine_used == "V7" or results is None:
                    try:
                        # Handle complex drawings with chunking if needed
                        app.logger.info(f"Processing {len(strokes)} strokes with V7 (optimized for complexity)")
                        
                        # For very complex drawings, process in chunks
                        if len(strokes) > 50:  # Reduced threshold for better handling
                            app.logger.info(f"Using chunked processing for {len(strokes)} strokes")
                            chunk_size = 25  # Smaller chunks for complex drawings
                            all_results = []
                            
                            # Process in chunks and combine
                            for i in range(0, len(strokes), chunk_size):
                                chunk = strokes[i:i+chunk_size]
                                chunk_results, _ = process_with_neurological_engine(
                                    strokes=chunk,
                                    emotion=emotion.split('+')[0] if '+' in emotion else emotion,
                                    intensity=intensity,
                                    randomness=randomness,
                                    time_stages=time_stages[:stages] if stages <= 4 else time_stages,
                                    use_entropy=use_entropy
                                )
                                all_results.append(chunk_results)
                            
                            # Combine results from all chunks
                            results = []
                            for stage_idx in range(len(time_stages[:stages])):
                                combined_stage = []
                                for chunk_result in all_results:
                                    if stage_idx < len(chunk_result):
                                        combined_stage.extend(chunk_result[stage_idx])
                                results.append(combined_stage)
                            
                            metadata = {
                                'chunked_processing': True,
                                'total_strokes': len(strokes),
                                'chunks': len(all_results)
                            }
                        else:
                            # Standard processing for manageable drawings
                            results, metadata = process_with_neurological_engine(
                                strokes=strokes,
                                emotion=emotion.split('+')[0] if '+' in emotion else emotion,
                                intensity=intensity,
                                randomness=randomness,
                                time_stages=time_stages[:stages] if stages <= 4 else time_stages,
                                use_entropy=use_entropy
                            )
                        
                        app.logger.info(f"Neurological processing complete: {len(results)} stages generated")
                        
                    except Exception as proc_error:
                        app.logger.error(f"Neurological processing failed: {str(proc_error)}")
                        raise
                
                # Add engine version to metadata
                metadata['engine_version'] = engine_used
                
                # Save results
                files = []
                narratives = []
                for i, stroke_set in enumerate(results):
                    # Convert strokes back to SVG
                    from emotional_engine import SVGDocument, save_svg_polylines
                    new_doc = SVGDocument(
                        width=doc.width,
                        height=doc.height,
                        polylines=stroke_set,
                        viewbox=doc.viewbox
                    )
                    
                    # Generate filename with time label
                    time_label = ["immediate", "6h", "1day", "1week"][i] if i < 4 else f"stage{i}"
                    out_filename = f"{Path(in_path).stem}_neuro_{emotion}_{time_label}.svg"
                    out_path = OUT_DIR / out_filename
                    save_svg_polylines(new_doc, str(out_path))
                    files.append(out_filename)
                    
                    # Get narrative for this stage
                    if i < len(metadata['stages']):
                        stage_meta = metadata['stages'][i]
                        if 'narrative' in stage_meta:
                            narratives.append(f"Stage {i+1} ({time_label}): {stage_meta['narrative']}")
                
                explanation = {
                    "mode": "neurological",
                    "emotion": emotion,
                    "intensity": intensity,
                    "narratives": narratives,
                    "metadata": metadata
                }
                
                app.logger.info(f"Returning {len(files)} files for neurological processing")
                response_data = {
                    "generated_svgs": files,
                    "explanation": json.dumps(explanation, indent=2)
                }
                return jsonify(response_data)
            except Exception as e:
                import traceback
                app.logger.error(f"Neurological processing error: {str(e)}\n{traceback.format_exc()}")
                # Fall back to original engine
                use_neurological = False
        
        if not use_neurological:
            # Use original emotional engine
            try:
                app.logger.info(f"Processing with emotional engine: {emotion}")
                files, explanation = process_svg_file(
                    input_path=str(in_path),
                    emotion=emotion,
                    intensity=intensity,
                    randomness=randomness,
                    stages=stages,
                    out_dir=str(OUT_DIR),
                )
                app.logger.info(f"Emotional processing complete: {len(files)} files generated")
                return jsonify({
                    "generated_svgs": files,
                    "explanation": explanation
                })
            except Exception as e:
                app.logger.error(f"Emotional processing error: {str(e)}")
                return jsonify({"error": f"Emotional processing failed: {str(e)}"}), 500
    
    except Exception as e:
        import traceback
        app.logger.error(f"Error processing SVG: {str(e)}\n{traceback.format_exc()}")
        return jsonify({"error": str(e)}), 500

@app.route("/svg/<path:filename>", methods=["GET"])
def serve_svg(filename):
    return send_from_directory(OUT_DIR, filename, mimetype="image/svg+xml")

# --- Batch plotting endpoints for 4 simultaneous drawings ---

@app.route("/detect_axidraw", methods=["GET"])
def detect_axidraw():
    """Detect AxiDraw plotters"""
    ports = BATCH_PLOTTERS.detect_plotters()
    return jsonify({"ports": ports})

@app.route("/connect_batch", methods=["POST"])
def connect_batch():
    """Connect to multiple AxiDraw plotters"""
    data = request.get_json(force=True) or {}
    ports = data.get("ports", [])
    
    if not ports:
        # Auto-detect if no ports specified
        ports = BATCH_PLOTTERS.detect_plotters()
    
    connected = BATCH_PLOTTERS.connect_plotters(ports)
    
    return jsonify({
        "connected": connected,
        "count": len(connected),
        "ready": len(connected) > 0
    })

@app.route("/plot_batch", methods=["POST"])
def plot_batch():
    """Send batch of SVG files to plotters"""
    data = request.get_json(force=True) or {}
    filenames = data.get("filenames", [])
    
    if not filenames:
        return jsonify({"error": "No filenames provided"}), 400
    
    # Convert filenames to full paths
    svg_files = []
    for filename in filenames:
        svg_path = OUT_DIR / filename
        if svg_path.exists():
            svg_files.append(str(svg_path))
    
    if not svg_files:
        return jsonify({"error": "No valid SVG files found"}), 404
    
    # Enqueue batch
    if BATCH_PLOTTERS.enqueue_batch(svg_files):
        return jsonify({
            "status": "batch_enqueued",
            "files": filenames[:len(BATCH_PLOTTERS.workers)]  # Only files that will be plotted
        })
    else:
        return jsonify({"error": "Failed to enqueue batch"}), 500

@app.route("/batch_status", methods=["GET"])
def batch_status():
    """Get status of batch plotting"""
    status = BATCH_PLOTTERS.status()
    
    # Add summary info
    status['ready'] = status['ready_for_batch']
    status['worker_count'] = len(BATCH_PLOTTERS.workers)
    
    return jsonify(status)

@app.route("/pause_batch", methods=["POST"])
def pause_batch():
    """Pause/resume all plotters"""
    data = request.get_json(force=True) or {}
    on = data.get("on", True)
    BATCH_PLOTTERS.pause_all(on)
    return jsonify({"status": "paused" if on else "resumed"})

@app.route("/stop_batch", methods=["POST"])
def stop_batch():
    """Emergency stop all plotters"""
    BATCH_PLOTTERS.stop_all()
    return jsonify({"status": "stopped"})

@app.route("/test_batch", methods=["POST"])
def test_batch():
    """Send test pattern to all plotters"""
    BATCH_PLOTTERS.test_pattern()
    return jsonify({"status": "test_pattern_sent"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8008, debug=True)