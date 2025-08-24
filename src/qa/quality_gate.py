# src/qa/quality_gate.py
from __future__ import annotations
import io, os, math, tempfile
from typing import List, Tuple, Dict, Any
import numpy as np
from PIL import Image, ImageDraw
from skimage.metrics import structural_similarity as ssim

try:
    from scipy.spatial import cKDTree
    SCIPY_OK = True
except Exception:
    SCIPY_OK = False

# ---------- SVG -> polylines (via svgpathtools) ----------
def svg_bytes_to_polylines(svg_bytes: bytes, flatness: float = 0.5):
    from svgpathtools import svg2paths2  # type: ignore
    with tempfile.NamedTemporaryFile(delete=False, suffix=".svg") as tmp:
        tmp.write(svg_bytes)
        tmp_path = tmp.name
    try:
        paths, attrs, svgattr = svg2paths2(tmp_path)
    finally:
        try: os.remove(tmp_path)
        except Exception: pass

    width = _parse_len(svgattr.get("width"))
    height = _parse_len(svgattr.get("height"))
    vb = svgattr.get("viewBox")
    if (not width or not height) and vb:
        vb_vals = [float(x) for x in vb.replace(",", " ").split() if x.strip()]
        if len(vb_vals) == 4:
            width = width or vb_vals[2]
            height = height or vb_vals[3]
    width = float(width or 1000.0)
    height = float(height or 1000.0)

    polys: List[List[Tuple[float,float]]] = []
    for p in paths:
        L = p.length(error=1e-5)
        if L <= 0: 
            continue
        n = max(2, int(L / max(1e-3, flatness)))
        pts = []
        for i in range(n + 1):
            s = (i / n) * L
            t = p.ilength(s, error=1e-5) / L if L > 0 else 0.0
            z = p.point(t)
            pts.append((float(z.real), float(z.imag)))
        polys.append(pts)
    return polys, width, height

def _parse_len(val):
    if not val: return None
    try: return float(str(val).replace("px","").replace("mm","").strip())
    except Exception: return None

# ---------- Metrics ----------
def _stroke_length(pl):
    if len(pl) < 2: return 0.0
    a = np.asarray(pl, np.float32)
    seg = a[1:] - a[:-1]
    return float(np.linalg.norm(seg, axis=-1).sum())

def _spatial_coverage(polys, w, h):
    xs=[]; ys=[]
    for pl in polys:
        if not pl: continue
        arr = np.asarray(pl, np.float32)
        xs += [arr[:,0].min(), arr[:,0].max()]
        ys += [arr[:,1].min(), arr[:,1].max()]
    if not xs: return 0.0
    cov = (max(xs)-min(xs)) * (max(ys)-min(ys))
    return float(cov / max(w*h, 1.0))

def _sample_points(polys, step=6):
    pts = []
    for pl in polys:
        if len(pl) < 2: 
            continue
        arr = np.asarray(pl, np.float32)
        for i in range(0, len(arr), step):
            pts.append(arr[i])
        if len(arr) > 0:
            pts.append(arr[-1])
    if not pts: 
        return np.zeros((0,2), np.float32)
    return np.asarray(pts, np.float32)

def _vector_hausdorff(a_pts, b_pts):
    if a_pts.shape[0] == 0 or b_pts.shape[0] == 0:
        return 1e9
    if SCIPY_OK:
        ka = cKDTree(a_pts); kb = cKDTree(b_pts)
        da, _ = kb.query(a_pts, k=1)
        db, _ = ka.query(b_pts, k=1)
        return float(max(da.max(), db.max()))
    # fallback: approximate with brute subsets
    da = np.sqrt(((a_pts[:,None,:]-b_pts[None,:,:])**2).sum(-1)).min(axis=1)
    db = np.sqrt(((b_pts[:,None,:]-a_pts[None,:,:])**2).sum(-1)).min(axis=1)
    return float(max(da.max(), db.max()))

def _render(polys, w, h, px=2048, stroke_px=3):
    # normalize to fit canvas with padding
    canvas = Image.new("L", (px, px), 255)
    draw = ImageDraw.Draw(canvas)
    xs=[]; ys=[]
    for pl in polys:
        if not pl: continue
        arr = np.asarray(pl, np.float32)
        xs += [arr[:,0].min(), arr[:,0].max()]
        ys += [arr[:,1].min(), arr[:,1].max()]
    if xs:
        minx, maxx = min(xs), max(xs)
        miny, maxy = min(ys), max(ys)
    else:
        minx=miny=0.0; maxx=w; maxy=h
    bw = max(maxx-minx, 1e-6); bh = max(maxy-miny, 1e-6)
    pad = 0.05
    sx = sy = (1.0 - 2*pad) * px / max(bw, bh)
    ox = pad*px - minx*sx + (px - (bw*sx))*0.5
    oy = pad*px - miny*sy + (px - (bh*sy))*0.5
    for pl in polys:
        if len(pl) < 2: 
            continue
        coords=[]
        for (x,y) in pl:
            coords.append((x*sx+ox, y*sy+oy))
        draw.line(coords, fill=0, width=stroke_px, joint="curve")
    return np.asarray(canvas, np.float32)/255.0

def compute_metrics(stage0_polys, stage0_w, stage0_h, stagek_polys, stagek_w, stagek_h):
    # Raster SSIM
    im0 = _render(stage0_polys, stage0_w, stage0_h)
    imk = _render(stagek_polys, stagek_w, stagek_h)
    s = ssim(im0, imk, data_range=1.0)

    # Vector Hausdorff (normalize by stage0 diagonal)
    a = _sample_points(stage0_polys, step=6)
    b = _sample_points(stagek_polys, step=6)
    hd = _vector_hausdorff(a, b)
    diag = math.hypot(stage0_w, stage0_h) or 1.0
    nhd = float(hd / diag)

    # Coverage & stroke stats
    cov0 = _spatial_coverage(stage0_polys, stage0_w, stage0_h)
    covk = _spatial_coverage(stagek_polys, stagek_w, stagek_h)
    sc0 = max(1, len(stage0_polys))
    sck = len(stagek_polys)
    # avg length ratio (robustness)
    L0 = sum(_stroke_length(pl) for pl in stage0_polys) / sc0
    Lk = (sum(_stroke_length(pl) for pl in stagek_polys) / max(1, sck))
    return {
        "ssim": float(s),
        "hausdorff_norm": nhd,
        "coverage0": float(cov0),
        "coveragek": float(covk),
        "coverage_ratio": float(covk / max(cov0, 1e-6)),
        "stroke_ratio": float(sck / sc0),
        "avglen_ratio": float(Lk / max(L0, 1e-6)),
    }

def pass_fail(metrics: Dict[str, float], stage: int, allow_abstract: bool) -> bool:
    # Conservative, portrait-safe thresholds tuned for A3 vectors
    ssim_min = {1:0.92, 2:0.86, 3:(0.75 if not allow_abstract else 0.65), 4:(0.60 if allow_abstract else 0.70)}
    haus_max = {1:0.06, 2:0.10, 3:(0.16 if not allow_abstract else 0.22), 4:(0.26 if allow_abstract else 0.20)}
    cov_minr = {1:0.85, 2:0.70, 3:(0.55 if not allow_abstract else 0.40), 4:(0.35 if allow_abstract else 0.50)}
    stroke_minr = {1:0.80, 2:0.60, 3:(0.40 if not allow_abstract else 0.25), 4:(0.22 if allow_abstract else 0.35)}

    return (
        metrics["ssim"] >= ssim_min.get(stage, 0.5) and
        metrics["hausdorff_norm"] <= haus_max.get(stage, 0.3) and
        metrics["coverage_ratio"] >= cov_minr.get(stage, 0.3) and
        metrics["stroke_ratio"] >= stroke_minr.get(stage, 0.2)
    )

def auto_backoff(intensity: float, randomness: float, stage: int, allow_abstract: bool):
    """
    On failure, suggest a softer pass:
    - reduce intensity & randomness a bit
    - for stage 4, disable allow_abstract on retry (optional)
    """
    new_int = max(0.0, min(1.0, intensity * 0.85))
    new_rand = max(0.0, min(1.0, randomness * 0.90))
    new_allow = False if (stage == 4 and allow_abstract) else allow_abstract
    return new_int, new_rand, new_allow