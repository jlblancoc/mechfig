"""Plane geometry helpers.

Points and vectors are numpy arrays of shape (2,). Every public function
accepts any 2-sequence (tuple, list, array) and returns numpy arrays.
Angles are in degrees unless the name says otherwise.
"""

from __future__ import annotations

import math
from typing import Iterable, Sequence

import numpy as np

Point = np.ndarray


def P(x, y=None) -> Point:
    """Builds a point from (x, y) or from any 2-sequence."""
    if y is None:
        return np.asarray(x, dtype=float).reshape(2)
    return np.array([float(x), float(y)])


def polar(r: float, deg: float, origin=(0.0, 0.0)) -> Point:
    """Point at distance r and angle deg from origin."""
    a = math.radians(deg)
    return P(origin) + r * np.array([math.cos(a), math.sin(a)])


def norm(v) -> float:
    v = P(v)
    return float(math.hypot(v[0], v[1]))


def dist(p, q) -> float:
    return norm(P(q) - P(p))


def unit(v) -> Point:
    v = P(v)
    n = norm(v)
    if n == 0:
        raise ValueError("unit() of a zero vector")
    return v / n


def perp(v) -> Point:
    """Vector rotated +90 degrees (to the left)."""
    v = P(v)
    return np.array([-v[1], v[0]])


def rotate(v, deg: float, center=None) -> Point:
    """Rotates vector v (or point v around center) by deg."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    v = P(v)
    if center is not None:
        c0 = P(center)
        d = v - c0
        return c0 + np.array([c * d[0] - s * d[1], s * d[0] + c * d[1]])
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])


def angle_of(v) -> float:
    """Direction angle of vector v in degrees, in (-180, 180]."""
    v = P(v)
    return math.degrees(math.atan2(v[1], v[0]))


def angle_between(p, q) -> float:
    """Direction angle of the segment p->q in degrees."""
    return angle_of(P(q) - P(p))


def lerp(p, q, t: float) -> Point:
    return P(p) + t * (P(q) - P(p))


def midpoint(p, q) -> Point:
    return lerp(p, q, 0.5)


def normalize_angle(deg: float) -> float:
    """Maps an angle to (-180, 180]."""
    a = math.fmod(deg, 360.0)
    if a <= -180.0:
        a += 360.0
    elif a > 180.0:
        a -= 360.0
    return a


def ccw_span(a0: float, a1: float) -> float:
    """Counterclockwise sweep from a0 to a1, in [0, 360)."""
    return (a1 - a0) % 360.0


def angle_diff(a: float, b: float) -> float:
    """Smallest absolute difference between two angles, in [0, 180]."""
    return abs(normalize_angle(a - b))


# --------------------------------------------------------------------------
# Intersections
# --------------------------------------------------------------------------

def line_intersection(p1, d1, p2, d2) -> Point | None:
    """Intersection of lines p1 + t d1 and p2 + s d2 (None if parallel)."""
    p1, d1, p2, d2 = P(p1), P(d1), P(p2), P(d2)
    den = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(den) < 1e-12:
        return None
    t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
    return p1 + t * d1


def lines_intersection(a1, a2, b1, b2) -> Point | None:
    """Intersection of the line through a1, a2 with the line through b1, b2."""
    return line_intersection(a1, P(a2) - P(a1), b1, P(b2) - P(b1))


def circle_circle(c1, r1: float, c2, r2: float, branch: int = 1) -> Point:
    """One intersection of two circles.

    branch=+1 returns the point to the left of the line c1->c2, branch=-1 the
    one to the right. Raises ValueError if the circles do not intersect.
    """
    c1, c2 = P(c1), P(c2)
    d = dist(c1, c2)
    if d < 1e-12 or d > r1 + r2 + 1e-9 or d < abs(r1 - r2) - 1e-9:
        raise ValueError("circles do not intersect")
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(max(r1 * r1 - a * a, 0.0))
    u = (c2 - c1) / d
    base = c1 + a * u
    return base + (1 if branch >= 0 else -1) * h * perp(u)


def line_circle(p, d, c, r: float, branch: int = 1) -> Point:
    """Intersection of the line p + t d with a circle.

    branch=+1 returns the point with the larger t, branch=-1 the smaller one.
    """
    p, d, c = P(p), unit(d), P(c)
    f = p - c
    b = float(np.dot(f, d))
    disc = b * b - (float(np.dot(f, f)) - r * r)
    if disc < -1e-9:
        raise ValueError("line does not intersect the circle")
    t = -b + (1 if branch >= 0 else -1) * math.sqrt(max(disc, 0.0))
    return p + t * d


def project_on_line(q, p, d) -> Point:
    """Orthogonal projection of q on the line p + t d."""
    p, d, q = P(p), unit(d), P(q)
    return p + float(np.dot(q - p, d)) * d


def tangent_points(c1, r1: float, c2, r2: float, kind: str = "outer", side: int = 1):
    """Tangent segment between two circles (for belts and chains).

    kind="outer" for an open belt, "inner" for a crossed belt. side=+1 picks
    the tangent on the left of c1->c2, side=-1 the one on the right.
    Returns (t1, t2), the tangency points on each circle.
    """
    c1, c2 = P(c1), P(c2)
    d = dist(c1, c2)
    u = (c2 - c1) / d
    rr = (r1 - r2) if kind == "outer" else (r1 + r2)
    if abs(rr) > d:
        raise ValueError("no tangent of that kind")
    # n is the unit normal of the tangent line, pointing from the line to c1
    cos_t = rr / d
    sin_t = math.sqrt(max(1 - cos_t * cos_t, 0.0)) * (1 if side >= 0 else -1)
    n = cos_t * u + sin_t * perp(u)
    t1 = c1 + r1 * n
    t2 = c2 + (r2 if kind == "outer" else -r2) * n
    return t1, t2


# --------------------------------------------------------------------------
# Polygons and curves
# --------------------------------------------------------------------------

def convex_hull(points: Iterable) -> list[Point]:
    """Convex hull (counterclockwise, no repeated first point)."""
    pts = sorted({(float(p[0]), float(p[1])) for p in points})
    if len(pts) <= 2:
        return [P(p) for p in pts]

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 1e-12:
            lower.pop()
        lower.append(p)
    upper: list = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 1e-12:
            upper.pop()
        upper.append(p)
    return [P(p) for p in lower[:-1] + upper[:-1]]


def polygon_area(poly: Sequence) -> float:
    """Signed area (positive if counterclockwise)."""
    a = 0.0
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        a += x0 * y1 - x1 * y0
    return 0.5 * a


def point_in_polygon(q, poly: Sequence) -> bool:
    x, y = float(q[0]), float(q[1])
    inside = False
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        if (y0 > y) != (y1 > y):
            xc = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
            if xc > x:
                inside = not inside
    return inside


def arc_points(center, r: float, a0: float, a1: float, step_deg: float = 6.0) -> list[Point]:
    """Points along an arc from angle a0 to a1 (any sign of sweep)."""
    n = max(2, int(abs(a1 - a0) / step_deg) + 1)
    return [polar(r, a0 + (a1 - a0) * i / (n - 1), center) for i in range(n)]


def catmull_rom(points: Sequence, closed: bool = False, tension: float = 0.5):
    """Smooth curve through points as cubic Bezier segments.

    Returns a list of (p0, c1, c2, p1) tuples.
    """
    pts = [P(p) for p in points]
    n = len(pts)
    segs = []
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if (closed or i > 0) else pts[i]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (closed or i + 2 < n) else pts[(i + 1) % n]
        c1 = p1 + (p2 - p0) * tension / 3.0
        c2 = p2 - (p3 - p1) * tension / 3.0
        segs.append((p1, c1, c2, p2))
    return segs


# --------------------------------------------------------------------------
# Distances used by the label placer
# --------------------------------------------------------------------------

def point_segment_distance(q, a, b) -> float:
    q, a, b = P(q), P(a), P(b)
    ab = b - a
    L2 = float(np.dot(ab, ab))
    if L2 == 0:
        return dist(q, a)
    t = min(1.0, max(0.0, float(np.dot(q - a, ab)) / L2))
    return dist(q, a + t * ab)


def segments_intersect(a, b, c, d) -> bool:
    a, b, c, d = P(a), P(b), P(c), P(d)

    def orient(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    o1, o2 = orient(a, b, c), orient(a, b, d)
    o3, o4 = orient(c, d, a), orient(c, d, b)
    return (o1 * o2 < 0) and (o3 * o4 < 0)


def rect_segment_distance(rect, a, b) -> float:
    """Distance between an axis-aligned rectangle (x0, y0, x1, y1) and a segment."""
    x0, y0, x1, y1 = rect
    a, b = P(a), P(b)
    # inside or crossing
    if x0 <= a[0] <= x1 and y0 <= a[1] <= y1:
        return 0.0
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        if segments_intersect(a, b, corners[i], corners[(i + 1) % 4]):
            return 0.0
    dmin = min(point_segment_distance(c, a, b) for c in corners)
    for p in (a, b):
        dx = max(x0 - p[0], 0.0, p[0] - x1)
        dy = max(y0 - p[1], 0.0, p[1] - y1)
        dmin = min(dmin, math.hypot(dx, dy))
    return dmin


def rect_overlap_area(r1, r2) -> float:
    w = min(r1[2], r2[2]) - max(r1[0], r2[0])
    h = min(r1[3], r2[3]) - max(r1[1], r2[1])
    return max(w, 0.0) * max(h, 0.0)


def spline_points(points: Sequence, n: int = 12, closed: bool = False, tension: float = 0.5):
    """Points along the smooth curve through ``points`` (Catmull-Rom), n per
    segment; handy to build outlines that mix curves and straight parts."""
    out = []
    for p0, c1, c2, p1 in catmull_rom(points, closed=closed, tension=tension):
        for i in range(n):
            t = i / n
            out.append((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t * t * c2
                       + t ** 3 * p1)
    if not closed:
        out.append(P(points[-1]))
    return out
