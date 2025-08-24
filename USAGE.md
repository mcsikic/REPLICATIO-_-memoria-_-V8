# Usage Guide

## Web Interface (Recommended)

### 1. Start the Server
```bash
python api/api_server.py
```

### 2. Open Browser
Navigate to: http://localhost:8001

### 3. Upload Drawing
- Click or drag SVG file to upload area
- Preview will appear

### 4. Select Preset
Choose from dropdown:
- **Conservative** - Gentle (for portraits)
- **Balanced** - Moderate (general use)  
- **Expressive** - Strong (can abstract)

### 5. Generate
Click "Generate Memory" button

### 6. Download Results
- Stage 0: Original (TRUTH)
- Stage 1: Immediate memory
- Stage 2: Consolidation
- Stage 3: Day memory
- Stage 4: Week memory

## Command Line Interface

### Basic Usage with Presets

```bash
# Conservative preset (gentle)
python -m src.cli.replicatio_run_qa \
    --in portrait.svg \
    --outdir output \
    --preset conservative

# Balanced preset (moderate)
python -m src.cli.replicatio_run_qa \
    --in drawing.svg \
    --outdir output \
    --preset balanced

# Expressive preset (strong)
python -m src.cli.replicatio_run_qa \
    --in abstract.svg \
    --outdir output \
    --preset expressive
```

### Custom Parameters

```bash
python -m src.cli.replicatio_run_qa \
    --in drawing.svg \
    --outdir output \
    --emotion nostalgia \
    --blend_with serenity \
    --intensity 0.7 \
    --randomness 0.4 \
    --stages 4 \
    --allow_abstract \
    --skip_qa
```

### Parameters Explained

- `--in`: Input SVG file path
- `--outdir`: Output directory for results
- `--preset`: Use preset (conservative/balanced/expressive)
- `--emotion`: Primary emotion (see list below)
- `--blend_with`: Secondary emotion for blending
- `--intensity`: Transformation strength (0.0-1.0)
- `--randomness`: Stochastic variation (0.0-1.0)
- `--stages`: Number of stages to generate (1-4)
- `--allow_abstract`: Enable looser constraints for Stage 4
- `--skip_qa`: Skip quality validation checks

## Python API

### Basic Example

```python
from src.utils.svg_handler import transform_svg_bytes

# Load SVG
with open('drawing.svg', 'rb') as f:
    svg_data = f.read()

# Transform with default settings
outputs, explanation = transform_svg_bytes(
    svg_data,
    emotion="nostalgia",
    intensity=0.6,
    randomness=0.35,
    stages=4
)

# Save outputs
for i, stage_svg in enumerate(outputs, start=1):
    with open(f'stage_{i}.svg', 'wb') as f:
        f.write(stage_svg)
```

### Using Presets in Python

```python
# Conservative preset values
outputs, _ = transform_svg_bytes(
    svg_data,
    emotion="melancholy+serenity",
    intensity=0.55,
    randomness=0.30,
    stages=4,
    allow_abstract=False
)

# Balanced preset values
outputs, _ = transform_svg_bytes(
    svg_data,
    emotion="nostalgia+serenity",
    intensity=0.65,
    randomness=0.35,
    stages=4,
    allow_abstract=False
)

# Expressive preset values
outputs, _ = transform_svg_bytes(
    svg_data,
    emotion="euphoria+melancholy",
    intensity=0.75,
    randomness=0.45,
    stages=4,
    allow_abstract=True
)
```

### Emotion Blending

```python
# Single emotion
outputs, _ = transform_svg_bytes(svg_data, emotion="anxiety")

# Blended emotions (use + separator)
outputs, _ = transform_svg_bytes(svg_data, emotion="nostalgia+serenity")
```

## Available Emotions

### Core Set
- `serenity` - Calm, balanced
- `melancholy` - Sad, heavy
- `anxiety` - Fragmented, tense
- `euphoria` - Joyful, expansive
- `nostalgia` - Wistful, soft
- `confusion` - Chaotic, uncertain
- `clarity` - Sharp, focused
- `tenderness` - Gentle, warm
- `rage` - Aggressive, sharp
- `dissolution` - Fading, ethereal

### Emotion Recommendations

| Drawing Type | Recommended Emotion | Intensity |
|--------------|-------------------|-----------|
| Portraits | melancholy+serenity | 0.5-0.6 |
| Landscapes | nostalgia | 0.6-0.7 |
| Abstract | confusion+euphoria | 0.7-0.9 |
| Technical | clarity | 0.4-0.5 |
| Organic | tenderness+dissolution | 0.5-0.7 |

## Output Structure

```
output/
├── drawing_pass_stage0_TRUTH.svg    # Original
├── drawing_pass_stage1.svg          # Immediate (0-1h)
├── drawing_pass_stage2.svg          # Consolidation (6h)
├── drawing_pass_stage3.svg          # Day memory (24h)
├── drawing_pass_stage4.svg          # Week memory (7d)
└── drawing_pass_explanation.json    # Metadata and metrics
```

## Quality Gates

The system automatically validates output quality:

- **SSIM**: Structural similarity (how recognizable)
- **Hausdorff**: Vector distance (geometric fidelity)
- **Coverage**: Spatial distribution
- **Stroke ratio**: Line preservation

If quality fails, auto-backoff adjusts parameters.

## Tips for Best Results

1. **Input Quality**: Use clean SVG files without filters
2. **Portrait Mode**: Use Conservative preset
3. **Abstract Art**: Use Expressive preset with allow_abstract
4. **Batch Processing**: Use Python API for multiple files
5. **Plotter Output**: All stages are plotter-safe

## Troubleshooting

### "4 lines" output
- Reduce intensity
- Use Conservative preset
- Decrease randomness

### Stage 0 modified
- Bug - report issue
- Stage 0 should always be original

### Quality failures
- System auto-adjusts
- Try different preset
- Check input SVG validity

### NEF not working
- Optional feature
- Install torch for NEF
- Works fine without it