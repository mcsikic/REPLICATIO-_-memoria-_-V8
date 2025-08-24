# Installation Guide

## Prerequisites

- Python 3.8 or higher
- pip package manager
- 500MB free disk space

## Step 1: Clone Repository

```bash
git clone https://github.com/yourusername/replicatio-memoria.git
cd replicatio-memoria
```

## Step 2: Create Virtual Environment (Recommended)

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
# On macOS/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

## Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Core Dependencies
- numpy>=1.21.0
- scipy>=1.10.0
- flask>=2.0.0
- flask-cors>=3.0.0
- svgpathtools>=1.4.0
- Pillow>=10.0.0
- scikit-image>=0.22.0

### Optional Dependencies
- torch>=2.0.0 (for NEF - Neural Emotion Field)
- pyaxidraw>=3.0.0 (for pen plotter control)

## Step 4: Verify Installation

```bash
# Test CLI
python -m src.cli.replicatio_run_qa --help

# Test with sample file
python -m src.cli.replicatio_run_qa \
    --in sample_drawing.svg \
    --outdir test_output \
    --preset conservative \
    --skip_qa
```

## Step 5: Launch Web Interface

```bash
python api/api_server.py
```

Open browser to: http://localhost:8001

## Troubleshooting

### ModuleNotFoundError: No module named 'torch'
NEF (Neural Emotion Field) is optional. The system works without it:
```bash
# Skip torch installation if you don't need NEF
pip install -r requirements.txt --ignore-installed torch
```

### Port 8001 already in use
```bash
# Find and kill the process
lsof -i :8001
kill <PID>

# Or use a different port
python api/api_server.py --port 8002
```

### SVG parsing errors
Make sure your SVG files are valid:
- Use Inkscape or Adobe Illustrator to save as "Plain SVG"
- Avoid complex filters and effects
- Convert text to paths

## Docker Installation (Alternative)

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8001

CMD ["python", "api/api_server.py"]
```

Build and run:
```bash
docker build -t replicatio .
docker run -p 8001:8001 replicatio
```

## Development Setup

For contributing:
```bash
# Install dev dependencies
pip install pytest black flake8

# Run tests
pytest tests/

# Format code
black src/

# Lint
flake8 src/
```