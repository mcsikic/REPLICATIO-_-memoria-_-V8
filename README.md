# REPLICATIO memoria V7 - Museum-Grade Memory Transformation Protocol

[![Version](https://img.shields.io/badge/version-7.0-blue)](https://github.com/yourusername/replicatio-memoria)
[![Python](https://img.shields.io/badge/python-3.8+-green)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-orange)](LICENSE)

Transform vector drawings through neurological memory stages, simulating how human memory degrades and emotionally colors experiences over time.

![Memory Transformation](examples/transformation.png)

## 🎨 What is REPLICATIO?

REPLICATIO memoria is an artistic protocol that processes SVG drawings through 5 stages of memory transformation:

- **Stage 0**: TRUTH - Original drawing (unchanged)
- **Stage 1**: IMMEDIATE (0-1h) - First emotional imprint
- **Stage 2**: CONSOLIDATION (6h) - Structured simplification  
- **Stage 3**: DAY MEMORY (24h) - Expressive abstraction
- **Stage 4**: WEEK MEMORY (7d) - Abstract essence with 3-way branching

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/replicatio-memoria.git
cd replicatio-memoria

# Install dependencies
pip install -r requirements.txt
```

### Web Interface (Easiest)

```bash
# Start the server
python api/api_server.py

# Open in browser
# http://localhost:8001
```

### Command Line

```bash
# Using presets
python -m src.cli.replicatio_run_qa \
    --in sample_drawing.svg \
    --outdir output \
    --preset conservative

# Available presets: conservative, balanced, expressive
```

### Python API

```python
from src.utils.svg_handler import transform_svg_bytes

# Load your drawing
with open('drawing.svg', 'rb') as f:
    svg_data = f.read()

# Transform with conservative preset
outputs, explanation = transform_svg_bytes(
    svg_data,
    emotion="melancholy+serenity",
    intensity=0.55,
    randomness=0.30,
    stages=4
)

# Save stages
for i, stage_svg in enumerate(outputs, start=1):
    with open(f'stage_{i}.svg', 'wb') as f:
        f.write(stage_svg)
```

## 🎭 Museum Presets

### Conservative
- **Use for**: Portraits, delicate drawings
- **Character**: Gentle transformation, highly recognizable
- **Settings**: intensity=0.55, randomness=0.30

### Balanced  
- **Use for**: General artwork
- **Character**: Visible transformation, still legible
- **Settings**: intensity=0.65, randomness=0.35

### Expressive
- **Use for**: Abstract pieces
- **Character**: Strong transformation, Stage 4 may abstract
- **Settings**: intensity=0.75, randomness=0.45

## 🧠 Available Emotions

Core emotions with neurotransmitter profiles:

- `serenity` - Calm, balanced (Serotonin++, GABA+)
- `melancholy` - Sad, contemplative (Serotonin--, Dopamine-)
- `anxiety` - Tense, fragmented (Cortisol++, Norepinephrine++)
- `euphoria` - Joyful, expansive (Dopamine+++, Endorphins++)
- `nostalgia` - Wistful, soft (Acetylcholine+, Oxytocin+)
- `confusion` - Chaotic, uncertain (Mixed profile)
- `clarity` - Sharp, focused (Acetylcholine++, Dopamine+)
- `tenderness` - Gentle, warm (Oxytocin++, Endorphins+)
- `rage` - Aggressive, sharp (Norepinephrine+++, Testosterone++)
- `dissolution` - Fading, ethereal (All neurotransmitters--)

## 🔧 Advanced Usage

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
    --allow_abstract
```

### Quality Gates

The system includes automatic quality validation:
- SSIM (structural similarity) 
- Hausdorff distance (vector fidelity)
- Coverage ratios
- Auto-backoff on quality failures

### Stage 4 Branching

V7 introduces deterministic 3-way branching for Stage 4:
- **33% Gentle** - Close to Stage 3
- **33% Expressive** - With ghost echoes
- **33% Abstract** - Full transformation

## 📁 Project Structure (Minimal)

```
REPLICATIO_V7_GITHUB/
├── src/
│   ├── core/               # Memory & emotion engines
│   ├── utils/              # SVG handler (main transform)
│   ├── ai/                 # Neural Emotion Field
│   ├── qa/                 # Quality gate system
│   └── cli/                # Command-line tools
├── api/
│   ├── api_server.py       # Flask server
│   ├── replicatio_memoria_interface.html
│   ├── uploads/            # Input files (empty)
│   └── outputs/            # Generated files (empty)
├── requirements.txt        # Python dependencies
├── sample_drawing.svg      # Test file
└── README.md              # This file
```

**Total size: <500KB** (cleaned for distribution)

## 🎯 Key Features

- **No Sudden Cliffs** - Smooth memory progression
- **Composition-Agnostic** - Works on portraits, grids, calligraphy, ornaments
- **Museum-Ready** - Three tested presets for exhibitions
- **Quality Assured** - Automatic validation and backoff
- **Plotter-Safe** - Bounded coordinates for pen plotters
- **Fast Generation** - <10s for live installations

## 🖼️ Examples

### Conservative Preset
Input → Stage 1 → Stage 2 → Stage 3 → Stage 4
[Gentle progression, face remains recognizable]

### Expressive Preset  
Input → Stage 1 → Stage 2 → Stage 3 → Stage 4
[Strong transformation, abstract essence]

## 📊 Technical Details

### Memory Engines
- **Neurological**: Hebbian learning, attention saccades, Ebbinghaus forgetting
- **Emotional**: Neurotransmitter-based transformations
- **Entropy**: Thermodynamic degradation via Second Law
- **Phenomenological**: Qualia and subjective experience

### Quality Thresholds

| Stage | SSIM Min | Hausdorff Max | Coverage Min | Stroke Min |
|-------|----------|---------------|--------------|------------|
| 1 | 0.92 | 0.06 | 85% | 80% |
| 2 | 0.86 | 0.10 | 70% | 60% |
| 3 | 0.75 | 0.16 | 55% | 40% |
| 4 | 0.60 | 0.26 | 35% | 22% |

## 🏛️ Museum Installation

For live exhibitions with pen plotters:

1. Set up 4 AxiDraw plotters
2. Launch web interface
3. Audience uploads drawing
4. Select Conservative preset
5. Click "Generate Memory"
6. Send Stages 1-4 to plotters
7. Watch memory evolution in real-time

## 🤝 Contributing

Contributions welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) first.

## 📄 License

MIT License - see [LICENSE](LICENSE) file

## 🙏 Acknowledgments

- Developed for Saatchi Gallery exhibition
- Inspired by neuroscience of memory formation
- Built with Flask, NumPy, svgpathtools

## 📚 Citation

```bibtex
@software{replicatio_memoria_v7,
  title = {REPLICATIO memoria: Museum-Grade Memory Transformation Protocol},
  version = {7.0},
  year = {2024},
  url = {https://github.com/yourusername/replicatio-memoria}
}
```

---

**Ready for museum installation. No sudden cliffs. No collapse.**