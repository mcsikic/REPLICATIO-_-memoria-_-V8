# src/cli/replicatio_run.py
from __future__ import annotations
import argparse, os, sys, json, pathlib

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

try:
    from src.utils.svg_handler import transform_svg_bytes
except Exception as e:
    print("ERROR importing transform_svg_bytes:", e, file=sys.stderr)
    sys.exit(1)

def main():
    p = argparse.ArgumentParser(description="Run REPLICATIO multi-stage transform.")
    p.add_argument("--in", dest="input_svg", required=True)
    p.add_argument("--outdir", required=True)
    p.add_argument("--emotion", default="serenity")
    p.add_argument("--blend_with", default=None)
    p.add_argument("--intensity", type=float, default=0.6)
    p.add_argument("--randomness", type=float, default=0.35)
    p.add_argument("--flatness", type=float, default=0.5)
    p.add_argument("--stages", type=int, default=4)  # Output stages 1-4
    p.add_argument("--allow_abstract", action="store_true")
    p.add_argument("--prefix", default=None)
    args = p.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    in_path = pathlib.Path(args.input_svg)
    prefix = args.prefix or in_path.stem

    with open(in_path, "rb") as f:
        data = f.read()

    # Prepare emotion string
    if args.blend_with:
        emotion_str = f"{args.emotion}+{args.blend_with}"
    else:
        emotion_str = args.emotion

    outputs, explanation = transform_svg_bytes(
        svg_bytes=data,
        emotion=emotion_str,
        intensity=max(0.0, min(1.0, args.intensity)),
        randomness=max(0.0, min(1.0, args.randomness)),
        stages=max(1, int(args.stages)),
        flatness=args.flatness,
        allow_abstract=args.allow_abstract,
    )

    # Save Stage 0 (original) 
    stage0_path = os.path.join(args.outdir, f"{prefix}_stage0_TRUTH.svg")
    with open(stage0_path, "wb") as f:
        f.write(data)
    print(f"Wrote {stage0_path} (original/TRUTH)")

    # Save stages 1-4
    for i, blob in enumerate(outputs, start=1):
        out_path = os.path.join(args.outdir, f"{prefix}_stage{i}.svg")
        with open(out_path, "wb") as f:
            f.write(blob)
        print(f"Wrote {out_path}")

    # Save explanation
    with open(os.path.join(args.outdir, f"{prefix}_explanation.json"), "w", encoding="utf-8") as f:
        json.dump(explanation, f, ensure_ascii=False, indent=2)
    
    print(f"Complete! Generated {len(outputs)+1} stages (0-{len(outputs)})")

if __name__ == "__main__":
    main()