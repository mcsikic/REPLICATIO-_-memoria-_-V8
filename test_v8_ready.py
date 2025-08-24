import sys

def check_v8_requirements():
    errors = []
    
    # Check PyTorch
    try:
        import torch
        print(f"✓ PyTorch {torch.__version__}")
        if torch.backends.mps.is_available():
            print("✓ MPS (Metal) acceleration available")
        else:
            print("⚠ MPS not available, will use CPU")
    except ImportError:
        errors.append("✗ PyTorch not installed")
    
    # Check diffusers
    try:
        from diffusers import AutoencoderKL
        print("✓ Diffusers installed")
    except ImportError:
        errors.append("✗ Diffusers not installed")
    
    # Check other deps
    try:
        import cv2
        print("✓ OpenCV installed")
    except ImportError:
        errors.append("✗ OpenCV not installed")
    
    try:
        import psutil
        print("✓ psutil installed")
    except ImportError:
        errors.append("✗ psutil not installed (needed for memory checks)")
    
    if errors:
        print("\nMissing dependencies:")
        for error in errors:
            print(error)
        print("\nInstall with:")
        print("pip3 install torch torchvision diffusers opencv-python psutil")
        return False
    
    print("\n✅ All V8 requirements satisfied!")
    return True

if __name__ == "__main__":
    if check_v8_requirements():
        print("You can now restart app.py to use V8!")
    else:
        print("\nFix dependencies first.")
        print("\nFor Mac M2, recommended installation:")
        print("pip3 install torch torchvision torchaudio")
        print("pip3 install diffusers transformers accelerate")
        print("pip3 install opencv-python pillow psutil")