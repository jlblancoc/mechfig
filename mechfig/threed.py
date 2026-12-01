"""Simple 3D sketches with an oblique (cabinet) projection: axes, vectors,
circles, cylinders, boxes and rotation arrows about any axis, for dynamics
figures (momentum of a particle, a disc with its axes, an unbalanced
rotor...).

3D points are (X, Y, Z) in model units; ``proj(p)`` gives the 2D point to
use with any 2D element (vectors, points, labels...).
"""

from __future__ import annotations

import math

import numpy as np

from . import geometry as g
from . import symbols as sym
from .annotations import VECTOR_COLORS
from .element import Element, register
from .primitives import Z_ANNOTATION, Z_LINK, Label, Style, arrow_head, direction, ring_candidates


class Oblique:
    """Oblique projection: one axis (``depth``, X by default) recedes along
    ``angle`` degrees, shortened by ``ratio``; the other two are drawn true
    size, the first to the right and the second up. With the defaults X
    points towards the reader (drawn down and to the left), Y to the right
    and Z up, the usual right-handed view of textbooks; depth=1 draws X to
    the right, Z up and Y receding."""

    def __init__(self, angle: float = 215.0, ratio: float = 0.6, depth: int = 0):
        self.d = g.polar(ratio, angle)
        self.depth = depth
        self.plane = [k for k in range(3) if k != depth]

    def __call__(self, x, y=None, z=None):
        p = np.asarray(x, dtype=float) if y is None else np.array([x, y, z], dtype=float)
        return p[self.depth] * self.d + np.array([p[self.plane[0]], p[self.plane[1]]])

    @property
    def view(self) -> np.ndarray:
        """Unit 3D vector pointing towards the viewer (faces whose normal
        has a positive component along it are visible)."""
        k = np.zeros(3)
        k[self.depth] = 1.0
        k[self.plane[0]] = -self.d[0]
        k[self.plane[1]] = -self.d[1]
        # keep a right-handed sense: the depth axis comes out of the page
        # when the other two are (right, up) in cyclic order
        if (self.plane[0] - self.depth) % 3 != 1:
            k = -k
        return k / np.linalg.norm(k)


def _axis_vector(axis) -> np.ndarray:
    if np.ndim(axis) == 0:
        e = np.zeros(3)
        e[int(axis)] = 1.0
        return e
    v = np.asarray(axis, dtype=float)
    return v / np.linalg.norm(v)


def _basis(normal):
    """Two unit vectors perpendicular to normal (and to each other)."""
    n = _axis_vector(normal)
    ref = np.array([0.0, 0.0, 1.0]) if abs(n[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = np.cross(n, ref)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(n, e1)
    return n, e1, e2


def circle_points_3d(c, r, normal, n=96, a0=0.0, a1=360.0):
    """3D points of a circle (or an arc, angles in degrees) of radius r
    centered at c, in the plane normal to ``normal`` (an axis index or a
    vector)."""
    _, e1, e2 = _basis(normal)
    c = np.asarray(c, dtype=float)
    full = abs(a1 - a0) >= 360.0
    out = []
    for k in range(n if full else n + 1):
        t = math.radians(a0 + (a1 - a0) * k / n)
        out.append(c + r * (math.cos(t) * e1 + math.sin(t) * e2))
    return out


def _shade(base, normal):
    """Fill color for a face: lighter when it faces the light (up, front)."""
    light = _axis_vector((0.35, -0.3, 0.88))
    k = 0.62 + 0.38 * max(0.0, float(np.dot(_axis_vector(normal), light)))
    return base if k > 0.995 else f"{base}!{int(round(100 * k))}!black"


@register("axes3d")
class Axes3D(Element):
    """Three axes X, Y, Z at origin (3D point) with the projection proj;
    length in mm on paper."""

    def __init__(self, proj, origin=(0, 0, 0), length=12.0, labels=("$X$", "$Y$", "$Z$"),
                 color="ink", lengths=None, model_units=False):
        """lengths: one length per axis; model_units=True gives them in
        model units instead of mm on paper."""
        self.proj, self.o, self.length, self.labels, self.color = proj, origin, length, labels, color
        self.lengths, self.model_units = lengths, model_units

    def build(self, ctx):
        th = ctx.theme
        o3 = np.asarray(self.o, float)
        o = ctx.T(self.proj(o3))
        for k, lab in enumerate(self.labels):
            if lab is None:
                continue
            e = np.zeros(3)
            e[k] = 1.0
            L = self.lengths[k] if self.lengths is not None else self.length
            tip = ctx.T(self.proj(o3 + e * (L if self.model_units else L / ctx.s)))
            sym.arrow(ctx, o, tip, self.color, width=th.lw_normal * 1.2, z=Z_ANNOTATION)
            l2 = Label(tex=lab, color=self.color, priority=8)
            l2.candidates = ring_candidates(tip, gap=0.4, prefer=g.angle_between(o, tip), spread=1.5)
            ctx.add(l2)


@register("circle3d")
class Circle3D(Element):
    """Circle of radius r centered at c (3D), normal to ``axis`` (0, 1 or 2
    for X, Y, Z, or any 3D vector), projected with proj. fill: fills the
    ellipse; style "hidden" draws it dashed."""

    def __init__(self, proj, c, r, axis=2, fill=None, style="normal", z=None):
        self.proj, self.c, self.r, self.axis, self.fill, self.style, self.z = proj, c, r, axis, fill, style, z

    def points(self, n=72):
        return [self.proj(p) for p in circle_points_3d(self.c, self.r, self.axis, n)]

    def build(self, ctx):
        th = ctx.theme
        pts = [ctx.T(p) for p in self.points()]
        st = Style(stroke="ink", width=th.lw_normal, fill=self.fill,
                   dash="densely dashed" if self.style == "hidden" else None)
        ctx.path(st, z=(Z_LINK if self.z is None else self.z) + ctx.next_order()).polyline(pts, closed=True)


@register("cylinder3d")
class Cylinder3D(Element):
    """Cylinder (a shaft, a disc, a drum) between 3D points a and b, radius
    r, along any direction. The side is shaded from ``fill`` (default: the
    link color) and the end face that faces the viewer is filled with
    ``end_fill`` (default: the link color)."""

    def __init__(self, proj, a, b, r, axis=None, fill=None, end_fill=None, z=None):
        """axis is kept for compatibility: the axis is always b - a."""
        self.proj, self.a, self.b, self.r = proj, np.asarray(a, float), np.asarray(b, float), r
        self.fill, self.end_fill, self.z = fill, end_fill, z

    def build(self, ctx):
        th = ctx.theme
        z = (Z_LINK if self.z is None else self.z) + ctx.next_order()
        w = self.b - self.a
        if np.linalg.norm(w) < 1e-12:
            return
        n = w / np.linalg.norm(w)
        view = self.proj.view
        # the visible end face is the one whose outward normal faces the viewer
        near, far = (self.b, self.a) if np.dot(n, view) >= 0 else (self.a, self.b)
        ca = [ctx.T(self.proj(p)) for p in circle_points_3d(near, self.r, n, 96)]
        cb = [ctx.T(self.proj(p)) for p in circle_points_3d(far, self.r, n, 96)]
        base = self.fill or th.link_fill
        ctx.path(Style(stroke="ink", width=th.lw_normal, fill=f"{base}!80!black"), z=z).polyline(
            g.convex_hull(ca + cb), closed=True).body = True
        ctx.path(Style(stroke="ink", width=th.lw_normal, fill=self.end_fill or th.link_fill),
                 z=z + 1e-4).polyline(ca, closed=True).body = True


@register("box3d")
class Box3D(Element):
    """Rectangular box with a corner at ``origin`` (3D) and edges ``size`` =
    (dx, dy, dz) along X, Y, Z; only the faces seen by the viewer are drawn,
    each with its own shade of ``fill``."""

    def __init__(self, proj, origin, size, fill=None, z=None):
        self.proj, self.o, self.size, self.fill, self.z = proj, np.asarray(origin, float), size, fill, z

    def build(self, ctx):
        th = ctx.theme
        z = (Z_LINK if self.z is None else self.z) + ctx.next_order()
        dx, dy, dz = self.size
        o = self.o
        ex, ey, ez = np.array([dx, 0.0, 0.0]), np.array([0.0, dy, 0.0]), np.array([0.0, 0.0, dz])
        faces = [  # (outward normal, corner, edge 1, edge 2)
            ((1, 0, 0), o + ex, ey, ez), ((-1, 0, 0), o, ey, ez),
            ((0, 1, 0), o + ey, ex, ez), ((0, -1, 0), o, ex, ez),
            ((0, 0, 1), o + ez, ex, ey), ((0, 0, -1), o, ex, ey),
        ]
        view = self.proj.view
        base = self.fill or th.link_fill
        for nrm, c, e1, e2 in faces:
            if np.dot(nrm, view) <= 1e-9:
                continue
            pts = [ctx.T(self.proj(p)) for p in (c, c + e1, c + e1 + e2, c + e2)]
            ctx.path(Style(stroke="ink", width=th.lw_normal, fill=_shade(base, nrm)),
                     z=z).polyline(pts, closed=True).body = True


@register("rotation3d")
class Rotation3D(Element):
    """Curved arrow about an axis in 3D (angular velocity, right-hand rule):
    an arc of radius r (model units) centered at c, in the plane normal to
    ``axis`` (index or vector), from ``start`` sweeping ``sweep`` degrees
    (positive: counterclockwise seen from the tip of the axis)."""

    def __init__(self, proj, c, axis, r, label=None, start=0.0, sweep=270.0, kind="velocity",
                 color=None, label_dir=None):
        self.proj, self.c, self.axis, self.r, self.label = proj, c, axis, r, label
        self.start, self.sweep, self.kind, self.color, self.label_dir = start, sweep, kind, color, label_dir

    def build(self, ctx):
        th = ctx.theme
        color = self.color or VECTOR_COLORS.get(self.kind, self.kind)
        pts3 = circle_points_3d(self.c, self.r, self.axis, 72, self.start, self.start + self.sweep)
        pts = [ctx.T(self.proj(p)) for p in pts3]
        hl = th.arrow_length * 0.9
        # the arc stops where the (straight) head starts
        tip = pts[-1]
        k = len(pts) - 1
        while k > 0 and g.dist(pts[k], tip) < 0.6 * hl:
            k -= 1
        ctx.path(Style(stroke=color, width=th.lw_normal * 1.2), z=Z_ANNOTATION).polyline(pts[:k + 1])
        ctx.add(arrow_head(tip, g.angle_between(pts[k], tip), hl, th.arrow_width * 0.9, color,
                           z=Z_ANNOTATION + 0.01))
        if self.label:
            lab = Label(tex=self.label, color=color, priority=15)
            lab.candidates = ring_candidates(pts[len(pts) // 2], gap=0.6, prefer=direction(self.label_dir))
            ctx.add(lab)
