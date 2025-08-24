#!/usr/bin/env python3
"""
REPLICATIO memoria V7 - Minimal API Server
Stripped-down version for GitHub distribution
"""

from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
import os
import time
from pathlib import Path
import tempfile

# Import the core transformation
from src.utils.svg_handler import transform_svg_bytes

app = Flask(__name__)
CORS(app)

# Configuration
UPLOAD_FOLDER = Path('uploads')
OUTPUT_FOLDER = Path('outputs')
UPLOAD_FOLDER.mkdir(exist_ok=True)
OUTPUT_FOLDER.mkdir(exist_ok=True)

@app.route('/')
def index():
    """Serve the interface"""
    return send_file('replicatio_memoria_interface.html')

@app.route('/process_replicatio', methods=['POST'])
def process_replicatio():
    """Process drawing through the protocol"""
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    try:
        # Get parameters
        emotion = request.form.get('emotion', 'nostalgia')
        intensity = float(request.form.get('intensity', 0.7))
        stages = int(request.form.get('stages', 4))
        randomness = float(request.form.get('randomness', 0.35))
        
        # Read SVG data
        svg_data = file.read()
        
        # Transform through protocol
        outputs, explanation = transform_svg_bytes(
            svg_data,
            emotion=emotion,
            intensity=intensity,
            randomness=randomness,
            stages=stages,
            allow_abstract=False
        )
        
        # Save outputs
        timestamp = int(time.time())
        result_files = []
        
        # Save original as Stage 0
        stage0_path = OUTPUT_FOLDER / f"{timestamp}_stage0_TRUTH.svg"
        with open(stage0_path, 'wb') as f:
            f.write(svg_data)
        result_files.append(stage0_path.name)
        
        # Save transformed stages
        for i, stage_svg in enumerate(outputs, start=1):
            filename = f"{timestamp}_stage{i}.svg"
            filepath = OUTPUT_FOLDER / filename
            with open(filepath, 'wb') as f:
                f.write(stage_svg)
            result_files.append(filename)
        
        return jsonify({
            'success': True,
            'files': result_files,
            'explanation': explanation
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/svg/<filename>')
def serve_svg(filename):
    """Serve SVG files"""
    return send_from_directory(OUTPUT_FOLDER, filename)

@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'version': 'V7'})

@app.route('/system_stats')
def system_stats():
    """Basic system stats"""
    return jsonify({
        'generation': 0,
        'totalProcessed': len(list(OUTPUT_FOLDER.glob('*.svg'))),
        'uptime': time.time()
    })

if __name__ == '__main__':
    print("""
╔═══════════════════════════════════════════════════════════════╗
║          REPLICATIO memoria V7 - Museum Protocol             ║
║                                                               ║
║  Access the interface at: http://localhost:8001              ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
    """)
    
    app.run(host='0.0.0.0', port=8001, debug=False)