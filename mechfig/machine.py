"""Machine elements: springs, dampers, hydraulic cylinders, shafts, gears
(front view with exact involute teeth, and side view for gear train
schematics), pulleys and belts."""

from __future__ import annotations

import math

import numpy as np

from . import geometry as g
from . import symbols as sym
from .element import Element, register
from .links import inside_number
from .primitives import Z_CONSTRUCTION, Z_LINK, Z_SLIDER, Label, Style


@register("spring")
class Spring(Element):
    """Linear spring from a to b. kind: "zigzag" or "coil"."""

    def __init__(self, a, b, kind="zigzag", coils=None, amplitude=None, lead=1.6, label=None,
                 label_dir=None):
        self.a, self.b, self.kind, self.coils = g.P(a), g.P(b), kind, coils
        self.amplitude, self.lead, self.label, self.label_dir = amplitude, lead, label, label_dir

    def build(self, ctx):
        th = ctx.theme
        a, b = ctx.T(self.a), ctx.T(self.b)
        L = g.dist(a, b)
        u = g.unit(b - a)
        n = g.perp(u)
        amp = th.spring_amplitude if self.amplitude is None else self.amplitude
        lead = min(self.lead, 0.2 * L)
        body = L - 2 * lead
        p = ctx.path(Style(stroke="ink", width=th.lw_normal), z=Z_LINK)
        p.move(a).line(a + lead * u)
        if self.kind == "zigzag":
            k = self.coils or max(3, round(body / (2 * th.spring_pitch)))
            m = 2 * k
            for i in range(m):
                s = lead + body * (i + 0.5) / m
                p.line(a + s * u + (amp if i % 2 == 0 else -amp) * n)
            p.line(b - lead * u)
        elif self.kind == "coil":
            k = self.coils or max(4, round(body / (1.25 * th.spring_pitch)))
            # prolate trochoid: loops like a helix seen from the side
            back = 0.42 * amp
            pitch = (body - 2 * back) / k if k else body
            npts = 24 * k
            for i in range(npts + 1):
                t = 2 * math.pi * k * i / npts
                s = lead + back + pitch * t / (2 * math.pi) - back * math.sin(t)
                p.line(a + s * u - amp * math.cos(t) * n)
            p.line(b - lead * u)
        else:
            raise ValueError(f"unknown spring kind {self.kind!r}")
        p.line(b)
        if self.label:
            ctx.point_label(self.label, (a + b) / 2, clearance=amp,
                            prefer=self.label_dir if self.label_dir is not None else g.angle_of(n))


@register("damper")
class Damper(Element):
    """Viscous damper (dashpot) from a to b."""

    def __init__(self, a, b, width=3.4, label=None, label_dir=None):
        self.a, self.b, self.width, self.label, self.label_dir = g.P(a), g.P(b), width, label, label_dir

    def build(self, ctx):
        th = ctx.theme
        a, b = ctx.T(self.a), ctx.T(self.b)
        L = g.dist(a, b)
        u, n = g.unit(b - a), g.perp(g.unit(b - a))
        w = self.width
        cl = min(5.0, 0.45 * L)          # cylinder length
        c0 = a + (L - cl) / 2 * u
        st = Style(stroke="ink", width=th.lw_normal)
        p = ctx.path(st, z=Z_LINK)
        p.move(a).line(c0)
        p.move(c0 + w / 2 * n + cl * u).line(c0 + w / 2 * n).line(c0 - w / 2 * n).line(c0 - w / 2 * n + cl * u)
        pp = c0 + 0.55 * cl * u
        q = ctx.path(Style(stroke="ink", width=th.lw_thick), z=Z_LINK)
        q.move(pp + 0.36 * w * n).line(pp - 0.36 * w * n)
        ctx.path(st, z=Z_LINK).move(pp).line(b)
        if self.label:
            ctx.point_label(self.label, (a + b) / 2, clearance=w / 2,
                            prefer=self.label_dir if self.label_dir is not None else g.angle_of(n))


@register("cylinder")
class Cylinder(Element):
    """Hydraulic or pneumatic cylinder from a (base of the barrel) to b (end
    of the rod). barrel: barrel length as a fraction of |ab|; extension:
    fraction of the barrel covered by the rod."""

    def __init__(self, a, b, barrel=0.55, bore=3.6, rod=1.3, pins=True, label=None, label_dir=None):
        self.a, self.b, self.barrel, self.bore, self.rod = g.P(a), g.P(b), barrel, bore, rod
        self.pins, self.label, self.label_dir = pins, label, label_dir

    def build(self, ctx):
        th = ctx.theme
        a, b = ctx.T(self.a), ctx.T(self.b)
        L = g.dist(a, b)
        u = g.unit(b - a)
        ang = g.angle_of(u)
        bl = self.barrel * L
        st = Style(stroke="ink", width=th.lw_normal, fill=th.link_fill)
        z = ctx.link_z(None, (self.a, self.b))    # over a slider it is pinned to
        sym.rect(ctx.path(st, z=z + 0.1), a + bl / 2 * u, bl, self.bore, ang, corner=0.5)
        piston = a + (bl - 0.9) * u
        sym.rect(ctx.path(Style(stroke="ink", width=th.lw_normal, fill="white"), z=z + 0.2),
                 (piston + b) / 2, g.dist(piston, b), self.rod, ang)
        sym.rect(ctx.path(Style(stroke="ink", width=th.lw_normal, fill=th.slider_fill), z=z + 0.3),
                 piston, 1.0, self.bore - 2 * 0.45, ang)
        if self.pins:
            sym.pin(ctx, a)
            sym.pin(ctx, b)
        if self.label:
            ctx.point_label(self.label, a + bl / 2 * u, clearance=self.bore / 2,
                            prefer=self.label_dir if self.label_dir is not None else ang + 90)


@register("shaft")
class Shaft(Element):
    """Shaft from a to b (side view), with a center line. diameter in mm.

    style: "block" (a narrow rectangle) or "line" (a single line, for
    schematics where gears are lines too); default from the theme
    (train_style).
    """

    def __init__(self, a, b, diameter=1.6, center_line=True, label=None, label_at="b", style=None):
        """label: text at the end ``label_at`` ("a" or "b") of the shaft."""
        self.a, self.b, self.d, self.center_line, self.label = g.P(a), g.P(b), diameter, center_line, label
        self.label_at, self.style = label_at, style

    def build(self, ctx):
        th = ctx.theme
        a, b = ctx.T(self.a), ctx.T(self.b)
        ang = g.angle_between(a, b)
        if (self.style or th.train_style) == "line":
            ctx.path(Style(stroke="ink", width=th.lw_gear * 0.7, cap="butt"), z=Z_LINK - 1).move(a).line(b)
        else:
            sym.rect(ctx.path(Style(stroke="ink", width=th.lw_normal, fill=th.link_fill), z=Z_LINK - 1),
                     (a + b) / 2, g.dist(a, b), self.d, ang)
        if self.center_line and (self.style or th.train_style) != "line":
            u = g.unit(b - a)
            ctx.path(Style(stroke="construction", width=th.lw_thin, dash="dashdot", cap="butt"),
                     z=Z_CONSTRUCTION, obstacle=False).move(a - 2.5 * u).line(b + 2.5 * u)
        if self.label:
            if self.label_at == "a":
                ctx.point_label(self.label, a - 2.5 * g.unit(b - a), prefer=ang + 180)
            else:
                ctx.point_label(self.label, b + 2.5 * g.unit(b - a), prefer=ang)


@register("gear_side")
class GearSide(Element):
    """Gear seen from the side, for gear train schematics.

    center: point on the shaft axis; diameter (pitch) and face width in
    model units; angle: direction of the axis. internal=True draws a ring
    gear (teeth inside) with its web on the side given by web (+1/-1, or 0
    for none).
    half=True draws only the half on the left of the axis direction (above
    it, for a horizontal axis), as in half-section schematics.
    style: "block" (rectangles) or "line" (each gear is a line along its
    diameter with short ticks at its ends, as in Avello's textbook); the
    default comes from the theme (train_style).
    """

    def __init__(self, center, diameter, face, angle=0.0, internal=False, web=1, label=None,
                 label_dir=None, hub=True, half=False, fill=None, label_pos="end", style=None):
        """label_pos: "end" puts the label beyond the end of the gear (as in
        compound train schematics), "side" next to its middle."""
        self.label_pos = label_pos
        self.c, self.d, self.face, self.angle = g.P(center), float(diameter), float(face), float(angle)
        self.internal, self.web, self.label, self.label_dir, self.hub = internal, web, label, label_dir, hub
        self.half, self.fill, self.style = half, fill, style

    def _build_line(self, ctx, c, R, b, u, n, sides, z):
        th = ctx.theme
        st = Style(stroke="ink", width=th.lw_gear, cap="butt")
        t = b if b > 1.2 else th.gear_tick
        p = ctx.path(st, z=z)
        if not self.internal:
            # line along the diameter with a tick at each end
            ends = [c + s_ * R * n for s_ in sides]
            p.move(c if self.half else ends[1]).line(ends[0])
            for e in ends:
                p.move(e - t / 2 * u).line(e + t / 2 * u)
        else:
            # ring: the rim goes outwards from the pitch radius (tick at its
            # inner end); with web=+1/-1 a bracket joins it to its shaft on
            # that side, with web=0 it is left free (to fix it to the ground)
            rim = max(2.5, 0.18 * R)
            off = self.web * max(t, 4.0)
            for s_ in sides:
                e = c + s_ * R * n
                o = c + s_ * (R + rim) * n
                p.move(e - t / 2 * u).line(e + t / 2 * u)
                p.move(e).line(o)
                if self.web:
                    p.line(o + off * u).line(c + off * u)

    def build(self, ctx):
        th = ctx.theme
        c = ctx.T(self.c)
        R = ctx.L(self.d) / 2
        b = ctx.L(self.face)
        u = g.polar(1.0, self.angle)
        n = g.perp(u)
        st = Style(stroke="ink", width=th.lw_normal, fill=self.fill or th.link_fill)
        z = Z_LINK + ctx.next_order()
        sides = (1,) if self.half else (1, -1)
        if (self.style or th.train_style) == "line":
            self._build_line(ctx, c, R, b, u, n, sides, z)
        elif not self.internal:
            if self.half:
                sym.rect(ctx.path(st, z=z), c + R / 2 * n, b, R, self.angle)
            else:
                sym.rect(ctx.path(st, z=z), c, b, 2 * R, self.angle)
        else:
            rim = max(1.6, 0.12 * R)
            for s_ in sides:
                sym.rect(ctx.path(st, z=z), c + s_ * (R + rim / 2) * n, b, rim, self.angle)
            wc = c + self.web * (b / 2 + 0.6) * u
            if self.half:
                sym.rect(ctx.path(st, z=z - 1e-4), wc + (R + rim) / 2 * n, 1.2, R + rim, self.angle)
            else:
                sym.rect(ctx.path(st, z=z - 1e-4), wc, 1.2, 2 * (R + rim), self.angle)
        if self.label:
            if self.label_pos == "side":
                mid = c + (R / 2 if (self.half and not self.internal) else
                           (R + 0.6 if self.internal else 0.6 * R)) * n
                ctx.point_label(self.label, mid - b / 2 * u, clearance=0.5,
                                prefer=self.label_dir if self.label_dir is not None else self.angle + 180)
            else:
                # beyond the end of the gear on the side of label_dir
                from .primitives import direction
                d = direction(self.label_dir)
                end = -1 if (d is not None and float(np.dot(g.polar(1.0, d), n)) < 0) else 1
                ctx.point_label(self.label, c + end * R * n, clearance=0.6,
                                prefer=d if d is not None else self.angle + 90)


def involute_outline(z, m, alpha_deg=20.0, x=0.0, phase_deg=0.0, n_inv=10):
    """Points of the outline of an involute spur gear centered at the origin
    (no root fillet). Tooth 0 is centered at phase_deg."""
    alpha = math.radians(alpha_deg)

    def inv(a):
        return math.tan(a) - a

    r = m * z / 2
    rb = r * math.cos(alpha)
    ra = r + m * (1 + x)
    rf = r - m * (1.25 - x)
    psi = (math.pi / 2 + 2 * x * math.tan(alpha)) / z

    def half(rho):
        rho = max(rho, rb)
        return psi + inv(alpha) - inv(math.acos(rb / rho))

    pts = []
    r0 = max(rf, rb)
    radii = [r0 + (ra - r0) * k / (n_inv - 1) for k in range(n_inv)]
    phi0 = math.radians(phase_deg)
    for k in range(z):
        c = phi0 + 2 * math.pi * k / z
        if rf < rb:
            pts.append((rf, c - half(rb)))
        for rho in radii:
            pts.append((rho, c - half(rho)))
        ta = half(ra)
        for j in range(1, 4):
            pts.append((ra, c - ta + 2 * ta * j / 4))
        for rho in reversed(radii):
            pts.append((rho, c + half(rho)))
        if rf < rb:
            pts.append((rf, c + half(rb)))
        tr = half(rb if rf < rb else r0)
        a0, a1 = c + tr, c + 2 * math.pi / z - tr
        for j in range(1, 4):
            pts.append((rf, a0 + (a1 - a0) * j / 4))
    return [np.array([rho * math.cos(t), rho * math.sin(t)]) for rho, t in pts], \
        dict(r=r, rb=rb, ra=ra, rf=rf)


@register("gear")
class Gear(Element):
    """Spur gear seen from the front.

    z teeth, module m (model units), pressure angle alpha, profile shift x,
    phase: angle (degrees) of the center line of a tooth. style: "teeth"
    (exact involute profile) or "circles" (pitch circle and addendum
    circle). pitch_circle: draws the pitch circle as a center line.
    """

    def __init__(self, center, z, m, alpha=20.0, x=0.0, phase=0.0, style="teeth", pitch_circle=True,
                 base_circle=False, hub=0.18, number=None, fill=None, center_pin=True):
        self.c, self.z, self.m, self.alpha, self.x, self.phase = g.P(center), int(z), float(m), alpha, x, phase
        self.style, self.pitch_circle, self.base_circle, self.hub = style, pitch_circle, base_circle, hub
        self.number, self.fill, self.center_pin = number, fill, center_pin

    @property
    def pitch_radius(self):
        return self.m * self.z / 2

    def build(self, ctx):
        th = ctx.theme
        c = ctx.T(self.c)
        z = Z_LINK + ctx.next_order()
        pts, d = involute_outline(self.z, self.m, self.alpha, self.x, self.phase)
        st = Style(stroke="ink", width=th.lw_normal * 0.85, fill=self.fill or th.link_fill)
        if self.style == "teeth":
            ctx.path(st, z=z).polyline([c + ctx.L(1) * p for p in pts], closed=True).body = True
        else:
            ctx.path(st, z=z).circle(c, ctx.L(d["ra"])).body = True
        cl = Style(stroke="ink", width=th.lw_thin, dash="dashdot", cap="butt")
        if self.pitch_circle:
            ctx.path(cl, z=z + 1e-4, obstacle=False).circle(c, ctx.L(d["r"]))
        if self.base_circle:
            ctx.path(Style(stroke="construction", width=th.lw_thin, dash="dashed", cap="butt"),
                     z=z + 1e-4, obstacle=False).circle(c, ctx.L(d["rb"]))
        if self.hub:
            ctx.path(Style(stroke="ink", width=th.lw_normal, fill=th.slider_fill), z=z + 2e-4) \
                .circle(c, self.hub * ctx.L(d["r"]))
        if self.center_pin:
            sym.pin(ctx, c)
        if self.number is not None:
            inside_number(ctx, self.number, c, 0.75 * ctx.L(d["rf"]))


@register("belt")
class Belt(Element):
    """Belt (or chain) around two or more pulleys, given as (center, radius)
    pairs in model units, in the order the belt goes around them
    (counterclockwise). crossed=True for a crossed belt between two pulleys.
    It is stacked like a link: over the pulleys and links added before it,
    under those added after it (a link pinned to a pulley goes over the
    belt); z sets the level explicitly."""

    def __init__(self, pulleys, crossed=False, width=1.4, color="ink", z=None):
        self.pulleys = [(g.P(c), float(r)) for c, r in pulleys]
        self.crossed, self.width, self.color, self.z = crossed, width, color, z

    def build(self, ctx):
        P = [(ctx.T(c), ctx.L(r)) for c, r in self.pulleys]
        st = Style(stroke=self.color, width=self.width / 0.3515 * 0.5)
        p = ctx.path(st, z=(Z_LINK if self.z is None else self.z) + ctx.next_order())
        if self.crossed:
            (c1, r1), (c2, r2) = P
            t1, t2 = g.tangent_points(c1, r1, c2, r2, "inner", 1)
            s1, s2 = g.tangent_points(c2, r2, c1, r1, "inner", 1)
            p.move(t1).line(t2)
            a0, a1 = g.angle_between(c2, t2), g.angle_between(c2, s1)
            p.arc(c2, r2, a0, a0 - g.ccw_span(a1, a0))
            p.line(s2)
            b0, b1 = g.angle_between(c1, s2), g.angle_between(c1, t1)
            p.arc(c1, r1, b0, b0 + g.ccw_span(b0, b1))
            p.close()
            return
        n = len(P)
        seg = []
        for i in range(n):
            (c1, r1), (c2, r2) = P[i], P[(i + 1) % n]
            seg.append(g.tangent_points(c1, r1, c2, r2, "outer", -1))
        for i in range(n):
            t_in = seg[i - 1][1]          # arrives at pulley i
            t_out = seg[i][0]             # leaves pulley i
            c, r = P[i]
            a0, a1 = g.angle_between(c, t_in), g.angle_between(c, t_out)
            if i == 0:
                p.move(t_in)
            p.arc(c, r, a0, a0 + g.ccw_span(a0, a1))
            p.line(seg[i][1])
        p.close()



@register("screw")
class Screw(Element):
    """Threaded rod from a to b (side view): outline at the major diameter
    and thin thread lines. diameter in mm on paper."""

    def __init__(self, a, b, diameter=3.0, pitch=1.1, fill=None):
        self.a, self.b, self.d, self.pitch, self.fill = g.P(a), g.P(b), diameter, pitch, fill

    def build(self, ctx):
        th = ctx.theme
        a, b = ctx.T(self.a), ctx.T(self.b)
        L = g.dist(a, b)
        u = g.unit(b - a)
        n = g.perp(u)
        ang = g.angle_of(u)
        z = Z_LINK + ctx.next_order()
        sym.rect(ctx.path(Style(stroke="ink", width=th.lw_normal, fill=self.fill or th.link_fill), z=z),
                 (a + b) / 2, L, self.d, ang)
        t = ctx.path(Style(stroke="ink", width=th.lw_thin, cap="butt"), z=z + 1e-4, obstacle=False)
        s = self.pitch * 0.5
        h = self.d / 2
        while s < L - self.pitch * 0.5:
            t.move(a + (s - 0.25 * self.pitch) * u - h * n).line(a + (s + 0.25 * self.pitch) * u + h * n)
            s += self.pitch


@register("motor")
class Motor(Element):
    """Motor symbol (a circle with an M) at p, of radius r mm."""

    def __init__(self, p, r=3.2, letter="M"):
        self.p, self.r, self.letter = g.P(p), r, letter

    def build(self, ctx):
        th = ctx.theme
        c = ctx.T(self.p)
        ctx.path(Style(stroke="ink", width=th.lw_normal, fill="white"), z=Z_SLIDER).circle(c, self.r)
        lab = Label(tex=r"\textsf{" + self.letter + "}", priority=0, z=Z_SLIDER + 0.1)
        lab.candidates = [(c, 0.0)]
        lab.obstacle = False
        ctx.add(lab)


@register("rack")
class Rack(Element):
    """Straight rack with involute (straight flank) teeth. p: a point of the
    pitch line; angle: direction of the pitch line; teeth up (to the left of
    the direction). m: module (model units); n: number of teeth."""

    def __init__(self, p, n, m, alpha=20.0, angle=0.0, depth=None, phase=0.0, fill=None):
        self.p, self.n, self.m, self.alpha, self.angle = g.P(p), int(n), float(m), alpha, angle
        self.depth, self.phase, self.fill = depth, phase, fill

    def build(self, ctx):
        th = ctx.theme
        m = ctx.L(self.m)
        u = g.polar(1.0, self.angle)
        v = g.perp(u)
        p0 = ctx.T(self.p)
        pitch = math.pi * m
        ta = math.tan(math.radians(self.alpha))
        ha, hf = m, 1.25 * m
        depth = ctx.L(self.depth) if self.depth else 2.2 * m
        s0 = ctx.L(self.phase)
        poly = []
        for k in range(self.n):
            c = s0 + k * pitch           # center line of tooth k
            half = pitch / 4             # half thickness on the pitch line
            for x, y in ((c - half - hf * ta, -hf), (c - half + ha * ta, ha),
                         (c + half - ha * ta, ha), (c + half + hf * ta, -hf)):
                poly.append(p0 + x * u + y * v)
        start = p0 + (s0 - pitch / 2) * u - hf * v
        end = p0 + (s0 + (self.n - 0.5) * pitch) * u - hf * v
        outline = [start] + poly + [end, end - (depth - hf) * v, start - (depth - hf) * v]
        ctx.path(Style(stroke="ink", width=th.lw_normal * 0.85, fill=self.fill or th.link_fill),
                 z=Z_LINK + ctx.next_order()).polyline(outline, closed=True)
        ctx.path(Style(stroke="ink", width=th.lw_thin, dash="dashdot", cap="butt"), z=Z_LINK + 1,
                 obstacle=False).move(start + hf * v - 1.5 * u).line(end + hf * v + 1.5 * u)
