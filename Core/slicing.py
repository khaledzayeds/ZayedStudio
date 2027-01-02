"""Parametric wall-slat slicing engine in pure Python (nominal mm).

Generates vertical slats with sculpted relief profiles, interlocking back rails
with auto-computed half-lap slots, optional TV cutout zone, sculpted shelf,
island/support checks, bridges, engraved stroke-font IDs, and assembly steps.

Outputs Core.flat_layout.Contours compatible parts for nesting and DXF/SVG.
No FreeCAD, Qt, or third-party dependencies.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
import json
import math
from typing import Dict, List, Optional, Sequence, Tuple

from Core import flat_layout

EPS = 1e-6
Point = Tuple[float, float]
Loop = List[Point]


# --- Geometry helpers ------------------------------------------------------

def polygon_area(loop: Sequence[Point]) -> float:
    """Signed shoelace area (positive for CCW loops)."""
    n = len(loop)
    if n < 3:
        return 0.0
    total = 0.0
    for i in range(n):
        x1, y1 = loop[i]
        x2, y2 = loop[(i + 1) % n]
        total += x1 * y2 - x2 * y1
    return total * 0.5


def ensure_ccw(loop: Sequence[Point]) -> Loop:
    pts = [(float(x), float(y)) for x, y in loop]
    if len(pts) >= 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < EPS:
        pts.pop()
    if polygon_area(pts) < 0:
        pts.reverse()
    return pts


def dedupe_loop(loop: Sequence[Point], tol: float = 1e-6) -> Loop:
    out: Loop = []
    for x, y in loop:
        if not out or math.hypot(x - out[-1][0], y - out[-1][1]) > tol:
            out.append((float(x), float(y)))
    while len(out) > 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= tol:
        out.pop()
    # Remove strictly collinear middle vertices
    cleaned: Loop = []
    n = len(out)
    for i in range(n):
        a = out[(i - 1) % n]
        b = out[i]
        c = out[(i + 1) % n]
        cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(cross) > 1e-9:
            cleaned.append(b)
    return cleaned if len(cleaned) >= 3 else out


def bounds_of(loops: Sequence[Sequence[Point]]) -> Tuple[float, float, float, float]:
    xs = [x for loop in loops for x, _ in loop]
    ys = [y for loop in loops for _, y in loop]
    return min(xs), min(ys), max(xs), max(ys)


def normalize_to_origin(
    cuts: Sequence[Sequence[Point]],
    marks: Sequence[Sequence[Point]] = (),
) -> Tuple[List[Loop], List[Loop], float, float]:
    x0, y0, x1, y1 = bounds_of(cuts)
    shifted_cuts = [[(x - x0, y - y0) for x, y in loop] for loop in cuts]
    shifted_marks = [[(x - x0, y - y0) for x, y in line] for line in marks]
    return shifted_cuts, shifted_marks, x1 - x0, y1 - y0


def point_in_polygon(pt: Point, poly: Sequence[Point]) -> bool:
    """Ray-casting point-in-polygon check."""
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            x_int = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < x_int:
                inside = not inside
    return inside


# --- Minimal vector stroke font (ENGRAVE layer) ----------------------------

_GLYPHS: Dict[str, List[List[Tuple[float, float]]]] = {
    '0': [[(0, 0), (1, 0), (1, 2), (0, 2), (0, 0)]],
    '1': [[(0.5, 0), (0.5, 2)], [(0.2, 1.6), (0.5, 2)]],
    '2': [[(0, 2), (1, 2), (1, 1), (0, 1), (0, 0), (1, 0)]],
    '3': [[(0, 2), (1, 2), (1, 0), (0, 0)], [(0.2, 1), (1, 1)]],
    '4': [[(0, 2), (0, 1), (1, 1)], [(1, 2), (1, 0)]],
    '5': [[(1, 2), (0, 2), (0, 1), (1, 1), (1, 0), (0, 0)]],
    '6': [[(1, 2), (0, 2), (0, 0), (1, 0), (1, 1), (0, 1)]],
    '7': [[(0, 2), (1, 2), (0.3, 0)]],
    '8': [[(0, 0), (1, 0), (1, 2), (0, 2), (0, 0)], [(0, 1), (1, 1)]],
    '9': [[(0, 0), (1, 0), (1, 2), (0, 2), (0, 1), (1, 1)]],
    'S': [[(1, 2), (0, 2), (0, 1), (1, 1), (1, 0), (0, 0)]],
    'R': [[(0, 0), (0, 2), (1, 2), (1, 1), (0, 1)], [(0.4, 1), (1, 0)]],
    'H': [[(0, 0), (0, 2)], [(1, 0), (1, 2)], [(0, 1), (1, 1)]],
    'L': [[(0, 2), (0, 0), (1, 0)]],
    'A': [[(0, 0), (0.5, 2), (1, 0)], [(0.2, 0.7), (0.8, 0.7)]],
    'B': [[(0, 0), (0, 2), (0.9, 2), (0.9, 1), (0, 1)], [(0.9, 1), (1, 0.5), (0.9, 0), (0, 0)]],
    'C': [[(1, 2), (0, 2), (0, 0), (1, 0)]],
    'D': [[(0, 0), (0, 2), (0.7, 2), (1, 1.5), (1, 0.5), (0.7, 0), (0, 0)]],
    'E': [[(1, 2), (0, 2), (0, 0), (1, 0)], [(0, 1), (0.8, 1)]],
    'F': [[(1, 2), (0, 2), (0, 0)], [(0, 1), (0.8, 1)]],
    'G': [[(1, 2), (0, 2), (0, 0), (1, 0), (1, 1), (0.5, 1)]],
    'I': [[(0.5, 0), (0.5, 2)], [(0.1, 0), (0.9, 0)], [(0.1, 2), (0.9, 2)]],
    'K': [[(0, 0), (0, 2)], [(1, 2), (0, 1), (1, 0)]],
    'M': [[(0, 0), (0, 2), (0.5, 1), (1, 2), (1, 0)]],
    'N': [[(0, 0), (0, 2), (1, 0), (1, 2)]],
    'O': [[(0, 0), (1, 0), (1, 2), (0, 2), (0, 0)]],
    'P': [[(0, 0), (0, 2), (1, 2), (1, 1), (0, 1)]],
    'T': [[(0, 2), (1, 2)], [(0.5, 2), (0.5, 0)]],
    'U': [[(0, 2), (0, 0), (1, 0), (1, 2)]],
    'V': [[(0, 2), (0.5, 0), (1, 2)]],
    'W': [[(0, 2), (0.2, 0), (0.5, 1), (0.8, 0), (1, 2)]],
    'X': [[(0, 0), (1, 2)], [(0, 2), (1, 0)]],
    'Y': [[(0, 2), (0.5, 1), (1, 2)], [(0.5, 1), (0.5, 0)]],
    'Z': [[(0, 2), (1, 2), (0, 0), (1, 0)]],
    '-': [[(0.1, 1), (0.9, 1)]],
    '.': [[(0.45, 0), (0.55, 0)]],
    '/': [[(0, 0), (1, 2)]],
    ' ': [],
}


def stroke_text(
    text: str,
    origin: Point,
    height: float = 10.0,
    angle_deg: float = 0.0,
) -> List[Loop]:
    """Generate open polyline strokes for engraving IDs in mm."""
    scale = height / 2.0
    step = scale * 1.45
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    ox, oy = origin
    lines: List[Loop] = []
    cursor = 0.0
    for ch in text.upper():
        strokes = _GLYPHS.get(ch, [])
        for stroke in strokes:
            pts: Loop = []
            for gx, gy in stroke:
                lx = cursor + gx * scale
                ly = gy * scale
                pts.append((ox + lx * ca - ly * sa, oy + lx * sa + ly * ca))
            if len(pts) >= 2:
                lines.append(pts)
        cursor += step
    return lines


def text_length(text: str, height: float = 10.0) -> float:
    if not text:
        return 0.0
    scale = height / 2.0
    return len(text) * scale * 1.45 - scale * 0.45


# --- Parametric recipe dataclasses -----------------------------------------

@dataclass
class WaveLayer:
    """Smooth sinusoidal relief across X (wall width) and Z (wall height)."""
    name: str = 'Wave'
    amplitude: float = 35.0
    wavelength_x: float = 950.0
    wavelength_z: float = 1400.0
    phase_x_deg: float = 0.0
    phase_z_deg: float = 0.0
    mode: str = 'replace'  # 'replace' or 'add'
    enabled: bool = True

    def evaluate(self, x: float, z: float, base_depth: float) -> float:
        if not self.enabled:
            return base_depth
        px = 2.0 * math.pi * x / self.wavelength_x + math.radians(self.phase_x_deg)
        pz = 2.0 * math.pi * z / self.wavelength_z + math.radians(self.phase_z_deg)
        delta = self.amplitude * (0.6 * math.sin(px + pz * 0.55) + 0.4 * math.cos(pz - px * 0.35))
        return base_depth + delta


@dataclass
class HeightFieldLayer:
    """2D normalized grid layer (for photo relief or sculpted brush edits)."""
    name: str = 'Photo'
    grid: List[List[float]] = field(default_factory=list)  # rows along Z, cols along X (0..1)
    strength: float = 20.0
    mode: str = 'add'  # 'add' or 'replace'
    enabled: bool = True

    def sample(self, u: float, v: float) -> float:
        if not self.enabled or not self.grid or not self.grid[0]:
            return 0.0
        rows = len(self.grid)
        cols = len(self.grid[0])
        u = max(0.0, min(1.0, u))
        v = max(0.0, min(1.0, v))
        gx = u * (cols - 1)
        gz = v * (rows - 1)
        x0 = min(int(gx), cols - 1)
        z0 = min(int(gz), rows - 1)
        x1 = min(x0 + 1, cols - 1)
        z1 = min(z0 + 1, rows - 1)
        tx = gx - x0
        tz = gz - z0
        top = self.grid[z0][x0] * (1 - tx) + self.grid[z0][x1] * tx
        bot = self.grid[z1][x0] * (1 - tx) + self.grid[z1][x1] * tx
        return (top * (1 - tz) + bot * tz) * self.strength


@dataclass
class TVZone:
    """Rectangular TV opening cutting slats down to zero or a recessed backing."""
    x_min: float
    x_max: float
    z_min: float
    z_max: float
    recess_depth: Optional[float] = None  # None = full cutout to wall/rails
    enabled: bool = True

    def contains_x(self, x: float) -> bool:
        return self.enabled and self.x_min <= x <= self.x_max

    def overlaps_z(self, z0: float, z1: float) -> bool:
        return self.enabled and z1 > self.z_min + EPS and z0 < self.z_max - EPS


@dataclass
class ShelfSpec:
    """Sculpted horizontal shelf projecting from the wall across slats."""
    name: str = 'SH-01'
    x_min: float = 40.0
    x_max: float = 650.0
    z_center: float = 360.0
    projection: float = 95.0  # extra depth in front of the wave
    thickness: Optional[float] = None  # defaults to WallSpec.stock
    enabled: bool = True


@dataclass
class BridgeSpec:
    """Thin structural bridge keeping a split slat segment connected."""
    slat_index: int  # 1-based index matching S-01..S-NN
    z_min: float
    z_max: float
    depth: float = 28.0


@dataclass
class WallSpec:
    """Complete parametric definition for a slatted relief wall."""
    name: str = 'WaveWall'
    stock: float = 18.0
    slat_count: int = 28
    gap: float = 25.0
    height: float = 1100.0
    base_depth: float = 95.0
    min_stock: float = 20.0
    rail_count: int = 3
    rail_depth: float = 54.0
    rail_overhang: float = 36.0
    rail_positions_pct: Optional[List[float]] = None  # defaults evenly across height
    clearance: float = 0.2  # total slot width clearance in mm
    slot_ratio: float = 0.5  # fraction of rail_depth cut from each mating part
    samples_z: int = 56
    engrave_ids: bool = True
    clamp_min_stock: bool = False
    wave_layers: List[WaveLayer] = field(default_factory=lambda: [WaveLayer()])
    height_layers: List[HeightFieldLayer] = field(default_factory=list)
    tv_zone: Optional[TVZone] = None
    shelves: List[ShelfSpec] = field(default_factory=list)
    bridges: List[BridgeSpec] = field(default_factory=list)
    # Optional custom rail mounting heights
    margin_bottom: float = 95.0
    margin_top: float = 95.0

    @property
    def pitch(self) -> float:
        return self.stock + self.gap

    @property
    def width(self) -> float:
        return self.slat_count * self.stock + max(0, self.slat_count - 1) * self.gap

    def validate(self) -> None:
        if self.stock <= 0 or self.slat_count < 2 or self.gap < 0:
            raise ValueError('Check stock thickness, slat count (>=2), and gap (>=0)')
        if self.height <= 4 * self.stock or self.base_depth <= 0 or self.min_stock <= 0:
            raise ValueError('Check wall height, base depth, and minimum stock')
        if self.rail_count < 1 or self.rail_depth <= 0 or self.rail_overhang < 0:
            raise ValueError('Check back rail count, depth, and overhang')
        if self.clearance < 0 or not 0.15 <= self.slot_ratio <= 0.85:
            raise ValueError('Check slot clearance (>=0) and slot ratio (0.15..0.85)')
        if self.samples_z < 8:
            raise ValueError('samples_z must be at least 8')

    def slat_centers(self) -> List[float]:
        return [self.stock * 0.5 + i * self.pitch for i in range(self.slat_count)]

    def rail_centers(self) -> List[float]:
        if self.rail_positions_pct:
            return [max(self.stock, min(self.height - self.stock, self.height * p / 100.0))
                    for p in self.rail_positions_pct]
        if self.rail_count == 1:
            return [self.height * 0.5]
        lo = self.margin_bottom
        hi = self.height - self.margin_top
        if hi <= lo:
            lo, hi = self.height * 0.15, self.height * 0.85
        return [lo + (hi - lo) * i / (self.rail_count - 1) for i in range(self.rail_count)]

    def profile_depth(self, x: float, z: float) -> float:
        depth = self.base_depth
        w = max(self.width, EPS)
        h = max(self.height, EPS)
        for layer in self.wave_layers:
            if not layer.enabled:
                continue
            if layer.mode == 'replace':
                depth = layer.evaluate(x, z, self.base_depth)
            elif layer.mode == 'add':
                depth = layer.evaluate(x, z, depth)
            else:
                raise ValueError(f'Unknown wave layer mode: {layer.mode}')
        for hlayer in self.height_layers:
            if not hlayer.enabled:
                continue
            val = hlayer.sample(x / w, z / h)
            if hlayer.mode == 'replace':
                depth = self.base_depth + val
            elif hlayer.mode == 'add':
                depth += val
            else:
                raise ValueError(f'Unknown height layer mode: {hlayer.mode}')
        if self.clamp_min_stock:
            depth = max(depth, self.min_stock)
        return depth

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> 'WallSpec':
        d = dict(data)
        d['wave_layers'] = [WaveLayer(**w) for w in d.get('wave_layers', [])]
        d['height_layers'] = [HeightFieldLayer(**h) for h in d.get('height_layers', [])]
        if d.get('tv_zone'):
            d['tv_zone'] = TVZone(**d['tv_zone'])
        d['shelves'] = [ShelfSpec(**s) for s in d.get('shelves', [])]
        d['bridges'] = [BridgeSpec(**b) for b in d.get('bridges', [])]
        return cls(**d)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)

    @classmethod
    def from_json(cls, text: str) -> 'WallSpec':
        return cls.from_dict(json.loads(text))


# --- Output parts & diagnostics --------------------------------------------

@dataclass
class SlicePart:
    part_id: str
    kind: str  # 'slat' | 'rail' | 'shelf'
    thickness: float
    # Local 2D manufacturing geometry normalized to (0, 0)..(width, height)
    cuts: List[Loop]
    marks: List[Loop]
    width: float
    height: float
    # 3D world placement reference for FreeCAD / isometric preview
    plane: str  # 'YZ' for slats, 'XY' for rails & shelves
    offset: float  # x_center for 'YZ', z_center for 'XY'
    world_bounds: Tuple[float, float, float, float]  # (u0, v0, u1, v1) in plane coords
    slot_count: int = 0
    area: float = 0.0
    segment_index: int = 0
    island: bool = False
    warnings: List[str] = field(default_factory=list)

    def to_layout_tuple(self) -> Tuple[str, flat_layout.Contours, float, float]:
        return self.part_id, flat_layout.Contours(self.cuts, self.marks), self.width, self.height


@dataclass
class IslandIssue:
    part_id: str
    reason: str  # 'unmounted_segment' | 'detached_by_tv' | 'thin_neck'
    z_min: float
    z_max: float


@dataclass
class MinStockIssue:
    part_id: str
    z_pos: float
    actual_depth: float
    required_min: float


@dataclass
class AssemblyStep:
    step: int
    part_id: str
    kind: str
    direction: str
    note: str


@dataclass
class WallPlan:
    spec: WallSpec
    parts: List[SlicePart]
    rail_centers: List[float]
    slat_centers: List[float]
    slot_depth: float
    islands: List[IslandIssue]
    min_stock_issues: List[MinStockIssue]
    steps: List[AssemblyStep]

    @property
    def total_area(self) -> float:
        return sum(p.area for p in self.parts)

    def summary(self) -> dict:
        return {
            'slats': len({p.part_id.split('.')[0] for p in self.parts if p.kind == 'slat'}),
            'slat_pieces': sum(1 for p in self.parts if p.kind == 'slat'),
            'rails': sum(1 for p in self.parts if p.kind == 'rail'),
            'shelves': sum(1 for p in self.parts if p.kind == 'shelf'),
            'islands': len(self.islands),
            'min_stock_issues': len(self.min_stock_issues),
            'wall_width': round(self.spec.width, 2),
            'wall_height': round(self.spec.height, 2),
            'total_area_m2': round(self.total_area / 1e6, 4),
        }

    def layout_parts(self) -> List[Tuple[str, flat_layout.Contours, float, float]]:
        return [p.to_layout_tuple() for p in self.parts]


# --- Slat / Rail / Shelf builders ------------------------------------------

def _build_notched_back_edge(
    z_lo: float,
    z_hi: float,
    notch_ranges: Sequence[Tuple[float, float]],
    slot_depth: float,
) -> List[Point]:
    """Walk back edge (y=0) from z_lo to z_hi, stepping inward for each slot."""
    pts: List[Point] = [(0.0, z_lo)]
    active = sorted(
        [(max(a, z_lo), min(b, z_hi)) for a, b in notch_ranges if b > z_lo + EPS and a < z_hi - EPS]
    )
    for a, b in active:
        if a <= z_lo + EPS:
            pts[-1] = (slot_depth, z_lo)
        else:
            pts.append((0.0, a))
            pts.append((slot_depth, a))
        pts.append((slot_depth, b))
        if b < z_hi - EPS:
            pts.append((0.0, b))
    if not active or active[-1][1] < z_hi - EPS:
        pts.append((0.0, z_hi))
    return pts


def _sample_front_edge(
    spec: WallSpec,
    x: float,
    z_lo: float,
    z_hi: float,
    recess_tv: bool = False,
) -> Tuple[List[Point], List[Tuple[float, float]]]:
    """Sample front sculpted edge descending from z_hi to z_lo.

    Returns (points, violations) where violations are (z, depth) below min_stock.
    """
    span = z_hi - z_lo
    steps = max(4, round(spec.samples_z * span / spec.height))
    zs = [z_hi - span * i / steps for i in range(steps + 1)]
    tv = spec.tv_zone
    if recess_tv and tv and tv.enabled and tv.recess_depth is not None:
        # Insert crisp transition samples at the TV recess edges
        extra = [tv.z_min, tv.z_max, tv.z_min - 0.5, tv.z_max + 0.5]
        zs = sorted({z for z in zs + extra if z_lo - EPS <= z <= z_hi + EPS}, reverse=True)
        zs[0], zs[-1] = z_hi, z_lo
    pts: List[Point] = []
    violations: List[Tuple[float, float]] = []
    for z in zs:
        depth = spec.profile_depth(x, z)
        if recess_tv and tv and tv.enabled and tv.recess_depth is not None:
            if tv.z_min <= z <= tv.z_max:
                depth = min(depth, tv.recess_depth)
        if depth < spec.min_stock - EPS:
            violations.append((z, depth))
        pts.append((depth, z))
    return pts, violations


def _slat_z_segments(spec: WallSpec, idx_1based: int, x: float) -> Tuple[List[Tuple[float, float]], bool]:
    """Return active (z_min, z_max) segments for a slat and whether TV splits it."""
    tv = spec.tv_zone
    if not tv or not tv.enabled or not tv.contains_x(x) or tv.recess_depth is not None:
        return [(0.0, spec.height)], False
    # Through-cut TV zone removes [z_min, z_max] unless bridged
    cut_lo = max(0.0, tv.z_min)
    cut_hi = min(spec.height, tv.z_max)
    if cut_hi <= cut_lo + EPS:
        return [(0.0, spec.height)], False
    segs: List[Tuple[float, float]] = []
    if cut_lo > EPS:
        segs.append((0.0, cut_lo))
    if cut_hi < spec.height - EPS:
        segs.append((cut_hi, spec.height))
    bridged = any(b.slat_index == idx_1based for b in spec.bridges)
    return segs, (len(segs) > 1 or bool(segs and cut_lo <= EPS or cut_hi >= spec.height - EPS)) and not bridged


def _build_slat_parts(
    spec: WallSpec,
    idx_1based: int,
    x: float,
    rail_centers: Sequence[float],
    slot_depth: float,
) -> Tuple[List[SlicePart], List[IslandIssue], List[MinStockIssue]]:
    base_id = f'S-{idx_1based:02d}'
    half_slot = (spec.stock + spec.clearance) * 0.5
    all_rail_notches = [(zc - half_slot, zc + half_slot) for zc in rail_centers]

    tv = spec.tv_zone
    recess_tv = bool(tv and tv.enabled and tv.recess_depth is not None and tv.contains_x(x))
    segments, split_by_tv = _slat_z_segments(spec, idx_1based, x)

    parts: List[SlicePart] = []
    islands: List[IslandIssue] = []
    stock_issues: List[MinStockIssue] = []

    # Check if a user bridge reconnects a TV-split slat into one continuous part
    slat_bridges = [b for b in spec.bridges if b.slat_index == idx_1based]
    if slat_bridges and len(segments) == 2:
        b = slat_bridges[0]
        # Construct single bridged profile keeping the bridge strip at the back edge
        z_lo, z_hi = segments[0][0], segments[1][1]
        back = _build_notched_back_edge(z_lo, z_hi, all_rail_notches, slot_depth)
        top_front, v1 = _sample_front_edge(spec, x, segments[1][0], segments[1][1], False)
        bot_front, v2 = _sample_front_edge(spec, x, segments[0][0], segments[0][1], False)
        bridge_d = max(b.depth, spec.min_stock, slot_depth + spec.min_stock * 0.5)
        front: List[Point] = list(top_front)
        front.append((bridge_d, segments[1][0]))
        front.append((bridge_d, segments[0][1]))
        front.extend(bot_front)
        loop = ensure_ccw(dedupe_loop(back + front))
        for z_pos, d_val in v1 + v2:
            stock_issues.append(MinStockIssue(base_id, z_pos, d_val, spec.min_stock))
        marks: List[Loop] = []
        if spec.engrave_ids:
            marks = stroke_text(base_id, (slot_depth + 10.0, 26.0), height=11.0, angle_deg=90.0)
        cuts, norm_marks, w, h = normalize_to_origin([loop], marks)
        x0, y0, x1, y1 = bounds_of([loop])
        supported = sum(1 for a, b_ in all_rail_notches if b_ > z_lo + EPS and a < z_hi - EPS)
        part = SlicePart(
            part_id=base_id,
            kind='slat',
            thickness=spec.stock,
            cuts=cuts,
            marks=norm_marks,
            width=w,
            height=h,
            plane='YZ',
            offset=x,
            world_bounds=(x0, y0, x1, y1),
            slot_count=supported,
            area=abs(polygon_area(loop)),
            island=False,
        )
        parts.append(part)
        return parts, islands, stock_issues

    for seg_idx, (z_lo, z_hi) in enumerate(segments):
        part_id = base_id if len(segments) == 1 else f'{base_id}.{seg_idx + 1}'
        seg_notches = [(a, b) for a, b in all_rail_notches if b > z_lo + EPS and a < z_hi - EPS]
        back = _build_notched_back_edge(z_lo, z_hi, seg_notches, slot_depth)
        front, violations = _sample_front_edge(spec, x, z_lo, z_hi, recess_tv)
        # Carve shallow shelf seat pocket on the front if a shelf overlaps this segment
        loop = ensure_ccw(dedupe_loop(back + front))
        for z_pos, d_val in violations:
            stock_issues.append(MinStockIssue(part_id, z_pos, d_val, spec.min_stock))

        # Check rail backing & detached-by-TV island risk
        warnings: List[str] = []
        is_island = False
        if not seg_notches:
            is_island = True
            warnings.append('no_rail_support')
            islands.append(IslandIssue(part_id, 'unmounted_segment', z_lo, z_hi))
        elif split_by_tv and len(seg_notches) < 2 and (z_hi - z_lo) > 120.0:
            is_island = True
            warnings.append('detached_by_tv_single_rail')
            islands.append(IslandIssue(part_id, 'detached_by_tv', z_lo, z_hi))

        # Check minimum neck thickness left in front of rail notches
        for a, b in seg_notches:
            mid = 0.5 * (a + b)
            d_mid = spec.profile_depth(x, mid)
            if recess_tv and tv and tv.z_min <= mid <= tv.z_max and tv.recess_depth is not None:
                d_mid = min(d_mid, tv.recess_depth)
            neck = d_mid - slot_depth
            if neck < spec.min_stock - EPS:
                warnings.append(f'thin_neck:{neck:.1f}mm')
                if not is_island:
                    is_island = True
                    islands.append(IslandIssue(part_id, 'thin_neck', a, b))

        marks = []
        if spec.engrave_ids:
            # Place rotated ID safely inside the lower or mid body behind the front wave
            tx = slot_depth + 8.0
            tz = z_lo + min(26.0, max(6.0, (z_hi - z_lo) * 0.25))
            id_h = min(11.0, max(5.0, (z_hi - z_lo) * 0.14))
            d_at_txt = spec.profile_depth(x, tz)
            if tx + id_h < d_at_txt - 2.0 and tz + text_length(part_id, id_h) < z_hi - 4.0:
                marks = stroke_text(part_id, (tx, tz), height=id_h, angle_deg=90.0)

        cuts, norm_marks, w, h = normalize_to_origin([loop], marks)
        x0, y0, x1, y1 = bounds_of([loop])
        parts.append(SlicePart(
            part_id=part_id,
            kind='slat',
            thickness=spec.stock,
            cuts=cuts,
            marks=norm_marks,
            width=w,
            height=h,
            plane='YZ',
            offset=x,
            world_bounds=(x0, y0, x1, y1),
            slot_count=len(seg_notches),
            area=abs(polygon_area(loop)),
            segment_index=seg_idx,
            island=is_island,
            warnings=warnings,
        ))
    return parts, islands, stock_issues


def _build_rail_part(
    spec: WallSpec,
    idx_1based: int,
    z_center: float,
    slat_centers: Sequence[float],
    slot_depth: float,
) -> SlicePart:
    part_id = f'R-{idx_1based:02d}'
    x_lo = -spec.rail_overhang
    x_hi = spec.width + spec.rail_overhang
    y_back = 0.0
    y_front = spec.rail_depth
    half_slot = (spec.stock + spec.clearance) * 0.5

    # Only cut notches where an actual slat segment intersects this rail height
    notch_xs: List[Tuple[float, float]] = []
    for s_idx, xc in enumerate(slat_centers, 1):
        segs, _ = _slat_z_segments(spec, s_idx, xc)
        if any(a - EPS <= z_center <= b + EPS for a, b in segs):
            notch_xs.append((xc - half_slot, xc + half_slot))
        elif any(b.slat_index == s_idx for b in spec.bridges):
            notch_xs.append((xc - half_slot, xc + half_slot))

    # Build CCW loop: back edge left→right, then front edge right→left with notches
    pts: List[Point] = [(x_lo, y_back), (x_hi, y_back), (x_hi, y_front)]
    slot_y = y_front - slot_depth
    for a, b in sorted(notch_xs, reverse=True):
        pts.append((b, y_front))
        pts.append((b, slot_y))
        pts.append((a, slot_y))
        pts.append((a, y_front))
    pts.append((x_lo, y_front))
    loop = ensure_ccw(dedupe_loop(pts))

    marks: List[Loop] = []
    if spec.engrave_ids:
        id_h = min(10.0, max(5.0, slot_y * 0.45))
        marks = stroke_text(part_id, (x_lo + 8.0, slot_y * 0.25), height=id_h, angle_deg=0.0)

    cuts, norm_marks, w, h = normalize_to_origin([loop], marks)
    u0, v0, u1, v1 = bounds_of([loop])
    return SlicePart(
        part_id=part_id,
        kind='rail',
        thickness=spec.stock,
        cuts=cuts,
        marks=norm_marks,
        width=w,
        height=h,
        plane='XY',
        offset=z_center,
        world_bounds=(u0, v0, u1, v1),
        slot_count=len(notch_xs),
        area=abs(polygon_area(loop)),
    )


def _build_shelf_part(
    spec: WallSpec,
    shelf: ShelfSpec,
    slat_centers: Sequence[float],
) -> SlicePart:
    x0 = max(0.0, shelf.x_min)
    x1 = min(spec.width, shelf.x_max)
    if x1 <= x0 + spec.stock:
        raise ValueError(f'Shelf {shelf.name} span is too narrow')
    t_sh = shelf.thickness if shelf.thickness is not None else spec.stock
    steps = max(12, int((x1 - x0) / 18.0))
    pts: List[Point] = [(x0, 0.0), (x1, 0.0)]
    for i in range(steps, -1, -1):
        x = x0 + (x1 - x0) * i / steps
        front_y = spec.profile_depth(x, shelf.z_center) + shelf.projection
        pts.append((x, front_y))
    loop = ensure_ccw(dedupe_loop(pts))
    marks: List[Loop] = []
    if spec.engrave_ids:
        marks = stroke_text(shelf.name, (x0 + 16.0, 14.0), height=11.0, angle_deg=0.0)
    cuts, norm_marks, w, h = normalize_to_origin([loop], marks)
    u0, v0, u1, v1 = bounds_of([loop])
    return SlicePart(
        part_id=shelf.name,
        kind='shelf',
        thickness=t_sh,
        cuts=cuts,
        marks=norm_marks,
        width=w,
        height=h,
        plane='XY',
        offset=shelf.z_center,
        world_bounds=(u0, v0, u1, v1),
        slot_count=sum(1 for xc in slat_centers if x0 <= xc <= x1),
        area=abs(polygon_area(loop)),
    )


# --- Top-level planner -----------------------------------------------------

def build(spec: WallSpec) -> WallPlan:
    """Build complete slicing plan, parts, diagnostics, and assembly sequence."""
    spec.validate()
    slat_centers = spec.slat_centers()
    rail_centers = spec.rail_centers()
    slot_depth = spec.rail_depth * spec.slot_ratio

    parts: List[SlicePart] = []
    islands: List[IslandIssue] = []
    stock_issues: List[MinStockIssue] = []

    for i, zc in enumerate(rail_centers, 1):
        parts.append(_build_rail_part(spec, i, zc, slat_centers, slot_depth))

    for i, xc in enumerate(slat_centers, 1):
        slat_parts, slat_islands, slat_stock = _build_slat_parts(spec, i, xc, rail_centers, slot_depth)
        parts.extend(slat_parts)
        islands.extend(slat_islands)
        stock_issues.extend(slat_stock)

    for sh in spec.shelves:
        if sh.enabled:
            parts.append(_build_shelf_part(spec, sh, slat_centers))

    steps: List[AssemblyStep] = []
    n = 1
    for p in parts:
        if p.kind == 'rail':
            steps.append(AssemblyStep(n, p.part_id, p.kind, '+Z', f'Mount rail at Z={p.offset:.0f} mm'))
        elif p.kind == 'slat':
            note = f'Slide onto {p.slot_count} rail(s) at X={p.offset:.0f} mm'
            if p.island:
                note += ' · REVIEW ISLAND'
            steps.append(AssemblyStep(n, p.part_id, p.kind, '-Y', note))
        else:
            steps.append(AssemblyStep(n, p.part_id, p.kind, '-Y', f'Seat shelf at Z={p.offset:.0f} mm'))
        n += 1

    return WallPlan(
        spec=spec,
        parts=parts,
        rail_centers=rail_centers,
        slat_centers=slat_centers,
        slot_depth=slot_depth,
        islands=islands,
        min_stock_issues=stock_issues,
        steps=steps,
    )


def suggest_bridges(plan: WallPlan, bridge_depth: float = 34.0) -> List[BridgeSpec]:
    """Propose back-edge bridges for TV-split slats flagged as islands."""
    tv = plan.spec.tv_zone
    if not tv or not tv.enabled or tv.recess_depth is not None:
        return []
    seen = set()
    suggested: List[BridgeSpec] = []
    for issue in plan.islands:
        if issue.reason != 'detached_by_tv':
            continue
        base = issue.part_id.split('.')[0]
        if base in seen:
            continue
        seen.add(base)
        idx = int(base.split('-')[1])
        suggested.append(BridgeSpec(idx, tv.z_min, tv.z_max, max(bridge_depth, plan.slot_depth + 16.0)))
    return suggested


def wave_wall_preset() -> WallSpec:
    """Reference preset inspired by WaveWall.FCStd (28 slats, 18 mm birch, TV + shelf)."""
    spec = WallSpec(
        name='WaveWall',
        stock=18.0,
        slat_count=28,
        gap=25.0,
        height=1100.0,
        base_depth=96.0,
        min_stock=20.0,
        rail_count=3,
        rail_depth=52.0,
        rail_overhang=34.0,
        clearance=0.2,
        slot_ratio=0.5,
        samples_z=48,
        engrave_ids=True,
        wave_layers=[
            WaveLayer(
                name='Wave',
                amplitude=34.0,
                wavelength_x=900.0,
                wavelength_z=1250.0,
                phase_x_deg=18.0,
                mode='replace',
            )
        ],
        tv_zone=TVZone(
            x_min=660.0,
            x_max=1140.0,
            z_min=360.0,
            z_max=760.0,
            recess_depth=None,
        ),
        shelves=[
            ShelfSpec(
                name='SH-01',
                x_min=60.0,
                x_max=615.0,
                z_center=310.0,
                projection=88.0,
            )
        ],
    )
    return spec
