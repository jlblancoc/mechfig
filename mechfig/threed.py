"""Simple 3D sketches with an oblique (cabinet) projection: axes, vectors,
circles and cylinders, for dynamics figures (momentum of a particle, a disc
with its axes, an unbalanced rotor...)."""

from __future__ import annotations

import math

import numpy as np

from . import geometry as g
from . import symbols as sym
from .element import Element, register
from .primitives import Z_ANNOTATION, Z_LINK, Label, Style, ring_candidates


class Oblique:
    """Oblique projection: x and y are drawn true size (x to the right, z
    up) and y recedes along ``angle`` degrees, shortened by ``ratio``.
    With the default ``axes="xyz"`` the (X, Y, Z) of a point map to
    (depth, right, up), the usual right-handed view of textbooks: X towards
    the reader (drawn down-left), Y to the right, Z up."""

    def __init__(self, angle: float = 215.0, ratio: float = 0.6):
        self.d = g.polar(ratio, angle)

    def __call__(self, x, y=None, z=None):
        if y is None:
            x, y, z = x
        return float(x) * self.d + np.array([float(y), float(z)])


@register("axes3d")
class Axes3D(Element):
    """Three axes X, Y, Z at origin (3D point) with the projection proj."""

    def __init__(self, proj, origin=(0, 0, 0), length=12.0, labels=("$X$", "$Y$", "$Z$"),
                 color="ink"):
        self.proj, self.o, self.length, self.labels, self.color = proj, origin, length, labels, color

    def build(self, ctx):
        th = ctx.theme
        o3 = np.asarray(self.o, float)
        o = ctx.T(self.proj(o3))
        for k, lab in enumerate(self.labels):
            if lab is None:
                continue
            e = np.zeros(3)
            e[k] = 1.0
            tip = ctx.T(self.proj(o3 + e * self.length / ctx.s * (1.0 if k else 1.0)))
            sym.arrow(ctx, o, tip, self.color, width=th.lw_normal * 1.2, z=Z_ANNOTATION)
            l2 = Label(tex=lab, color=self.color, priority=8)
            l2.candidates = ring_candidates(tip, gap=0.4, prefer=g.angle_between(o, tip), spread=1.5)
            ctx.add(l2)


@register("circle3d")
class Circle3D(Element):
    """Circle of radius r centered at c (3D), normal to the axis ``axis``
    (0, 1 or 2 for X, Y, Z), projected with proj. fill: fills the ellipse."""

    def __init__(self, proj, c, r, axis=2, fill=None, style="normal", z=None):
        self.proj, self.c, self.r, self.axis, self.fill, self.style, self.z = proj, c, r, axis, fill, style, z

    def points(self, n=72):
        c = np.asarray(self.c, float)
        i, j = [k for k in range(3) if k != self.axis]
        out = []
        for k in range(n):
            t = 2 * math.pi * k / n
            p = c.copy()
            p[i] += self.r * math.cos(t)
            p[j] += self.r * math.sin(t)
            out.append(self.proj(p))
        return out

    def build(self, ctx):
        th = ctx.theme
        pts = [ctx.T(p) for p in self.points()]
        st = Style(stroke="ink", width=th.lw_normal, fill=self.fill,
                   dash="densely dashed" if self.style == "hidden" else None)
        ctx.path(st, z=(Z_LINK if self.z is None else self.z) + ctx.next_order()).polyline(pts, closed=True)


@register("cylinder3d")
class Cylinder3D(Element):
    """Cylinder (a shaft, a disc) between 3D points a and b along a
    coordinate axis (0, 1 or 2), radius r, shaded with ``fill``."""

    def __init__(self, proj, a, b, r, axis=1, fill=None, z=None):
        self.proj, self.a, self.b, self.r, self.axis, self.fill, self.z = proj, a, b, r, axis, fill, z

    def build(self, ctx):
        th = ctx.theme
        z = (Z_LINK if self.z is None else self.z) + ctx.next_order()
        ca = Circle3D(self.proj, self.a, self.r, self.axis).points(96)
        cb = Circle3D(self.proj, self.b, self.r, self.axis).points(96)
        ca = [ctx.T(p) for p in ca]
        cb = [ctx.T(p) for p in cb]
        # silhouette: hull of both ellipses
        hull = g.convex_hull(ca + cb)
        fill = self.fill or th.link_fill
        ctx.path(Style(stroke="ink", width=th.lw_normal, fill=fill), z=z).polyline(hull, closed=True)
        # visible end face: the one nearer the viewer along the receding axis
        ctx.path(Style(stroke="ink", width=th.lw_normal, fill=fill), z=z + 1e-4).polyline(cb, closed=True)
