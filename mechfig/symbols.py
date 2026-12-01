"""Low-level drawing helpers in paper coordinates (mm), shared by elements."""

from __future__ import annotations

import math

import numpy as np

from . import geometry as g
from .primitives import Z_GROUND, Z_PIN, Z_VECTOR, Path, Style, arrow_head, head_setback


# --------------------------------------------------------------------------
# Ground
# --------------------------------------------------------------------------

def hatching(ctx, a, b, side: int = -1, depth: float | None = None, z: float = Z_GROUND,
             line: bool = True, spacing: float | None = None, angle: float | None = None,
             color: str = "ground"):
    """Ground line from a to b (mm) hatched on one side.

    side=-1 hatches to the right of a->b (below, for a left-to-right line),
    side=+1 to the left.
    """
    th = ctx.theme
    depth = th.hatch_depth if depth is None else depth
    spacing = th.hatch_spacing if spacing is None else spacing
    ang = math.radians(th.hatch_angle if angle is None else angle)
    a, b = g.P(a), g.P(b)
    L = g.dist(a, b)
    u = (b - a) / L
    n = g.perp(u) * (1 if side > 0 else -1)   # into the hatched band
    cot = math.cos(ang) / math.sin(ang)
    ds = spacing / math.sin(ang)
    hp = Path(Style(stroke=color, width=th.lw_thin, cap="butt"), z=z)
    s0 = ds * 0.5
    while s0 < L + depth * cot:
        v0 = max(0.0, (s0 - L) / cot) if cot > 0 else 0.0
        v1 = min(depth, s0 / cot) if cot > 0 else depth
        if v1 > v0 + 1e-6:
            p0 = a + (s0 - v0 * cot) * u + v0 * n
            p1 = a + (s0 - v1 * cot) * u + v1 * n
            hp.move(p0).line(p1)
        s0 += ds
    ctx.add(hp)
    if line:
        ctx.add(Path(Style(stroke=color, width=th.lw_thick, cap="butt"), z=z + 0.1)
                .move(a).line(b))
    return hp


# --------------------------------------------------------------------------
# Shapes
# --------------------------------------------------------------------------

def stadium(path: Path, a, b, w: float):
    """Rounded bar outline from a to b with width w (closed)."""
    a, b = g.P(a), g.P(b)
    if g.dist(a, b) < 1e-9:
        return path.circle(a, w / 2)
    phi = g.angle_between(a, b)
    n = g.polar(1.0, phi + 90)
    path.move(a + w / 2 * n).line(b + w / 2 * n)
    path.arc(b, w / 2, phi + 90, phi - 90)
    path.line(a - w / 2 * n)
    path.arc(a, w / 2, phi - 90, phi - 270)
    return path.close()


def rounded_hull(path: Path, points, r: float):
    """Convex hull of points grown by r (a plate around its joints)."""
    hull = g.convex_hull(points)
    if len(hull) == 1:
        return path.circle(hull[0], r)
    if len(hull) == 2:
        return stadium(path, hull[0], hull[1], 2 * r)
    n = len(hull)
    normals = []
    for i in range(n):
        e = hull[(i + 1) % n] - hull[i]
        normals.append(g.unit(np.array([e[1], -e[0]])))   # outward for ccw
    for i in range(n):
        v0, v1 = hull[i], hull[(i + 1) % n]
        nn = normals[i]
        if i == 0:
            path.move(v0 + r * nn)
        path.line(v1 + r * nn)
        a0 = g.angle_of(nn)
        a1 = g.angle_of(normals[(i + 1) % n])
        sweep = g.ccw_span(a0, a1)
        path.arc(v1, r, a0, a0 + sweep)
    return path.close()


def rect(path: Path, center, length: float, height: float, angle: float = 0.0, corner: float = 0.0):
    """Rectangle centered at center, `length` along angle (optionally with
    rounded corners)."""
    c = g.P(center)
    u = g.polar(1.0, angle)
    v = g.perp(u)
    hl, hh = length / 2, height / 2
    if corner <= 0:
        pts = [c - hl * u - hh * v, c + hl * u - hh * v, c + hl * u + hh * v, c - hl * u + hh * v]
        return path.polyline(pts, closed=True)
    k = min(corner, hl, hh)
    corners = [(c + hl * u - hh * v, -90), (c + hl * u + hh * v, 0), (c - hl * u + hh * v, 90),
               (c - hl * u - hh * v, 180)]
    path.move(c - (hl - k) * u - hh * v)
    for p, a in corners:
        cc = p - k * g.polar(1.0, angle + a) - k * g.polar(1.0, angle + a + 90)
        path.arc(cc, k, angle + a, angle + a + 90)
    return path.close()


def smooth_closed(path: Path, points, tension: float = 0.5):
    segs = g.catmull_rom(points, closed=True, tension=tension)
    path.move(segs[0][0])
    for _, c1, c2, p1 in segs:
        path.curve(c1, c2, p1)
    return path.close()


def smooth_open(path: Path, points, tension: float = 0.5):
    segs = g.catmull_rom(points, closed=False, tension=tension)
    path.move(segs[0][0])
    for _, c1, c2, p1 in segs:
        path.curve(c1, c2, p1)
    return path


# --------------------------------------------------------------------------
# Joints
# --------------------------------------------------------------------------

def pin(ctx, c, r: float | None = None, z: float = Z_PIN, fill: str | None = None):
    th = ctx.theme
    r = th.pin_radius if r is None else r
    st = Style(stroke="ink", width=th.lw_normal, fill=fill or th.pin_fill)
    return ctx.add(Path(st, z=z).circle(c, r))


# --------------------------------------------------------------------------
# Arrows
# --------------------------------------------------------------------------

def wavy(points_a, points_b, amplitude: float = 0.55, wavelength: float = 2.4,
         straight_end: float = 1.5):
    """Points of a sinusoidal shaft from a to b (the last part straight)."""
    a, b = g.P(points_a), g.P(points_b)
    L = g.dist(a, b)
    u = (b - a) / L
    n = g.perp(u)
    Lw = max(L - straight_end, 0.0)
    k = max(1, round(Lw / wavelength))
    wl = Lw / k if k else wavelength
    pts = []
    m = max(8, int(Lw / 0.25))
    for i in range(m + 1):
        s = Lw * i / m
        pts.append(a + s * u + amplitude * math.sin(2 * math.pi * s / wl) * n)
    pts.append(b)
    return pts


def arrow(ctx, a, b, color: str, width: float | None = None, z: float = Z_VECTOR,
          dash: str | None = None, kind: str = "stealth", wave: bool = False,
          head_length: float | None = None, head_width: float | None = None,
          start_head: bool = False, obstacle: bool = True):
    """Straight arrow from a to b (mm) with a filled head at b."""
    th = ctx.theme
    width = th.lw_vector if width is None else width
    hl = th.arrow_length if head_length is None else head_length
    hw = th.arrow_width if head_width is None else head_width
    a, b = g.P(a), g.P(b)
    L = g.dist(a, b)
    if L < 1e-6:
        return None
    u = (b - a) / L
    ang = g.angle_of(u)
    sb = head_setback(kind, hl)
    a2 = a + (sb * u if start_head else 0)
    b2 = b - sb * u
    shaft = Path(Style(stroke=color, width=width, dash=dash, cap="butt" if dash else "round"),
                 z=z, obstacle=obstacle)
    if wave:
        shaft.polyline(wavy(a2, b2))
    else:
        shaft.move(a2).line(b2)
    ctx.add(shaft)
    ctx.add(arrow_head(b, ang, hl, hw, color, kind, z=z + 0.01))
    if start_head:
        ctx.add(arrow_head(a, ang + 180, hl, hw, color, kind, z=z + 0.01))
    return shaft


def arc_arrow(ctx, center, r: float, a0: float, a1: float, color: str, width: float | None = None,
              z: float = Z_VECTOR, both: bool = False, kind: str = "stealth",
              head_length: float | None = None, head_width: float | None = None):
    """Circular arrow from angle a0 to a1 (degrees; the sign of a1 - a0 gives
    the sense), with the head at a1."""
    th = ctx.theme
    width = th.lw_vector if width is None else width
    hl = (th.arrow_length * 0.9) if head_length is None else head_length
    hw = (th.arrow_width * 0.9) if head_width is None else head_width
    c = g.P(center)
    sgn = 1.0 if a1 >= a0 else -1.0
    # the shaft stops where the (straight) head begins
    dth = math.degrees(head_setback(kind, hl) / r)
    a0s = a0 + (sgn * dth if both else 0.0)
    a1s = a1 - sgn * dth
    p = Path(Style(stroke=color, width=width), z=z)
    p.arc(c, r, a0s, a1s)
    ctx.add(p)
    tip = g.polar(r, a1, c)
    # head direction: chord from the point one head-length back to the tip
    back = g.polar(r, a1 - sgn * math.degrees(hl / r), c)
    ctx.add(arrow_head(tip, g.angle_between(back, tip), hl, hw, color, kind, z=z + 0.01))
    if both:
        tip0 = g.polar(r, a0, c)
        back0 = g.polar(r, a0 + sgn * math.degrees(hl / r), c)
        ctx.add(arrow_head(tip0, g.angle_between(back0, tip0), hl, hw, color, kind, z=z + 0.01))
    return p



def hatch_polygon(ctx, poly, spacing: float = 1.2, angle: float = 45.0, z: float = 20.0,
                  color: str = "ink", width: float | None = None):
    """Section hatching: parallel lines clipped to a (possibly concave)
    polygon given in mm."""
    th = ctx.theme
    pts = [g.P(p) for p in poly]
    u = g.polar(1.0, angle)
    n = g.perp(u)
    proj = [float(np.dot(p, n)) for p in pts]
    lo, hi = min(proj), max(proj)
    path = Path(Style(stroke=color, width=th.lw_thin if width is None else width, cap="butt"),
                z=z, obstacle=False)
    c = lo + spacing / 2
    m = len(pts)
    while c < hi:
        ts = []
        for i in range(m):
            p0, p1 = pts[i], pts[(i + 1) % m]
            d0, d1 = proj[i] - c, proj[(i + 1) % m] - c
            if (d0 > 0) != (d1 > 0):
                q = p0 + (p1 - p0) * (d0 / (d0 - d1))
                ts.append(float(np.dot(q, u)))
        ts.sort()
        for k in range(0, len(ts) - 1, 2):
            path.move(c * n + ts[k] * u).line(c * n + ts[k + 1] * u)
        c += spacing
    if path.ops:
        ctx.add(path)
    return path
