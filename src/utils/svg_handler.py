"""
emotional_engine.py
-------------------
Museum-grade emotional interpretation engine for vector drawings.

Design goals
- Robust: type-hinted, documented, defensive.
- Modular: clear separation between parsing, emotion transforms, and memory synthesis.
- Minimal deps: uses built-in XML parsing. Optional svgelements for richer path support.
- Production-friendly: deterministic, pure functions; logging hooks; explicit parameters.

Public API
- load_svg_polylines(svg_bytes) -> SVGDocument
- emotional_transform(doc, emotion, intensity, stage, memory) -> (SVGDocument, MemoryState)
- save_svg_polylines(doc, out_path)
- transform_svg_bytes(svg_bytes, emotion, intensity, stages=4) -> (List[bytes], Dict)

Author: MCSK + collaborator
License: MIT
"""
from __future__ import annotations

import math
import re
import io
import logging
import hashlib
import struct
import numpy as np
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict, Any
from xml.etree import ElementTree as ET

# ---- Logging ---------------------------------------------------------------
logger = logging.getLogger("emotional_engine")
if not logger.handlers:
    handler = logging.StreamHandler()
    fmt = logging.Formatter("[%(levelname)s] %(name)s: %(message)s")
    handler.setFormatter(fmt)
    logger.addHandler(handler)
logger.setLevel(logging.INFO)

Point = Tuple[float, float]
Polyline = List[Point]


# ---- Data structures -------------------------------------------------------

@dataclass
class SVGDocument:
    width: float
    height: float
    polylines: List[Polyline] = field(default_factory=list)
    viewbox: Optional[Tuple[float, float, float, float]] = None
    meta: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StrokeTag:
    """Per-stroke memory: persistence & emotional bias."""
    persistence: float = 0.7      # 0..1 probability to survive
    bias: Dict[str, float] = field(default_factory=dict)  # emotion -> weight


@dataclass
class MemoryState:
    """Holds tags per stroke index across stages."""
    stroke_tags: List[StrokeTag] = field(default_factory=list)
    stage_history: int = 0

    def ensure_len(self, n: int):
        while len(self.stroke_tags) < n:
            self.stroke_tags.append(StrokeTag())


# ---- SVG parsing utilities -------------------------------------------------

_MM_RE = re.compile(r"([0-9.+-eE]+)\s*mm")

def _parse_length_mm(v: Optional[str], default: float) -> float:
    if not v:
        return default
    m = _MM_RE.fullmatch(v.strip())
    if m:
        return float(m.group(1))
    # If unitless or px, do a conservative fallback (assume unit == mm)
    try:
        return float(v)
    except Exception:
        return default


def _path_to_polyline_via_svgelements(path_d: str, flatness: float = 0.5) -> Polyline:
    """Optional: use svgelements for high-fidelity path flattening if available."""
    try:
        from svgelements import Path as SPath  # type: ignore
    except Exception:
        raise RuntimeError(
            "svgelements not available. Install with `pip install svgelements` "
            "or convert your SVG to polylines/lines."
        )
    sp = SPath(path_d)
    pts: Polyline = []
    last = None
    
    # Convert path to points - svgelements API has changed
    # Use point() method to sample the path
    try:
        # Try to get the path length and sample it
        length = sp.length()
        if length > 0:
            # Sample the path at regular intervals
            num_samples = int(length / flatness) + 1
            for i in range(num_samples + 1):
                t = i / num_samples
                p = sp.point(t)
                if p is not None:
                    xy = (float(p.real), float(p.imag))
                    if last is None or (abs(xy[0]-last[0]) > 1e-6 or abs(xy[1]-last[1]) > 1e-6):
                        pts.append(xy)
                        last = xy
    except Exception:
        # Fallback: try to iterate through segments directly
        for segment in sp:
            # Sample each segment
            for t in [0, 0.25, 0.5, 0.75, 1.0]:
                try:
                    p = segment.point(t)
                    if p is not None:
                        xy = (float(p.real), float(p.imag))
                        if last is None or (abs(xy[0]-last[0]) > 1e-6 or abs(xy[1]-last[1]) > 1e-6):
                            pts.append(xy)
                            last = xy
                except:
                    continue
    
    return pts


# ---- NEW: svgpathtools fallback for <path> --------------------------------
def _path_to_polyline_via_svgpathtools(path_d: str, flatness: float = 0.5) -> Polyline:
    """
    High-fidelity path flattening using svgpathtools (already in requirements).
    Samples by arc length for even spacing, avoiding segment density artifacts.
    """
    try:
        from svgpathtools import parse_path  # type: ignore
    except Exception as e:
        raise RuntimeError(
            "svgpathtools not available. Install with `pip install svgpathtools`."
        ) from e

    path = parse_path(path_d)
    total = path.length(error=1e-5)
    if total <= 0:
        return []

    # points per mm ≈ 1/flatness
    n = max(2, int(total / max(1e-3, flatness)))
    pts: Polyline = []
    last = None
    for i in range(n + 1):
        s = (i / n) * total
        # arc-length parameter → 0..1
        t = path.ilength(s, error=1e-5) / path.length(error=1e-5) if total > 0 else 0.0
        p = path.point(t)
        xy = (float(p.real), float(p.imag))
        if last is None or (abs(xy[0] - last[0]) > 1e-6 or abs(xy[1] - last[1]) > 1e-6):
            pts.append(xy)
            last = xy
    return pts


def _element_to_polyline(el: ET.Element, flatness: float = 0.5) -> Optional[Polyline]:
    tag = el.tag.split('}')[-1].lower()
    if tag == "polyline":
        points = el.get("points", "").strip()
        nums = [float(x) for x in re.split(r"[,\s]+", points.strip()) if x]
        if len(nums) < 4:
            return None
        pts = [(nums[i], nums[i+1]) for i in range(0, len(nums)-1, 2)]
        return pts
    if tag == "line":
        x1 = float(el.get("x1", "0")); y1 = float(el.get("y1", "0"))
        x2 = float(el.get("x2", "0")); y2 = float(el.get("y2", "0"))
        return [(x1, y1), (x2, y2)]
    if tag == "path":
        d = el.get("d", "").strip()
        if not d:
            return None
        # Try svgelements first, then svgpathtools
        try:
            return _path_to_polyline_via_svgelements(d, flatness=flatness)
        except Exception:
            try:
                return _path_to_polyline_via_svgpathtools(d, flatness=flatness)
            except Exception as e:
                logger.warning(f"Path element skipped (no path library): {e}")
                return None
    if tag == "polygon":
        points = el.get("points", "").strip()
        nums = [float(x) for x in re.split(r"[,\s]+", points.strip()) if x]
        if len(nums) < 6:
            return None
        pts = [(nums[i], nums[i+1]) for i in range(0, len(nums)-1, 2)]
        # close polygon
        if pts and pts[0] != pts[-1]:
            pts.append(pts[0])
        return pts
    return None


def load_svg_polylines(svg_bytes: bytes, flatness: float = 0.5) -> SVGDocument:
    """
    Parse an SVG into polylines. Supports <polyline>, <line>, <polygon>, and <path> (with svgelements).
    """
    try:
        tree = ET.fromstring(svg_bytes)
    except ET.ParseError as e:
        raise ValueError(f"Invalid SVG XML: {e}") from e

    w = _parse_length_mm(tree.get("width"), 297.0)
    h = _parse_length_mm(tree.get("height"), 420.0)

    vb_attr = tree.get("viewBox")
    viewbox = None
    if vb_attr:
        parts = [float(p) for p in vb_attr.strip().split()]
        if len(parts) == 4:
            viewbox = (parts[0], parts[1], parts[2], parts[3])

    polylines: List[Polyline] = []
    for el in tree.iter():
        pl = _element_to_polyline(el, flatness=flatness)
        if pl:
            polylines.append(pl)

    logger.info(f"Parsed SVG: {len(polylines)} polylines, size=({w}mm x {h}mm)")
    return SVGDocument(width=w, height=h, polylines=polylines, viewbox=viewbox)


# ---- Geometry helpers ------------------------------------------------------

def _polyline_length(pl: Polyline) -> float:
    total = 0.0
    for i in range(1, len(pl)):
        dx = pl[i][0]-pl[i-1][0]
        dy = pl[i][1]-pl[i-1][1]
        total += math.hypot(dx, dy)
    return total


def _resample_polyline(pl: Polyline, step: float) -> Polyline:
    """Uniform resampling at approximately `step` mm spacing."""
    if len(pl) < 2:
        return pl[:]
    pts = [pl[0]]
    accum = 0.0
    for i in range(1, len(pl)):
        x0,y0 = pl[i-1]; x1,y1 = pl[i]
        seglen = math.hypot(x1-x0, y1-y0)
        if seglen == 0:
            continue
        t = step - accum
        while t <= seglen:
            nx = x0 + (x1-x0)*(t/seglen)
            ny = y0 + (y1-y0)*(t/seglen)
            pts.append((nx, ny))
            t += step
        accum = seglen - (t - step)
    if pts[-1] != pl[-1]:
        pts.append(pl[-1])
    return pts


def _jitter_point(p: Point, amp: float, seed: int) -> Point:
    # Stateless pseudo-random based on coordinates + seed for determinism
    x, y = p
    s = math.sin((x*12.9898 + y*78.233 + seed*37.719) * 0.017)  # stable trig hash
    c = math.cos((x*4.123 + y*11.31 + seed*91.17) * 0.019)
    return (x + s*amp, y + c*amp)


def _offset_polyline(pl: Polyline, dx: float, dy: float) -> Polyline:
    return [(x+dx, y+dy) for x,y in pl]


def _simplify_polyline(pl: Polyline, tolerance: float = 1.0) -> Polyline:
    """Simplify polyline using Douglas-Peucker algorithm"""
    if len(pl) <= 2:
        return pl
    
    # Simple point reduction based on distance
    simplified = [pl[0]]
    for i in range(1, len(pl) - 1):
        dist = np.sqrt((pl[i][0] - simplified[-1][0])**2 + 
                      (pl[i][1] - simplified[-1][1])**2)
        if dist > tolerance:
            simplified.append(pl[i])
    simplified.append(pl[-1])
    return simplified

def _smooth_polyline(pl: Polyline, window: int = 5) -> Polyline:
    if window < 3 or len(pl) < window:
        return pl[:]
    out: Polyline = []
    half = window//2
    for i in range(len(pl)):
        xsum = 0.0; ysum = 0.0; n = 0
        for j in range(max(0, i-half), min(len(pl), i+half+1)):
            xsum += pl[j][0]; ysum += pl[j][1]; n += 1
        out.append((xsum/n, ysum/n))
    return out


# ---- Emotion transforms ----------------------------------------------------

def _apply_anxiety(pl: Polyline, intensity: float, seed: int) -> Polyline:
    """
    Anxiety: fragmentation + tremor + micro-oscillation. Higher intensity => more cuts & jitter.
    Visual effect: Breaking apart, nervous energy, interrupted flow
    """
    # Resample for consistent tremor injection
    step = max(0.8 - 0.6*intensity, 0.1)
    res = _resample_polyline(pl, step)
    
    # Much stronger tremor effect - dramatically visible shaking
    tremor = 0.2 + 4.0*intensity  # Dramatically increased for visible difference
    tremored = [_jitter_point(p, tremor, seed) for p in res]

    # More aggressive fragmentation - create visible breaks
    frag_period = max(4, int(12 - 10*intensity))  # More frequent breaks
    out: Polyline = []
    for i, pt in enumerate(tremored):
        if (i % frag_period) == 0 and i != 0 and i < len(tremored) - 1:
            # simulate break by skipping one or two samples
            continue
        out.append(pt)
    return out


def _apply_melancholy(pl: Polyline, intensity: float, seed: int) -> Polyline:
    """
    Melancholy: deceleration + smoothing + gentle sag (gravity-like).
    Visual effect: Drooping, heavy lines, losing energy
    """
    smoothed = _smooth_polyline(pl, window=int(5 + 15*intensity))  # More smoothing
    # Much stronger downward drift - gravity pulling down
    out = []
    for i, (x, y) in enumerate(smoothed):
        # Progressive sagging - more at the end of strokes
        drift = (1.0 + 5.0*intensity) * (i / max(1, len(smoothed)))  # Dramatically increased
        out.append((x, y + drift))
    return out


def _apply_euphoria(pl: Polyline, intensity: float, seed: int) -> Polyline:
    """
    Euphoria: amplify curvature + echo lines.
    Visual effect: Explosive energy, curves bursting outward
    """
    # Much stronger outward expansion - like joy bursting out
    amp = 0.5 + 5.0 * intensity  # Dramatically larger amplitude for visibility
    echoed = []
    center_x = sum(x for x,_ in pl) / len(pl) if pl else 0
    center_y = sum(y for _,y in pl) / len(pl) if pl else 0
    
    for i, (x,y) in enumerate(pl):
        # Expand outward from center with wave motion
        dx = x - center_x
        dy = y - center_y
        dist = math.hypot(dx, dy) or 1.0
        theta = 0.5 * i + seed * 0.1
        expand = 1.0 + (amp * math.sin(theta) * intensity) / dist
        echoed.append((center_x + dx * expand, center_y + dy * expand))
    return echoed


def _apply_dissolution(pl: Polyline, intensity: float, seed: int) -> Polyline:
    """
    Dissolution: erode endpoints + thin out middle.
    Visual effect: Fading away, dissolving into nothing
    """
    if len(pl) <= 4:
        return []  # Very short strokes disappear completely
    
    # Much more aggressive erosion from both ends
    cut = int(len(pl) * 0.4 * intensity)  # Dramatically increased erosion
    core = pl[cut:len(pl)-cut] if len(pl) - 2*cut > 0 else []
    
    # Randomly drop points to create dissolving effect
    dissolved = []
    for i, p in enumerate(core):
        # Use deterministic "random" based on position
        keep_prob = 1.0 - (intensity * 0.9)  # More aggressive dropping
        hash_val = math.sin((p[0] + p[1] + seed) * 12.345) * 0.5 + 0.5
        if hash_val < keep_prob:
            dissolved.append(p)
    return dissolved


def _apply_tenderness(pl: Polyline, intensity: float, seed: int) -> Polyline:
    """
    Tenderness: rounding + slight inward breathing.
    Visual effect: Soft, gentle curves, protective inward motion
    """
    # Heavy smoothing for soft, gentle lines
    sm = _smooth_polyline(pl, window=int(10 + 15*intensity))
    if not sm:
        return sm
    
    # Stronger inward breathing - like a gentle hug
    cx = sum(x for x,_ in sm)/len(sm)
    cy = sum(y for _,y in sm)/len(sm)
    
    tender = []
    for i, (x,y) in enumerate(sm):
        # Breathing motion - in and out gently but more visible
        factor = (0.1 + 0.4*intensity) * (math.sin(i * 0.2 + seed * 0.1) * 0.5 + 0.5)  # Stronger effect
        nx = x + (cx-x)*factor
        ny = y + (cy-y)*factor
        tender.append((nx, ny))
    return tender


def _apply_nostalgia(pl: Polyline, intensity: float, seed: int) -> Polyline:
    """
    Nostalgia: Fading edges + soft focus + temporal echoes
    Visual effect: Memories softly dissolving at edges, ghost echoes of past
    """
    if len(pl) < 2:
        return pl
    
    # Fade intensity at edges
    out = []
    mid = len(pl) // 2
    for i, (x, y) in enumerate(pl):
        # Distance from center determines fade
        fade_factor = 1.0 - (abs(i - mid) / len(pl)) * intensity * 0.5
        
        # Add soft temporal echo (memory ghost)
        echo_offset = intensity * 2.0 * np.sin(i * 0.1)
        
        # Apply nostalgic distortion
        out.append((x + echo_offset * fade_factor, 
                   y + echo_offset * 0.5 * fade_factor))
    
    # Smooth for soft focus effect
    return _smooth_polyline(out, window=int(3 + 5*intensity))

def _apply_confusion(pl: Polyline, intensity: float, seed: int) -> Polyline:
    """
    Confusion: Tangled paths + direction reversals + overlapping
    Visual effect: Lines crossing themselves, losing direction
    """
    if len(pl) < 3:
        return pl
    
    np.random.seed(seed)
    out = []
    
    # Random direction changes and tangles
    for i, (x, y) in enumerate(pl):
        if np.random.random() < intensity * 0.3:
            # Reverse direction occasionally
            angle = np.random.random() * np.pi * 2
            radius = intensity * 5.0
            x += radius * np.cos(angle)
            y += radius * np.sin(angle)
        
        # Add confusion noise
        noise_x = np.random.normal(0, intensity * 2.0)
        noise_y = np.random.normal(0, intensity * 2.0)
        out.append((x + noise_x, y + noise_y))
    
    return out

def _apply_clarity(pl: Polyline, intensity: float, seed: int) -> Polyline:
    """
    Clarity: Simplified paths + geometric alignment + sharp focus
    Visual effect: Clean, precise lines, crystalline structure
    """
    if len(pl) < 2:
        return pl
    
    # Simplify by reducing points
    simplified = _simplify_polyline(pl, tolerance=intensity * 2.0)
    
    # Align to grid for crystalline effect
    grid_size = max(1.0, 5.0 * (1.0 - intensity))
    out = []
    for x, y in simplified:
        # Snap to grid
        x_aligned = round(x / grid_size) * grid_size
        y_aligned = round(y / grid_size) * grid_size
        out.append((x_aligned, y_aligned))
    
    return out if len(out) > 1 else pl

def _apply_rage(pl: Polyline, intensity: float, seed: int) -> Polyline:
    """
    Rage: Aggressive strokes + sharp angles + explosive energy
    Visual effect: Violent, angular movements, breaking patterns
    """
    if len(pl) < 2:
        return pl
    
    np.random.seed(seed)
    out = []
    
    for i, (x, y) in enumerate(pl):
        # Sharp angular disruptions
        if i % 3 == 0:
            angle = np.random.random() * np.pi * 2
            spike = intensity * 10.0 * (1 if np.random.random() > 0.5 else -1)
            x += spike * np.cos(angle)
            y += spike * np.sin(angle)
        
        # Add aggressive noise
        out.append((x, y))
    
    return out

def _apply_serenity(pl: Polyline, intensity: float, seed: int) -> Polyline:
    """
    Serenity: Flowing curves + harmonic waves + balanced rhythm
    Visual effect: Peaceful flow, wave-like movements
    """
    if len(pl) < 2:
        return pl
    
    # Apply harmonic wave modulation
    out = []
    for i, (x, y) in enumerate(pl):
        # Gentle sinusoidal flow
        wave_x = intensity * 3.0 * np.sin(i * 0.05)
        wave_y = intensity * 3.0 * np.cos(i * 0.05)
        out.append((x + wave_x, y + wave_y))
    
    # Heavy smoothing for peaceful flow
    return _smooth_polyline(out, window=int(5 + 10*intensity))

EMOTION_FUNCS = {
    "anxiety": _apply_anxiety,
    "melancholy": _apply_melancholy,
    "euphoria": _apply_euphoria,
    "dissolution": _apply_dissolution,
    "tenderness": _apply_tenderness,
    "nostalgia": _apply_nostalgia,
    "confusion": _apply_confusion,
    "clarity": _apply_clarity,
    "rage": _apply_rage,
    "serenity": _apply_serenity,
}


# ---- Memory synthesis ------------------------------------------------------

def _score_stroke(pl: Polyline) -> float:
    """Heuristic importance: length + curvature richness."""
    if len(pl) < 2:
        return 0.0
    length = _polyline_length(pl)
    # Curvature proxy: sum of turning angles
    ang = 0.0
    for i in range(2, len(pl)):
        ax, ay = pl[i-2]; bx, by = pl[i-1]; cx, cy = pl[i]
        v1x, v1y = bx-ax, by-ay
        v2x, v2y = cx-bx, cy-by
        dot = v1x*v2x + v1y*v2y
        n1 = math.hypot(v1x, v1y) or 1.0
        n2 = math.hypot(v2x, v2y) or 1.0
        c = max(-1.0, min(1.0, dot/(n1*n2)))
        ang += abs(math.acos(c))
    richness = ang / (len(pl))
    return 0.6*length + 40.0*richness


def _update_memory_tags(mem: MemoryState, doc: SVGDocument, emotion: str, stage: int):
    mem.ensure_len(len(doc.polylines))
    for i, pl in enumerate(doc.polylines):
        score = _score_stroke(pl)
        tag = mem.stroke_tags[i]
        # Update persistence toward score-based target
        target = 1.0 - 1.0/(1.0 + 0.02*score)  # higher score => closer to 1
        tag.persistence = 0.7*tag.persistence + 0.3*target
        # Update emotional bias
        b = tag.bias.get(emotion, 0.0)
        tag.bias[emotion] = 0.8*b + 0.2*(0.5 + 0.5*min(1.0, score/300.0))
    mem.stage_history += 1


def _apply_forgetting(doc: SVGDocument, mem: MemoryState, forget_strength: float, randomness: float = 0.5) -> SVGDocument:
    """Drop strokes with low persistence. Randomness controls chaos in forgetting."""
    out = SVGDocument(width=doc.width, height=doc.height, viewbox=doc.viewbox, polylines=[], meta=dict(doc.meta))
    for i, pl in enumerate(doc.polylines):
        tag = mem.stroke_tags[i] if i < len(mem.stroke_tags) else StrokeTag()
        p = tag.persistence - forget_strength
        # gate affected by randomness parameter
        base_gate = math.sin((i+1)*12.345 + len(pl)*0.37)
        chaos_factor = math.sin((i+len(pl))*randomness*17.89) * randomness
        gate = base_gate * (1.0 - randomness) + chaos_factor
        if p > (0.2 + 0.3*(gate*0.5+0.5)):  # keep
            out.polylines.append(pl)
    return out


# ---- New salience and staging helpers -------------------------------------

def _stable_seed_from_doc(doc: SVGDocument, emotion: str, stage: int) -> int:
    h = hashlib.blake2b(digest_size=8)
    h.update(emotion.encode("utf-8"))
    h.update(struct.pack("I", stage))
    # include a bounded sample of geometry for determinism across runs
    for pl in doc.polylines[:128]:
        for x, y in pl[:256]:
            h.update(struct.pack("ff", float(x), float(y)))
    return int.from_bytes(h.digest(), "big") & 0xFFFFFFFF

def _stroke_length(pl: Polyline) -> float:
    return sum(math.hypot(pl[i+1][0]-pl[i][0], pl[i+1][1]-pl[i][1]) for i in range(len(pl)-1)) if len(pl) > 1 else 0.0

def _stroke_curvature(pl: Polyline) -> float:
    if len(pl) < 3: return 0.0
    ang = 0.0
    for i in range(1, len(pl)-1):
        ax, ay = pl[i][0]-pl[i-1][0], pl[i][1]-pl[i-1][1]
        bx, by = pl[i+1][0]-pl[i][0], pl[i+1][1]-pl[i][1]
        la = math.hypot(ax, ay) or 1e-9
        lb = math.hypot(bx, by) or 1e-9
        dot = max(-1.0, min(1.0, (ax*bx + ay*by)/(la*lb)))
        ang += abs(math.acos(dot))
    return ang

def _stroke_salience(pl: Polyline) -> float:
    # Length dominates; curvature adds 30% weight
    return _stroke_length(pl) * (1.0 + 0.3 * _stroke_curvature(pl))

def _downsample(pl: Polyline, factor: int) -> Polyline:
    if factor <= 1 or len(pl) <= 2: return pl
    out = [pl[0]]
    for i in range(1, len(pl)-1, factor):
        out.append(pl[i])
    out.append(pl[-1])
    return out

def _offset_polyline(pl: Polyline, ox: float, oy: float) -> Polyline:
    return [(x + ox, y + oy) for x, y in pl]

# ---- Portrait locks and density floors -------------------------------------

def _is_closed(pl: Polyline, tol: float = 1.5) -> bool:
    if len(pl) < 3: return False
    x0,y0 = pl[0]; x1,y1 = pl[-1]
    return math.hypot(x1-x0, y1-y0) <= tol

def _bbox(pl: Polyline):
    xs = [p[0] for p in pl]; ys = [p[1] for p in pl]
    return (min(xs), min(ys), max(xs), max(ys))

def _aspect_ratio(w: float, h: float) -> float:
    return (w+1e-6)/(h+1e-6)

def _structural_landmarks(polys: List[Polyline], canvas_w: float, canvas_h: float) -> set:
    """
    Detect structural anchors (composition-agnostic):
    - Loops (closed curves)
    - Backbones (longest strokes)
    - Junctions (intersections)
    - Symmetry anchors
    - Repetition motifs
    """
    from typing import Set
    locks: Set[int] = set()
    
    # 1. Loops (closed or nearly closed)
    for i, pl in enumerate(polys):
        if len(pl) < 10:
            continue
        first = np.array(pl[0])
        last = np.array(pl[-1])
        dist = np.linalg.norm(last - first)
        length = _stroke_length(pl)
        if length > 0 and dist < 0.1 * length:  # Nearly closed
            locks.add(i)
    
    # 2. Backbones (top 20% longest)
    lengths = [(i, _stroke_length(pl)) for i, pl in enumerate(polys)]
    lengths.sort(key=lambda x: x[1], reverse=True)
    n_backbone = max(1, len(polys) // 5)
    for i, _ in lengths[:n_backbone]:
        locks.add(i)
    
    # 3. Central strokes (in middle 40% of canvas)
    cx, cy = canvas_w/2, canvas_h/2
    for i, pl in enumerate(polys):
        if not pl:
            continue
        arr = np.array(pl)
        mean_x = arr[:, 0].mean()
        mean_y = arr[:, 1].mean()
        if (abs(mean_x - cx) < 0.2 * canvas_w and 
            abs(mean_y - cy) < 0.2 * canvas_h):
            locks.add(i)
    
    # 4. High curvature strokes (ornamental)
    for i, pl in enumerate(polys):
        if len(pl) < 5:
            continue
        curv = _stroke_curvature(pl)
        if curv > 0.5:  # High curvature threshold
            locks.add(i)
    
    return locks

# Keep old function for compatibility but redirect to new one
def _portrait_landmark_ids(polys: List[Polyline], canvas_w: float, canvas_h: float) -> set:
    return _structural_landmarks(polys, canvas_w, canvas_h)

def _spatial_coverage(polys: List[Polyline], canvas_w: float, canvas_h: float) -> float:
    if not polys: return 0.0
    xs=[]; ys=[]
    for pl in polys:
        if not pl: continue
        x0,y0,x1,y1 = _bbox(pl)
        xs += [x0, x1]; ys += [y0, y1]
    if not xs: return 0.0
    w = max(xs)-min(xs); h = max(ys)-min(ys)
    return (w*h)/max(canvas_w*canvas_h, 1.0)

def _apply_forgetting_smart(
    doc: SVGDocument,
    mem: MemoryState,
    forget_strength: float,
    randomness: float = 0.5,
    min_keep_ratio: float = 0.35,
    keep_priors: Optional[List[float]] = None,
    keep_floor: float = 0.60,
    landmark_ids: Optional[set] = None,
    min_coverage: float = 0.20,
) -> SVGDocument:
    from typing import Set
    n = len(doc.polylines)
    if n == 0: return doc

    scores = [(i, _stroke_salience(pl)) for i, pl in enumerate(doc.polylines)]
    scores.sort(key=lambda t: t[1], reverse=True)

    locks = set(landmark_ids or [])
    base_keep = max(int(math.ceil(min_keep_ratio * n)), int(math.ceil(keep_floor * n)))
    preserved_ids = set(idx for idx, _ in scores[:base_keep]) | locks

    def rng(i): 
        return math.sin((i+1)*97.13 + randomness*41.7) * 0.5 + 0.5

    out_polys: List[Polyline] = []
    kept_ids: Set[int] = set()
    for i, pl in enumerate(doc.polylines):
        if i in preserved_ids:
            out_polys.append(pl); kept_ids.add(i); continue

        prior = 0.5 if keep_priors is None else max(0.0, min(1.0, keep_priors[i]))
        base_drop = 0.15 + 0.5 * forget_strength * (0.5 + 0.5 * rng(i))
        drop_p = max(0.0, min(1.0, base_drop * (1.0 - 0.7 * (prior - 0.5))))

        if drop_p >= 0.85:
            out_polys.append(_downsample(pl, factor=6))
        elif drop_p > 0.55:
            out_polys.append(_downsample(pl, factor=4))
        else:
            out_polys.append(_downsample(pl, factor=2))
        kept_ids.add(i)

    # density floor
    cw = doc.width or (doc.viewbox[2] if doc.viewbox else 1.0)
    ch = doc.height or (doc.viewbox[3] if doc.viewbox else 1.0)
    cov = _spatial_coverage(out_polys, cw, ch)
    if cov < min_coverage or len(out_polys) < int(keep_floor * n):
        need = max(int(keep_floor * n) - len(out_polys), 0)
        for (i, _s) in scores:
            if i in kept_ids: continue
            out_polys.append(doc.polylines[i]); kept_ids.add(i)
            need -= 1
            if need <= 0: break

    return SVGDocument(width=doc.width, height=doc.height, polylines=out_polys, viewbox=doc.viewbox, meta=dict(doc.meta))

def _maybe_apply_nef(doc: SVGDocument, emotion: str, stage: int, intensity: float, max_disp_ratio: float):
    """Safe NEF hook (AI guide) for later stages"""
    try:
        from src.ai.nef import nef_available, load_nef, apply_nef_to_document
        if not nef_available(): return doc, None
        model = load_nef()
        new_polys, priors = apply_nef_to_document(
            polylines=doc.polylines,
            width=doc.width or (doc.viewbox[2] if doc.viewbox else 1.0),
            height=doc.height or (doc.viewbox[3] if doc.viewbox else 1.0),
            emotion=emotion, stage=stage, intensity=intensity,
            max_disp_ratio=max_disp_ratio, model=model
        )
        ndoc = SVGDocument(width=doc.width, height=doc.height, polylines=new_polys, viewbox=doc.viewbox, meta=dict(doc.meta))
        return ndoc, priors
    except Exception as e:
        logger.warning(f"NEF unavailable/failed: {e}")
        return doc, None

def _add_ghost_echoes(doc: SVGDocument, echo_strength: float, seed: int) -> SVGDocument:
    """
    Duplicate a subset of salient strokes with a very small offset to create memory 'halos'.
    """
    if not doc.polylines: 
        return doc
    scores = [(i, _stroke_salience(pl)) for i, pl in enumerate(doc.polylines)]
    scores.sort(key=lambda t: t[1], reverse=True)
    topk = [doc.polylines[i] for i, _ in scores[:max(1, len(scores)//3)]]

    ghosts: List[Polyline] = []
    for j, pl in enumerate(topk):
        # tiny, deterministic offset per stroke
        ox = math.sin((seed + j*37) * 0.013) * (0.3 + echo_strength * 0.7)
        oy = math.cos((seed + j*61) * 0.017) * (0.3 + echo_strength * 0.7)
        ghosts.append(_offset_polyline(pl, ox, oy))

    return SVGDocument(width=doc.width, height=doc.height, polylines=ghosts + doc.polylines, viewbox=doc.viewbox, meta=dict(doc.meta))


# ---- Public API ------------------------------------------------------------

def emotional_transform(doc: SVGDocument, emotion: str, intensity: float, randomness: float, stage: int, memory: Optional[MemoryState], allow_abstract: bool = False) -> Tuple[SVGDocument, MemoryState]:
    """
    Stage semantics (0..4):
      0 = TRUTH (pass-through)
      1 = Perception (gentle imprint, fully recognisable)
      2 = Consolidation (clean, recognisable)
      3 = Expressive memory (deform allowed, still readable)
      4 = Abstract recall (can go abstract, but no collapse)
    """
    if emotion not in EMOTION_FUNCS:
        raise ValueError(f"Unsupported emotion '{emotion}'. Supported: {list(EMOTION_FUNCS)}")
    if not (0.0 <= intensity <= 1.0):
        raise ValueError("intensity must be in [0,1]")

    mem = memory or MemoryState()
    
    # Stage 0: no geometry change
    if stage == 0:
        out = SVGDocument(width=doc.width, height=doc.height, polylines=list(doc.polylines), viewbox=doc.viewbox, meta=dict(doc.meta))
        _update_memory_tags(mem, out, emotion, stage)
        out.meta.update({"emotion": emotion, "intensity": intensity, "stage": stage})
        return out, mem

    # Stage intensity mapping
    stage_intensity = {
        1: intensity * 0.45,
        2: intensity * 0.70,
        3: intensity * 0.85,
        4: intensity * 1.00,
    }.get(stage, intensity)

    rstage = max(0.0, min(1.0, randomness + 0.08 * max(0, stage - 1)))

    # Apply your chosen emotion function deterministically
    seed = _stable_seed_from_doc(doc, emotion, stage)
    fn = EMOTION_FUNCS[emotion]
    new_polys: List[Polyline] = []
    for idx, pl in enumerate(doc.polylines):
        try:
            tr = fn(pl, intensity=stage_intensity, seed=seed + idx * 101)
            if tr: new_polys.append(tr)
        except Exception as e:
            logger.warning(f"Stroke {idx} transform failed: {e}")

    out = SVGDocument(width=doc.width, height=doc.height, polylines=new_polys, viewbox=doc.viewbox, meta=dict(doc.meta))

    # NEF (AI) only for 2..4, with bounded displacement per stage
    nef_priors = None
    if stage >= 2:
        nef_disp = 0.012 if stage == 2 else (0.018 if stage == 3 else 0.025)
        out, nef_priors = _maybe_apply_nef(out, emotion=emotion, stage=stage, intensity=stage_intensity, max_disp_ratio=nef_disp)

    # Portrait locks computed from current geometry
    cw = doc.width or (doc.viewbox[2] if doc.viewbox else 1.0)
    ch = doc.height or (doc.viewbox[3] if doc.viewbox else 1.0)
    locks = _portrait_landmark_ids(out.polylines, cw, ch)

    # Stage-specific forgetting + synthesis
    if stage == 1:
        out2 = out
        forget_strength = 0.0
    elif stage == 2:
        forget_strength = min(0.40, 0.20 + 0.20 * intensity)
        out2 = _apply_forgetting_smart(out, mem,
            forget_strength=forget_strength,
            randomness=rstage,
            min_keep_ratio=0.50,
            keep_priors=nef_priors,
            keep_floor=0.75,          # recognisable
            landmark_ids=locks,
            min_coverage=0.22,
        )
    elif stage == 3:
        forget_strength = min(0.55, 0.30 + 0.25 * intensity)
        out2 = _apply_forgetting_smart(out, mem,
            forget_strength=forget_strength,
            randomness=rstage,
            min_keep_ratio=0.42,
            keep_priors=nef_priors,
            keep_floor=0.62,          # expressive but readable
            landmark_ids=locks,
            min_coverage=0.18,
        )
    else:  # stage 4 (deterministic branching)
        # Deterministic branch based on content hash
        import hashlib
        branch_hash = hashlib.blake2b(
            f"{emotion}{stage}{seed}".encode()
        ).digest()
        rng_val = int.from_bytes(branch_hash[:2], 'big') / 65535.0
        
        if rng_val < 0.33:
            # Gentle recall - close to Stage 3
            out2 = _apply_forgetting_smart(out, mem,
                forget_strength=min(0.45, 0.25 + 0.15*intensity),
                randomness=rstage,
                min_keep_ratio=0.40,
                keep_priors=nef_priors,
                keep_floor=0.60,
                landmark_ids=locks,
                min_coverage=0.20,
            )
            # Branch: gentle
            
        elif rng_val < 0.66:
            # Expressive recall - Stage 3 with ghost echoes
            tmp = _apply_forgetting_smart(out, mem,
                forget_strength=min(0.60, 0.30 + 0.25*intensity),
                randomness=rstage,
                min_keep_ratio=0.35,
                keep_priors=nef_priors,
                keep_floor=0.55,
                landmark_ids=locks,
                min_coverage=0.18,
            )
            out2 = _add_ghost_echoes(tmp, 
                echo_strength=0.35 + 0.25*intensity, 
                seed=seed
            )
            # Branch: expressive
            
        else:
            # Abstract recall - can deform more
            tmp = _apply_forgetting_smart(out, mem,
                forget_strength=min(0.75, 0.40 + 0.30*intensity),
                randomness=rstage,
                min_keep_ratio=0.30,
                keep_priors=nef_priors,
                keep_floor=0.45 if allow_abstract else 0.50,
                landmark_ids=set() if allow_abstract else locks,
                min_coverage=0.12 if allow_abstract else 0.18,
            )
            out2 = _add_ghost_echoes(tmp, 
                echo_strength=0.45 + 0.35*intensity, 
                seed=seed
            )
            # Branch: abstract
        
        # Track forgetting for metadata
        if rng_val < 0.33:
            forget_strength = min(0.45, 0.25 + 0.15*intensity)
        elif rng_val < 0.66:
            forget_strength = min(0.60, 0.30 + 0.25*intensity)
        else:
            forget_strength = min(0.75, 0.40 + 0.30*intensity)

    _update_memory_tags(mem, out2, emotion, stage)
    out2.meta.update({"emotion": emotion, "intensity": intensity, "stage": stage, "forget_strength": forget_strength, "randomness": rstage})
    return out2, mem


def save_svg_polylines(doc: SVGDocument, out_path: str):
    """Serialize polylines as SVG (mm units)."""
    svg = ET.Element("svg", attrib={
        "xmlns": "http://www.w3.org/2000/svg",
        "width": f"{doc.width}mm",
        "height": f"{doc.height}mm",
        "viewBox": f"0 0 {doc.width} {doc.height}",
    })
    grp = ET.SubElement(svg, "g", attrib={"fill":"none", "stroke":"black", "stroke-width":"0.2"})
    for pl in doc.polylines:
        pts = " ".join(f"{x:.3f},{y:.3f}" for x,y in pl)
        ET.SubElement(grp, "polyline", attrib={"points": pts})
    # Metadata
    if doc.meta:
        md = ET.SubElement(svg, "metadata")
        md.text = str(doc.meta)

    xml = ET.tostring(svg, encoding="utf-8")
    with open(out_path, "wb") as f:
        f.write(xml)


def transform_svg_bytes(svg_bytes: bytes, emotion: str, intensity: float, randomness: float = 0.5, stages: int = 4, flatness: float = 0.5, allow_abstract: bool = False) -> Tuple[List[bytes], Dict[str, Any]]:
    """
    High-level convenience: run N stages and return SVG bytes per stage.
    Supports multi-emotion layering with "emotion1+emotion2" format.
    Returns stages 1-4 (transformation stages), not stage 0 (original input).
    """
    doc = load_svg_polylines(svg_bytes, flatness=flatness)
    mem = MemoryState()
    outputs: List[bytes] = []
    
    # Check for multi-emotion mode
    if '+' in emotion:
        emotions = emotion.split('+')
        emotion1, emotion2 = emotions[0], emotions[1]
        is_multi = True
    else:
        emotion1 = emotion
        emotion2 = None
        is_multi = False
    
    explanation = {
        "emotion": emotion,
        "intensity": intensity,
        "stages": stages,
        "is_multi": is_multi,
        "notes": []
    }
    
    # Process stages 1 through N (not 0)
    for s in range(1, stages + 1):
        # Determine which emotion to use for multi-emotion mode
        if is_multi:
            # First half stages use emotion1, second half use emotion2
            current_emotion = emotion1 if s <= stages // 2 else emotion2
        else:
            current_emotion = emotion1
        
        # Apply transform with proper staging (stages 1-4)
        doc, mem = emotional_transform(
            doc,
            emotion=current_emotion,
            intensity=intensity,
            randomness=randomness,  # base; ramp handled inside
            stage=s,
            memory=mem,
            allow_abstract=allow_abstract
        )
        
        # Serialize the output
        save_svg_polylines(doc, "/tmp/_tmp.svg")
        with open("/tmp/_tmp.svg", "rb") as f:
            outputs.append(f.read())
        
        # Add notes about the transformation
        stage_names = {
            1: "Immediate",
            2: "6 hours",
            3: "24 hours",
            4: "1 week"
        }
        stage_label = stage_names.get(s, f"Stage {s}")
        explanation["notes"].append(
            f"{stage_label}: {len(doc.polylines)} strokes (forget={doc.meta.get('forget_strength', 0):.2f})"
        )
    
    return outputs, explanation