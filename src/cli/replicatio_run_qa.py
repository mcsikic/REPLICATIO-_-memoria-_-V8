# src/cli/replicatio_run_qa.py
from __future__ import annotations
import argparse, os, sys, json, pathlib, tempfile
from typing import List, Tuple

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

try:
    from src.utils.svg_handler import transform_svg_bytes
except Exception as e:
    print("ERROR importing transform_svg_bytes:", e, file=sys.stderr)
    sys.exit(1)

from src.qa.quality_gate import (
    svg_bytes_to_polylines, compute_metrics, pass_fail, auto_backoff
)

# V7 Presets for museum-grade output
PRESETS = {
    "conservative": {
        "emotion": "melancholy",
        "blend_with": "serenity",
        "intensity": 0.55,
        "randomness": 0.30,
        "allow_abstract": False,
        "description": "Gentle transformation, highly recognizable"
    },
    "balanced": {
        "emotion": "nostalgia",
        "blend_with": "serenity",
        "intensity": 0.65,
        "randomness": 0.35,
        "allow_abstract": False,
        "description": "Visible transformation, still legible"
    },
    "expressive": {
        "emotion": "euphoria",
        "blend_with": "melancholy",
        "intensity": 0.75,
        "randomness": 0.45,
        "allow_abstract": True,
        "description": "Strong transformation, Stage 4 may abstract"
    }
}

def _run_once(data: bytes, emotion: str, intensity: float, randomness: float, stages: int, flatness: float, allow_abstract: bool):
    return transform_svg_bytes(
        svg_bytes=data,
        emotion=emotion,
        intensity=intensity,
        randomness=randomness,
        stages=stages,
        flatness=flatness,
        allow_abstract=allow_abstract,
    )

def main():
    p = argparse.ArgumentParser(description="Run REPLICATIO multi-stage transform with QA.")
    p.add_argument("--in", dest="input_svg", required=True)
    p.add_argument("--outdir", required=True)
    
    # Preset option (V7)
    p.add_argument("--preset", choices=["conservative", "balanced", "expressive"],
                   help="Use a preset configuration")
    
    # Manual options (override preset if specified)
    p.add_argument("--emotion", default=None)
    p.add_argument("--blend_with", default=None)
    p.add_argument("--intensity", type=float, default=None)
    p.add_argument("--randomness", type=float, default=None)
    p.add_argument("--flatness", type=float, default=0.5)
    p.add_argument("--stages", type=int, default=4)  # Output stages 1-4
    p.add_argument("--allow_abstract", action="store_true", default=None)
    p.add_argument("--prefix", default=None)
    p.add_argument("--skip_qa", action="store_true", help="Skip quality checks")
    args = p.parse_args()
    
    # Apply preset if specified
    if args.preset:
        preset = PRESETS[args.preset]
        if args.emotion is None:
            args.emotion = preset["emotion"]
        if args.blend_with is None:
            args.blend_with = preset.get("blend_with")
        if args.intensity is None:
            args.intensity = preset["intensity"]
        if args.randomness is None:
            args.randomness = preset["randomness"]
        if args.allow_abstract is None:
            args.allow_abstract = preset["allow_abstract"]
        print(f"Using preset '{args.preset}': {preset['description']}")
    
    # Set defaults for any remaining None values
    args.emotion = args.emotion or "serenity"
    args.intensity = args.intensity if args.intensity is not None else 0.6
    args.randomness = args.randomness if args.randomness is not None else 0.35
    args.allow_abstract = args.allow_abstract if args.allow_abstract is not None else False

    os.makedirs(args.outdir, exist_ok=True)
    with open(args.input_svg, "rb") as f:
        data = f.read()

    # Prepare emotion string
    if args.blend_with:
        emotion_str = f"{args.emotion}+{args.blend_with}"
    else:
        emotion_str = args.emotion
        
    prefix = args.prefix or pathlib.Path(args.input_svg).stem

    def write_outputs(original: bytes, blobs: List[bytes], explanation: dict, tag: str):
        # Write Stage 0 (original)
        stage0_path = os.path.join(args.outdir, f"{prefix}_{tag}_stage0_TRUTH.svg")
        with open(stage0_path, "wb") as f:
            f.write(original)
        print(f"Wrote {stage0_path}")
        
        # Write stages 1-N
        for i, blob in enumerate(blobs, start=1):
            out_path = os.path.join(args.outdir, f"{prefix}_{tag}_stage{i}.svg")
            with open(out_path, "wb") as f:
                f.write(blob)
            print(f"Wrote {out_path}")
            
        # Write explanation with QA metrics
        with open(os.path.join(args.outdir, f"{prefix}_{tag}_explanation.json"), "w", encoding="utf-8") as f:
            json.dump(explanation, f, ensure_ascii=False, indent=2)

    # ---- First pass
    blobs, expl = _run_once(
        data, emotion_str, args.intensity, args.randomness, args.stages,
        args.flatness, args.allow_abstract
    )
    
    if args.skip_qa:
        write_outputs(data, blobs, expl, "no_qa")
        print("QA: Skipped (--skip_qa flag)")
        return

    # Load stage 0 vectors for metrics
    stage0_polys, w0, h0 = svg_bytes_to_polylines(data, flatness=args.flatness)

    # QA check stages 1..N
    failed = []
    for s in range(len(blobs)):
        stage_num = s + 1  # stages are 1-indexed
        polys_k, wk, hk = svg_bytes_to_polylines(blobs[s], flatness=args.flatness)
        m = compute_metrics(stage0_polys, w0, h0, polys_k, wk, hk)
        ok = pass_fail(m, stage_num, args.allow_abstract)
        expl.setdefault("qa", {})[f"stage{stage_num}"] = {"metrics": m, "pass": ok}
        
        # Create quality summary
        summary = f"S{stage_num}: SSIM={m['ssim']:.2f}, HD={m['hausdorff_norm']:.3f}, Cov={m['coverage_ratio']:.2f}, Str={m['stroke_ratio']:.2f}"
        expl.setdefault("qa_summary", []).append(summary)
        
        if not ok:
            failed.append(stage_num)
            print(f"  Stage {stage_num}: FAILED - {summary}")
        else:
            print(f"  Stage {stage_num}: PASS - {summary}")

    if not failed:
        write_outputs(data, blobs, expl, "pass")
        print("\n✓ QA: All stages passed quality thresholds")
        return

    # ---- One auto-backoff retry if any stage failed
    print(f"\n⚠ QA: Stages {failed} failed. Attempting backoff...")
    bi, br, ab = args.intensity, args.randomness, args.allow_abstract
    for s in failed:
        bi, br, ab = auto_backoff(bi, br, s, ab)
    
    print(f"  Backoff params: intensity={bi:.2f}, randomness={br:.2f}, allow_abstract={ab}")

    blobs2, expl2 = _run_once(
        data, emotion_str, bi, br, args.stages,
        args.flatness, ab
    )

    # Re-check with backoff parameters
    still_failed = []
    for s in range(len(blobs2)):
        stage_num = s + 1
        polys_k, wk, hk = svg_bytes_to_polylines(blobs2[s], flatness=args.flatness)
        m = compute_metrics(stage0_polys, w0, h0, polys_k, wk, hk)
        ok = pass_fail(m, stage_num, ab)
        expl2.setdefault("qa", {})[f"stage{stage_num}"] = {"metrics": m, "pass": ok}
        
        summary = f"S{stage_num}: SSIM={m['ssim']:.2f}, HD={m['hausdorff_norm']:.3f}, Cov={m['coverage_ratio']:.2f}, Str={m['stroke_ratio']:.2f}"
        expl2.setdefault("qa_summary", []).append(summary)
        
        if not ok:
            still_failed.append(stage_num)
            print(f"  Stage {stage_num} (backoff): FAILED - {summary}")
        else:
            print(f"  Stage {stage_num} (backoff): PASS - {summary}")

    # Add backoff info to explanation
    expl2["backoff_applied"] = {
        "original_intensity": args.intensity,
        "original_randomness": args.randomness,
        "original_allow_abstract": args.allow_abstract,
        "backoff_intensity": bi,
        "backoff_randomness": br,
        "backoff_allow_abstract": ab
    }

    tag = "pass_after_backoff" if not still_failed else "backoff_with_warnings"
    write_outputs(data, blobs2, expl2, tag)
    
    if still_failed:
        print(f"\n⚠ QA: Stages {still_failed} still below thresholds after backoff")
        print("  Consider: Lower intensity, less randomness, or simpler input")
    else:
        print("\n✓ QA: All stages passed after backoff adjustment")

if __name__ == "__main__":
    main()