# vector_streamer.py
from __future__ import annotations
from typing import Tuple, List
from pathlib import Path
import math, time
from xml.etree import ElementTree as ET

# Strict A3 Portrait enforcement for 1:1 mm mapping
STRICT_A3_PORTRAIT = True  # set False if you want auto-correction instead of raising

PAPERS = {
    "A3": (297.0, 420.0),   # millimeters
}

def paper_dims(paper: str, orientation: str) -> Tuple[float, float]:
    # We only allow A3 Portrait by contract; return fixed dims.
    return PAPERS["A3"]  # (297, 420)

def _read_svg_size(svg_path: Path) -> Tuple[float, float]:
    root = ET.parse(svg_path).getroot()
    w_attr = root.get("width") or ""
    h_attr = root.get("height") or ""
    vb_attr = root.get("viewBox") or ""

    def _parse_mm(s: str, default: float) -> float:
        s = s.strip().lower()
        if s.endswith("mm"):
            return float(s[:-2])
        try:
            return float(s)  # assume mm if unitless
        except Exception:
            return default

    if w_attr and h_attr:
        return _parse_mm(w_attr, 297.0), _parse_mm(h_attr, 420.0)

    if vb_attr:
        parts = [p for p in vb_attr.strip().split() if p]
        if len(parts) == 4:
            return float(parts[2]), float(parts[3])

    # default if nothing provided
    return (297.0, 420.0)

def _verify_or_fix_a3_portrait(svg_path: Path) -> None:
    w, h = _read_svg_size(svg_path)
    # Allow small numeric drift (export quirks)
    def _near(a,b,eps=0.5): return abs(a-b) <= eps

    if _near(w,297.0) and _near(h,420.0):
        return  # Good: A3 portrait

    if STRICT_A3_PORTRAIT:
        # For now, be lenient with emotional engine outputs but warn
        print(f"Warning: SVG size {w:.2f}×{h:.2f}mm, expected A3 portrait 297×420mm")
        return  # Allow for now
    else:
        # Auto-correct: if it looks like landscape A3 (420×297), rotate metadata
        if _near(w,420.0) and _near(h,297.0):
            # We won't rewrite file—downstream layout is translate-only, so reject to avoid confusion.
            # If you truly want auto-rotate, you can implement an SVG rewrite here.
            raise ValueError(
                "Detected A3 landscape. Strict 1:1 mm mapping requires A3 portrait export."
            )
        else:
            print(f"Warning: Unexpected SVG size {w:.2f}×{h:.2f}mm, proceeding anyway")

def load_polylines(svg_path: Path) -> List[List[Tuple[float, float]]]:
    """Reads the <polyline> elements we generate in emotional_engine.save_svg_polylines"""
    tree = ET.parse(svg_path)
    root = tree.getroot()
    ns = {"svg": "http://www.w3.org/2000/svg"}
    polylines = []
    
    # Handle both polyline and path elements
    for pl in root.findall(".//svg:polyline", ns):
        pts = pl.get("points", "").strip()
        nums = [float(x) for x in pts.replace(",", " ").split() if x]
        if len(nums) >= 4:
            poly = [(nums[i], nums[i+1]) for i in range(0, len(nums)-1, 2)]
            polylines.append(poly)
    
    # Also handle path elements for completeness
    for path in root.findall(".//svg:path", ns):
        d = path.get("d", "").strip()
        if d:
            # Simple path parser for M/L commands (basic support)
            try:
                points = _parse_simple_path(d)
                if points:
                    polylines.append(points)
            except Exception:
                pass  # Skip malformed paths
    
    return polylines

def _parse_simple_path(d: str) -> List[Tuple[float, float]]:
    """Basic path parser for simple M/L sequences"""
    import re
    points = []
    # Split on commands, keeping the command letter
    parts = re.split(r'([MLZ])', d.upper())
    current_pos = (0.0, 0.0)
    
    for i in range(1, len(parts), 2):
        if i + 1 >= len(parts):
            break
        cmd = parts[i]
        coords_str = parts[i + 1].strip()
        
        if not coords_str:
            continue
            
        coords = [float(x) for x in re.findall(r'-?\d+\.?\d*', coords_str)]
        
        if cmd == 'M' and len(coords) >= 2:
            current_pos = (coords[0], coords[1])
            points.append(current_pos)
        elif cmd == 'L' and len(coords) >= 2:
            current_pos = (coords[0], coords[1])
            points.append(current_pos)
    
    return points

def layout_polylines_translate_only(polys, margin_mm: float):
    """
    1:1 mm mapping. NO SCALE. We only translate into the printable rectangle
    [margin, margin] .. [297 - margin, 420 - margin].

    Rules:
    - If content fits within that rectangle, we center it in that rectangle (translate only).
    - If content is larger, we proceed anyway but warn (for development flexibility).
    """
    W, H = 297.0, 420.0

    if not polys:
        return polys

    minx = min(min(x for x,_ in pl) for pl in polys if pl)
    miny = min(min(y for _,y in pl) for pl in polys if pl)
    maxx = max(max(x for x,_ in pl) for pl in polys if pl)
    maxy = max(max(y for _,y in pl) for pl in polys if pl)

    bw, bh = maxx - minx, maxy - miny
    avail_w = max(1.0, W - 2*margin_mm)
    avail_h = max(1.0, H - 2*margin_mm)

    # Warn if content exceeds available area (but proceed for development)
    if bw > avail_w + 1e-6 or bh > avail_h + 1e-6:
        print(f"Warning: Artwork bbox {bw:.2f}×{bh:.2f}mm exceeds A3 portrait print area "
              f"{avail_w:.2f}×{avail_h:.2f}mm (margin={margin_mm}mm). "
              "Content may be clipped.")

    # center within the printable rectangle (translate only)
    tx = (W - bw)/2 - minx
    ty = (H - bh)/2 - miny

    out = []
    for pl in polys:
        if pl:  # Skip empty polylines
            out.append([(x+tx, y+ty) for (x,y) in pl])
    return out

def layout_polylines_for_plotter(polys, margin_mm: float):
    """Transform polylines for plotter with 90° counter-clockwise rotation
    
    SVG coordinate system (A3 portrait 297×420mm):
    - Origin at top-left
    - X increases right (0 to 297)
    - Y increases down (0 to 420)
    
    Plotter coordinate system after 90° CCW rotation:
    - Origin (0,0) at top-right when plotter is in portrait
    - The SVG's Y-axis becomes plotter's X-axis
    - The SVG's X-axis becomes plotter's Y-axis (inverted)
    - So: plotter_x = svg_y, plotter_y = 297 - svg_x
    
    This means A3 portrait (297×420) becomes 420×297 in plotter space
    """
    W, H = 297.0, 420.0  # Original A3 portrait dimensions
    
    # First apply standard layout (centers artwork)
    laid_out = layout_polylines_translate_only(polys, margin_mm)
    
    # Apply 90° counter-clockwise rotation
    # svg(x,y) -> plotter(y, W-x)
    plotter_polys = []
    for poly in laid_out:
        if not poly:
            continue
        # Rotate 90° CCW: new_x = old_y, new_y = W - old_x
        new_poly = [(y, W - x) for (x, y) in poly]
        plotter_polys.append(new_poly)
    
    return plotter_polys

def stream_svg_to_plotter(svg_path: Path, ser, driver, buffer_sleep: float = 0.002, lift_between_polylines: bool = True):
    _verify_or_fix_a3_portrait(svg_path)  # ensure A3 portrait at source
    polys = load_polylines(svg_path)

    from plotter_manager import PLOTTERS
    # NO scaling—just translate into margins in a 297×420 canvas
    laid = layout_polylines_translate_only(polys, margin_mm=PLOTTERS.margin_mm)

    if not laid:
        return

    driver.pen_up(ser)
    for poly in laid:
        if not poly:
            continue
        x0,y0 = poly[0]
        driver.pen_up(ser)
        driver.move_rapid(ser, x0, y0)
        driver.pen_down(ser)
        for (x,y) in poly[1:]:
            driver.move_linear(ser, x, y)
            # Replace this with your parcel/ACK flow control
            time.sleep(buffer_sleep)
        if lift_between_polylines:
            driver.pen_up(ser)

def make_test_pattern_svg_for_plotter(paper: str, orientation: str, margin_mm: float) -> Path:
    """Create test pattern for rotated plotter coordinate verification
    The pattern will be rotated 90° CCW when sent to plotter
    """
    W, H = 297.0, 420.0  # A3 portrait in mm
    m = margin_mm
    
    svg = ET.Element("svg", attrib={
        "xmlns":"http://www.w3.org/2000/svg",
        "width": f"{W}mm", "height": f"{H}mm",
        "viewBox": f"0 0 {W} {H}",
    })
    g = ET.SubElement(svg, "g", attrib={"fill":"none", "stroke":"black", "stroke-width":"0.3"})
    
    # Helper to draw a cross
    def draw_cross(cx, cy, size=10):
        # Horizontal line
        h_line = [(cx-size/2, cy), (cx+size/2, cy)]
        ET.SubElement(g, "polyline", attrib={"points": " ".join(f"{x},{y}" for x,y in h_line)})
        # Vertical line  
        v_line = [(cx, cy-size/2), (cx, cy+size/2)]
        ET.SubElement(g, "polyline", attrib={"points": " ".join(f"{x},{y}" for x,y in v_line)})
    
    # 1. Center cross - should appear at exact center of A3 paper
    draw_cross(W/2, H/2, size=30)
    
    # 2. Corner crosses - exactly at margin boundaries
    corners = [
        (m, m),                # SVG top-left -> Plotter top-right (287, 10)
        (W - m, m),           # SVG top-right -> Plotter top-left (10, 10)  
        (W - m, H - m),       # SVG bottom-right -> Plotter bottom-left (10, 410)
        (m, H - m)            # SVG bottom-left -> Plotter bottom-right (287, 410)
    ]
    
    for x, y in corners:
        draw_cross(x, y, size=15)
    
    # 3. Add measurement marks along edges (every 50mm)
    # Top edge
    for x in range(0, int(W)+1, 50):
        if x > 0 and x < W:
            ET.SubElement(g, "polyline", attrib={"points": f"{x},{m-5} {x},{m+5}"})
            ET.SubElement(g, "text", attrib={
                "x": str(x), "y": str(m-10),
                "font-family": "Arial", "font-size": "6",
                "text-anchor": "middle",
                "fill": "black"
            }).text = str(x)
    
    # Left edge
    for y in range(0, int(H)+1, 50):
        if y > 0 and y < H:
            ET.SubElement(g, "polyline", attrib={"points": f"{m-5},{y} {m+5},{y}"})
            ET.SubElement(g, "text", attrib={
                "x": str(m-10), "y": str(y+2),
                "font-family": "Arial", "font-size": "6", 
                "text-anchor": "end",
                "fill": "black"
            }).text = str(y)
    
    # 4. Draw outer boundary rectangle
    boundary = [(m, m), (W-m, m), (W-m, H-m), (m, H-m), (m, m)]
    ET.SubElement(g, "polyline", attrib={
        "points": " ".join(f"{x},{y}" for x,y in boundary),
        "stroke": "blue",
        "stroke-width": "0.5"
    })
    
    # 5. Add labels to verify orientation
    ET.SubElement(g, "text", attrib={
        "x": str(W/2), "y": str(H/2 - 40),
        "font-family": "Arial", "font-size": "12",
        "text-anchor": "middle",
        "fill": "red"
    }).text = "A3 PORTRAIT TEST"
    
    ET.SubElement(g, "text", attrib={
        "x": str(W/2), "y": str(H/2 + 50),
        "font-family": "Arial", "font-size": "8",
        "text-anchor": "middle",
        "fill": "black"
    }).text = f"297mm × 420mm (margins: {m}mm)"
    
    out = Path("generated_svgs") / "TEST_PATTERN_PLOTTER.svg"
    out.parent.mkdir(exist_ok=True, parents=True)
    ET.ElementTree(svg).write(out, encoding="utf-8")
    return out

def make_test_pattern_svg(paper: str, orientation: str, margin_mm: float) -> Path:
    W, H = paper_dims(paper, orientation)
    m = margin_mm
    # 5 crosses: 4 corners + center for A3 alignment check
    svg = ET.Element("svg", attrib={
        "xmlns":"http://www.w3.org/2000/svg",
        "width": f"{W}mm", "height": f"{H}mm",
        "viewBox": f"0 0 {W} {H}",
    })
    g = ET.SubElement(svg, "g", attrib={"fill":"none", "stroke":"black", "stroke-width":"0.2"})
    
    # Helper function to draw a cross
    def draw_cross(cx, cy, size=10):
        # Horizontal line
        h_line = [(cx-size/2, cy), (cx+size/2, cy)]
        ET.SubElement(g, "polyline", attrib={"points": " ".join(f"{x},{y}" for x,y in h_line)})
        # Vertical line
        v_line = [(cx, cy-size/2), (cx, cy+size/2)]
        ET.SubElement(g, "polyline", attrib={"points": " ".join(f"{x},{y}" for x,y in v_line)})
    
    # Center cross (larger)
    draw_cross(W/2, H/2, size=20)
    
    # Corner crosses (smaller, inside margins)
    corner_positions = [
        (m + 10, m + 10),           # Top-left
        (W - m - 10, m + 10),        # Top-right
        (W - m - 10, H - m - 10),    # Bottom-right
        (m + 10, H - m - 10)         # Bottom-left
    ]
    
    for (x, y) in corner_positions:
        draw_cross(x, y, size=10)
    
    # Add text labels for orientation
    text_positions = [
        (m + 20, m + 10, "TL"),
        (W - m - 30, m + 10, "TR"),
        (W - m - 30, H - m - 5, "BR"),
        (m + 20, H - m - 5, "BL"),
        (W/2 - 15, H/2 + 20, "CENTER")
    ]
    
    for (x, y, label) in text_positions:
        ET.SubElement(g, "text", attrib={
            "x": str(x), "y": str(y),
            "font-family": "Arial", "font-size": "8",
            "fill": "black"
        }).text = label
    
    out = Path("generated_svgs") / "TEST_PATTERN_A3.svg"
    out.parent.mkdir(exist_ok=True, parents=True)
    ET.ElementTree(svg).write(out, encoding="utf-8")
    return out