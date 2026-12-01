"""Annotations: labels, points, vectors (velocities, accelerations, forces,
reactions, inertia forces), rotation arrows (angular velocities, moments),
angles, dimensions, construction and center lines, traces, centers of mass
and coordinate axes."""

from __future__ import annotations

import numpy as np

from . import geometry as g
from . import symbols as sym
from .element import Element, register
from .primitives import (Z_ANNOTATION, Z_BACK, Z_CONSTRUCTION, Z_PIN, Z_SLIDER, Z_TRACE, Label,
                         Style, arrow_head, direction, ring_candidates)

VECTOR_COLORS = {"velocity": "velocity", "acceleration": "acceleration", "force": "force",
                 "reaction": "reaction", "inertia": "inertia", "moment": "moment",
                 "generic": "ink", "highlight": "highlight"}


@register("text")
class Text(Element):
    """LaTeX text at p. With ``auto=True`` (default) it is placed next to p
    where it does not overlap the drawing (``direction`` is the preferred
    side, in degrees); with ``auto=False`` it is placed at p, centered or
    by its ``anchor`` ("west" puts its left side at p, "north east" its
    upper right corner...)."""

    ANCHORS = {"center": (0, 0), "west": (1, 0), "east": (-1, 0), "north": (0, -1), "south": (0, 1),
               "north west": (1, -1), "north east": (-1, -1), "south west": (1, 1),
               "south east": (-1, 1)}

    def __init__(self, p, tex, direction=None, auto=True, color="ink", small=False, rotate=0.0,
                 background=None, gap=None, anchor="center"):
        self.p, self.tex, self.direction, self.auto = g.P(p), tex, direction, auto
        self.color, self.small, self.rotate, self.background, self.gap = color, small, rotate, background, gap
        if anchor not in self.ANCHORS:
            raise ValueError(f"unknown anchor {anchor!r}")
        self.anchor = anchor

    def build(self, ctx):
        c = ctx.T(self.p)
        font = ctx.theme.font_small if self.small else ""
        if self.auto:
            lab = ctx.point_label(self.tex, c, prefer=self.direction, color=self.color, font=font,
                                  gap=self.gap if self.gap is not None else 0.4)
        else:
            ax, ay = self.ANCHORS[self.anchor]
            lab = ctx.add(Label(tex=self.tex, color=self.color, font=font,
                                candidates=lambda w, h: [(c + np.array([ax * w / 2, ay * h / 2]), 0.0)]))
        lab.rotate = self.rotate
        lab.background = self.background


@register("point")
class Point(Element):
    """Marked point (small dot) with an optional label.

    kind: "dot", "open" (small circle), "cross", "mass" (a point mass: a
    black disc of ``radius`` mm) or "none".
    """

    def __init__(self, p, label=None, kind="dot", label_dir=None, color="ink", radius=1.2):
        self.p, self.label, self.kind, self.label_dir, self.color = g.P(p), label, kind, label_dir, color
        self.radius = radius

    def build(self, ctx):
        th = ctx.theme
        c = ctx.T(self.p)
        clear = 0.0
        if self.kind == "dot":
            ctx.path(Style(stroke=None, fill=self.color), z=Z_PIN).circle(c, 0.55)
            clear = 0.55
        elif self.kind == "open":
            ctx.path(Style(stroke=self.color, width=th.lw_normal, fill="white"), z=Z_PIN).circle(c, 0.6)
            clear = 0.6
        elif self.kind == "mass":
            ctx.path(Style(stroke=None, fill=self.color), z=Z_PIN).circle(c, self.radius)
            clear = self.radius
        elif self.kind == "cross":
            k = ctx.path(Style(stroke=self.color, width=th.lw_normal), z=Z_PIN)
            k.move(c + (-0.9, -0.9)).line(c + (0.9, 0.9)).move(c + (-0.9, 0.9)).line(c + (0.9, -0.9))
            clear = 0.9
        if self.label:
            ctx.point_label(self.label, c, clearance=clear, prefer=self.label_dir, color=self.color)


@register("number")
class Number(Element):
    """Circled link number at p (exactly there, unless ``auto``)."""

    def __init__(self, p, n, auto=False):
        self.p, self.n, self.auto = g.P(p), n, auto

    def build(self, ctx):
        c = ctx.T(self.p)
        lab = Label(tex=f"${self.n}$", frame="circle", priority=30, font=ctx.theme.font_small)
        lab.candidates = ring_candidates(c, gap=0.3) if self.auto else [(c, 0.0)]
        ctx.add(lab)


@register("vector")
class Vector(Element):
    """Vector drawn from p (or ending at p, with ``to=True``).

    The vector is ``v`` in model units, or ``length`` mm on paper along
    ``angle`` degrees. kind: "velocity", "acceleration", "force",
    "reaction" (wavy shaft), "inertia" (dashed), "generic" or "highlight".

    Convention for free body diagrams: use "reaction" (wavy) only for forces
    whose direction is unknown; a force of known direction (a component, a
    normal or friction force, a force along a two-force member, a weight)
    is a straight arrow ("force", or "generic" for black).
    """

    def __init__(self, p, v=None, label=None, kind="generic", to=False, angle=None, length=None,
                 label_dir=None, color=None, offset=0.0, label_at="end"):
        """label_at: "end" (next to the free end) or "middle" (beside the
        shaft, as usual for position vectors). offset: gap (mm) between the
        point and the vector."""
        self.label_at = label_at
        self.p = g.P(p)
        self.v = None if v is None else g.P(v)
        self.label, self.kind, self.to = label, kind, to
        self.angle, self.length, self.label_dir, self.color, self.offset = angle, length, label_dir, color, offset

    def build(self, ctx):
        c = ctx.T(self.p)
        if self.v is not None:
            d = ctx.T(self.v)
        else:
            d = g.polar(self.length, self.angle)
        if g.norm(d) < 1e-6:
            return
        u = g.unit(d)
        if self.to:
            a, b = c - d - self.offset * u, c - self.offset * u
        else:
            a, b = c + self.offset * u, c + d + self.offset * u
        color = self.color or VECTOR_COLORS.get(self.kind, self.kind)
        sym.arrow(ctx, a, b, color, dash="dashed" if self.kind == "inertia" else None,
                  wave=(self.kind == "reaction"))
        if self.label and self.label_at == "middle":
            lab = Label(tex=self.label, color=color, priority=20)
            nrm = g.perp(u)
            mid = (a + b) / 2

            def cands(w, h, mid=mid, nrm=nrm, L=g.dist(a, b)):
                ext = (w / 2) * abs(nrm[0]) + (h / 2) * abs(nrm[1])
                out = []
                for t, pt in ((0.0, 0.0), (0.15, 0.4), (-0.15, 0.4), (0.3, 1.0), (-0.3, 1.0)):
                    for sgn, ps in ((1, 0.0), (-1, 0.1)):
                        for k, sk in ((0.8, 0.0), (2.0, 0.8)):
                            out.append((mid + t * L * u + sgn * (k + ext) * nrm, pt + ps + sk))
                return out

            lab.candidates = cands
            ctx.add(lab)
        elif self.label:
            ang = g.angle_of(u)
            # label next to the free end: the tip, or the tail for arrows
            # that end at the point
            anchor = a if self.to else b
            prefer = (ang + 180) if self.to else ang
            if self.label_dir is not None:
                prefer = self.label_dir
            lab = Label(tex=self.label, color=color, priority=20)
            lab.candidates = ring_candidates(anchor, gap=0.5, prefer=prefer, spread=0.6)
            ctx.add(lab)


@register("rotation")
class Rotation(Element):
    """Curved arrow around a point: angular velocity, angular acceleration
    or moment.

    radius: mm on paper. start: angle (degrees) where the arc starts; sweep:
    signed angle (positive = counterclockwise).
    """

    def __init__(self, center, label=None, sweep=120.0, start=None, radius=4.2, kind="velocity",
                 label_dir=None, color=None):
        self.c, self.label, self.sweep, self.start = g.P(center), label, float(sweep), start
        self.radius, self.kind, self.label_dir, self.color = radius, kind, label_dir, color

    def build(self, ctx):
        c = ctx.T(self.c)
        a0 = self.start if self.start is not None else (210.0 if self.sweep > 0 else -30.0)
        a1 = a0 + self.sweep
        color = self.color or VECTOR_COLORS.get(self.kind, self.kind)
        sym.arc_arrow(ctx, c, self.radius, a0, a1, color, width=ctx.theme.lw_normal * 1.2)
        if self.label:
            mid = (a0 + a1) / 2 if self.label_dir is None else direction(self.label_dir)
            lab = Label(tex=self.label, color=color, priority=15)
            lab.candidates = ring_candidates(c + g.polar(self.radius, mid), gap=0.6, prefer=mid,
                                             spread=0.8)
            ctx.add(lab)


def _dir(vertex, d):
    """Direction in degrees from a number or from a point."""
    if np.ndim(d) == 0:
        return float(d)
    return g.angle_between(vertex, d)


@register("angle")
class Angle(Element):
    """Angle mark at vertex, from direction a (degrees, or a point) to
    direction b, counterclockwise. radius in mm on paper.

    arrow: None, "end", "start" or "both". reference: draws a dashed line of
    that length (mm) along direction a (useful for angles measured from the
    horizontal).
    """

    def __init__(self, vertex, a, b, label=None, radius=6.0, arrow="end", reference=None,
                 color="ink", label_dir=None, cw=False):
        self.v, self.a, self.b, self.label, self.radius = g.P(vertex), a, b, label, radius
        self.arrow, self.reference, self.color, self.label_dir, self.cw = arrow, reference, color, label_dir, cw

    def build(self, ctx):
        th = ctx.theme
        c = ctx.T(self.v)
        a0 = _dir(self.v, self.a)
        a1 = _dir(self.v, self.b)
        sweep = g.ccw_span(a0, a1)
        if self.cw:
            sweep = sweep - 360.0
        if self.reference:
            ctx.path(Style(stroke="construction", width=th.lw_thin, dash="dashed", cap="butt"),
                     z=Z_CONSTRUCTION).move(c).line(c + g.polar(self.reference, a0))
        r = self.radius
        if self.arrow in ("end", "both"):
            sym.arc_arrow(ctx, c, r, a0, a0 + sweep, self.color, width=th.lw_normal,
                          both=(self.arrow == "both"), head_length=1.6, head_width=1.1,
                          z=Z_ANNOTATION)
        elif self.arrow == "start":
            sym.arc_arrow(ctx, c, r, a0 + sweep, a0, self.color, width=th.lw_normal,
                          head_length=1.6, head_width=1.1, z=Z_ANNOTATION)
        else:
            ctx.path(Style(stroke=self.color, width=th.lw_normal), z=Z_ANNOTATION).arc(
                c, r, a0, a0 + sweep)
        if self.label:
            mid = a0 + sweep / 2 if self.label_dir is None else direction(self.label_dir)
            lab = Label(tex=self.label, color=self.color, priority=12)

            def cands(w, h, mid=mid):
                out = []
                for dm, pm in ((0, 0), (-0.22, 0.6), (0.22, 0.6), (-0.4, 1.4), (0.4, 1.4)):
                    m = mid + dm * sweep
                    u = g.polar(1.0, m)
                    ext = (w / 2) * abs(u[0]) + (h / 2) * abs(u[1])
                    for s, ps in ((0.7, 0.0), (1.8, 0.8), (3.2, 1.6)):
                        out.append((c + (r + s + ext) * u, pm + ps))
                    # inside the arc, if it is large enough
                    if r > 2 * ext + 2.5:
                        out.append((c + (r - 0.8 - ext) * u, pm + 1.2))
                return out

            lab.candidates = cands
            ctx.add(lab)


@register("dimension")
class Dimension(Element):
    """Dimension between a and b, with extension lines and arrows.

    kind: "aligned" (parallel to a-b), "horizontal" or "vertical". offset:
    distance (mm on paper) from a-b to the dimension line, positive to the
    left of a->b (above, for a horizontal dimension from left to right).
    """

    def __init__(self, a, b, label=None, offset=6.0, kind="aligned", color="dimension", gap=0.8,
                 text_side=1, upright=False):
        """gap: free space (mm) between the dimensioned points and the
        start of the extension lines, which are drawn behind everything.
        upright=True keeps the text horizontal (better for short labels
        such as "h" on vertical dimensions); text_side=-1 puts the text on
        the other side of the dimension line."""
        self.a, self.b, self.label, self.offset, self.kind = g.P(a), g.P(b), label, offset, kind
        self.color, self.gap, self.text_side, self.upright = color, gap, text_side, upright

    def build(self, ctx):
        th = ctx.theme
        a, b = ctx.T(self.a), ctx.T(self.b)
        if self.kind == "horizontal":
            u = np.array([1.0 if b[0] >= a[0] else -1.0, 0.0])
        elif self.kind == "vertical":
            u = np.array([0.0, 1.0 if b[1] >= a[1] else -1.0])
        else:
            u = g.unit(b - a)
        n = g.perp(u)
        # dimension line at a fixed distance from the reference line through a
        da = self.offset
        db = self.offset + float(np.dot(a - b, n))
        pa = a + da * n
        pb = b + db * n
        st = Style(stroke=self.color, width=th.lw_thin, cap="butt")
        for p, d in ((a, da), (b, db)):
            if abs(d) > self.gap:
                s = 1 if d > 0 else -1
                ctx.path(st, z=Z_BACK + 1, obstacle=False).move(p + s * self.gap * n) \
                    .line(p + (d + s * 1.2) * n)
        L = g.dist(pa, pb)
        hl, hw = th.dim_arrow_length, th.dim_arrow_width
        n0 = len(ctx.paths)
        if L > 2.6 * hl:
            sym.arrow(ctx, pa, pb, self.color, width=th.lw_thin, kind="triangle", start_head=True,
                      head_length=hl, head_width=hw, z=Z_ANNOTATION)
        else:   # arrows outside
            ctx.path(st, z=Z_ANNOTATION).move(pa - 2.2 * hl * u).line(pb + 2.2 * hl * u)
            ctx.add(arrow_head(pa, g.angle_of(u), hl, hw, self.color, "triangle", z=Z_ANNOTATION))
            ctx.add(arrow_head(pb, g.angle_of(-u), hl, hw, self.color, "triangle", z=Z_ANNOTATION))
        for p_ in ctx.paths[n0:]:
            p_.body = True      # its own text may touch them
        if self.label:
            ang = g.angle_of(u)
            # readable text: rotate between -90 and 90 degrees
            rot = ang
            while rot > 90.0001:
                rot -= 180
            while rot <= -90:
                rot += 180
            if self.upright:
                rot = 0.0
            lab = Label(tex=self.label, color=self.color, priority=5, rotate=rot, ignore_owner=True)
            mid = (pa + pb) / 2
            side = n if self.text_side >= 0 else -n
            # text beside the line, on the side given by text_side
            up = side if self.upright else g.polar(1.0, rot + 90)
            if float(np.dot(up, side)) < 0:
                up = -up

            def cands(w, h, mid=mid, up=up):
                if self.upright:
                    ext = (w / 2) * abs(up[0]) + (h / 2) * abs(up[1])
                else:
                    ext = (lab.h + lab.d) / 2
                out = []
                for t, pt in ((0.0, 0.0), (0.25, 1.0), (-0.25, 1.0)):
                    out.append((mid + t * L * u + (ext + 0.5) * up, pt))
                return out

            lab.candidates = cands
            ctx.add(lab)


@register("line")
class Line(Element):
    """Auxiliary line from a to b.

    style: "construction" (thin dashed gray), "center" (dash-dot center
    line), "hidden" (dashed), "thin", "normal" or "thick". extend: extra
    length (mm) at both ends.
    """

    STYLES = {
        "construction": dict(stroke="construction", w="lw_thin", dash="dashed"),
        "center": dict(stroke="construction", w="lw_thin", dash="dashdot"),
        "hidden": dict(stroke="ink", w="lw_thin", dash="densely dashed"),
        "dotted": dict(stroke="construction", w="lw_normal", dash="dotted"),
        "thin": dict(stroke="ink", w="lw_thin", dash=None),
        "normal": dict(stroke="ink", w="lw_normal", dash=None),
        "thick": dict(stroke="ink", w="lw_thick", dash=None),
    }

    def __init__(self, a, b, style="construction", extend=0.0, color=None, label=None, front=False,
                 obstacle=None):
        """front=True draws the line over the links (edges and details
        drawn on a body). extend may be a pair (at a, at b). obstacle:
        whether labels avoid the line (default: not for construction and
        center lines)."""
        self.a, self.b, self.style, self.extend, self.color, self.label = g.P(a), g.P(b), style, extend, color, label
        self.front, self.obstacle = front, obstacle

    def build(self, ctx):
        th = ctx.theme
        s = self.STYLES[self.style]
        a, b = ctx.T(self.a), ctx.T(self.b)
        u = g.unit(b - a)
        e0, e1 = self.extend if np.ndim(self.extend) else (self.extend, self.extend)
        a, b = a - e0 * u, b + e1 * u
        st = Style(stroke=self.color or s["stroke"], width=getattr(th, s["w"]), dash=s["dash"],
                   cap="butt" if s["dash"] else "round")
        obst = self.obstacle if self.obstacle is not None else self.style not in ("construction", "center")
        ctx.path(st, z=Z_SLIDER - 0.5 if self.front else Z_CONSTRUCTION, obstacle=obst).move(a).line(b)
        if self.label:
            ctx.point_label(self.label, b, prefer=g.angle_of(u), color=self.color or s["stroke"])


@register("curve")
class Curve(Element):
    """Curve through points (a coupler curve, a trajectory...).

    smooth: Catmull-Rom spline through the points. style: "trace" (theme
    color "path"), or any style of ``Line``. arrow: arrow head at the end.
    """

    def __init__(self, points, smooth=True, closed=False, style="trace", color=None, width=None,
                 arrow=False, label=None, front=False):
        """front=True draws the curve over the links."""
        self.front = front
        self.points = [g.P(p) for p in points]
        self.smooth, self.closed, self.style, self.color, self.width = smooth, closed, style, color, width
        self.arrow, self.label = arrow, label

    def build(self, ctx):
        th = ctx.theme
        pts = [ctx.T(p) for p in self.points]
        if self.style == "trace":
            st = Style(stroke=self.color or "path", width=self.width or th.lw_thick)
            z = Z_TRACE
        else:
            s = Line.STYLES[self.style]
            st = Style(stroke=self.color or s["stroke"], width=self.width or getattr(th, s["w"]),
                       dash=s["dash"])
            z = Z_CONSTRUCTION
        if self.front:
            z = Z_SLIDER - 0.5
        p = ctx.path(st, z=z, obstacle=True)
        if self.smooth and len(pts) > 2:
            if self.closed:
                sym.smooth_closed(p, pts)
            else:
                sym.smooth_open(p, pts)
        else:
            p.polyline(pts, closed=self.closed)
        if self.arrow:
            ctx.add(arrow_head(pts[-1], g.angle_between(pts[-2], pts[-1]), th.arrow_length,
                               th.arrow_width, st.stroke, z=z + 0.01))
        if self.label:
            ctx.point_label(self.label, pts[len(pts) // 2], color=st.stroke)


@register("cog")
class CenterOfMass(Element):
    """Center of mass symbol (a circle with two black quadrants)."""

    def __init__(self, p, label=None, label_dir=None, radius=None):
        self.p, self.label, self.label_dir, self.radius = g.P(p), label, label_dir, radius

    def build(self, ctx):
        th = ctx.theme
        c = ctx.T(self.p)
        r = self.radius or th.cog_radius
        ctx.path(Style(stroke="ink", width=th.lw_normal * 0.8, fill="white"), z=Z_PIN + 1).circle(c, r)
        for a0 in (0, 180):
            ctx.path(Style(stroke=None, fill="ink"), z=Z_PIN + 1.01).move(c).arc(c, r, a0, a0 + 90).close()
        if self.label:
            ctx.point_label(self.label, c, clearance=r, prefer=self.label_dir)


@register("axes")
class Axes(Element):
    """Coordinate axes at origin: length in mm, rotated by angle."""

    def __init__(self, origin, length=10.0, angle=0.0, labels=("$x$", "$y$"), color="ink"):
        self.o, self.length, self.angle, self.labels, self.color = g.P(origin), length, angle, labels, color

    def build(self, ctx):
        th = ctx.theme
        o = ctx.T(self.o)
        for k, lab in enumerate(self.labels):
            if lab is None:
                continue
            d = g.polar(self.length, self.angle + 90 * k)
            sym.arrow(ctx, o, o + d, self.color, width=th.lw_normal, head_length=1.9, head_width=1.2,
                      z=Z_ANNOTATION)
            l2 = Label(tex=lab, color=self.color, priority=8)
            l2.candidates = ring_candidates(o + d, gap=0.4, prefer=self.angle + 90 * k, spread=1.5)
            ctx.add(l2)


@register("ic")
class InstantCenter(Element):
    """Instant center of rotation I_ij: a small marked point with its label."""

    def __init__(self, p, label=None, label_dir=None, color="ink"):
        self.p, self.label, self.label_dir, self.color = g.P(p), label, label_dir, color

    def build(self, ctx):
        th = ctx.theme
        c = ctx.T(self.p)
        ctx.path(Style(stroke=self.color, width=th.lw_normal, fill="white"), z=Z_PIN).circle(c, 0.85)
        ctx.path(Style(stroke=None, fill=self.color), z=Z_PIN + 0.01).circle(c, 0.35)
        if self.label:
            ctx.point_label(self.label, c, clearance=0.85, prefer=self.label_dir, color=self.color)



@register("scale_bar")
class ScaleBar(Element):
    """Scale bar for graphical constructions (velocity or force polygons):
    a bar of ``length`` model units starting at p, with its label."""

    def __init__(self, p, length, label, angle=0.0):
        self.p, self.length, self.label, self.angle = g.P(p), float(length), label, angle

    def build(self, ctx):
        th = ctx.theme
        a = ctx.T(self.p)
        u = g.polar(1.0, self.angle)
        b = a + ctx.L(self.length) * u
        n = g.perp(u)
        st = Style(stroke="ink", width=th.lw_normal, cap="butt")
        ctx.path(st, z=Z_ANNOTATION).move(a).line(b)
        for q in (a, b):
            ctx.path(st, z=Z_ANNOTATION).move(q - 0.8 * n).line(q + 0.8 * n)
        lab = Label(tex=self.label, priority=5, font=th.font_small)
        lab.candidates = ring_candidates((a + b) / 2, gap=0.6, prefer=self.angle + 90, spread=2.0)
        ctx.add(lab)


@register("callout")
class Callout(Element):
    """Text placed away from a point and joined to it by a leader arrow
    ("contact point", "rolling"...). distance: rough length of the leader
    (mm); direction: preferred side (degrees or a name like "above left")."""

    def __init__(self, p, tex, direction=None, distance=7.0, small=True, also=(), circles=False,
                 at=None):
        """also: more points the text refers to (one leader to each);
        circles=True marks every target with a small circle; at: fixed
        position of the text (model units) instead of an automatic one."""
        self.at = None if at is None else g.P(at)
        self.p, self.tex, self.direction, self.distance, self.small = g.P(p), tex, direction, distance, small
        self.also = [g.P(q) for q in also]
        self.circles = circles

    def build(self, ctx):
        c = ctx.T(self.p)
        targets = [c] + [ctx.T(q) for q in self.also]
        lab = Label(tex=self.tex, priority=40, font=ctx.theme.font_small if self.small else "")
        lab.candidates = ring_candidates(np.mean(targets, axis=0) if len(targets) > 1 else c,
                                         gap=self.distance, prefer=self.direction, spread=0.5,
                                         steps=(0.0, 1.5, 3.0, 5.0))
        if self.at is not None:
            lab.candidates = [(ctx.T(self.at), 0.0)]
        lab.leader = targets
        ctx.add(lab)
        if self.circles:
            for t in targets:
                ctx.path(Style(stroke="ink", width=ctx.theme.lw_normal), z=Z_ANNOTATION,
                         obstacle=False).circle(t, 1.1)


@register("arc")
class Arc(Element):
    """Circular arc (a compass arc of a graphical construction): center and
    radius in model units, from angle a0 to a1 (degrees). style: any style
    of ``Line``."""

    def __init__(self, center, r, a0=0.0, a1=360.0, style="construction", color=None):
        self.c, self.r, self.a0, self.a1, self.style, self.color = g.P(center), float(r), a0, a1, style, color

    def build(self, ctx):
        th = ctx.theme
        s = Line.STYLES[self.style]
        st = Style(stroke=self.color or s["stroke"], width=getattr(th, s["w"]), dash=s["dash"],
                   cap="butt" if s["dash"] else "round")
        p = ctx.path(st, z=Z_CONSTRUCTION, obstacle=self.style not in ("construction", "center"))
        if abs(self.a1 - self.a0) >= 360:
            p.circle(ctx.T(self.c), ctx.L(self.r))
        else:
            p.arc(ctx.T(self.c), ctx.L(self.r), self.a0, self.a1)


@register("right_angle")
class RightAngle(Element):
    """Right angle mark at vertex between direction a (degrees or a point)
    and the direction 90 degrees counterclockwise from it; size in mm."""

    def __init__(self, vertex, a, size=2.0, color="ink"):
        self.v, self.a, self.size, self.color = g.P(vertex), a, size, color

    def build(self, ctx):
        c = ctx.T(self.v)
        a0 = _dir(self.v, self.a)
        u, w = g.polar(self.size, a0), g.polar(self.size, a0 + 90)
        ctx.path(Style(stroke=self.color, width=ctx.theme.lw_thin * 1.3), z=Z_ANNOTATION) \
            .move(c + u).line(c + u + w).line(c + w)
