"""Links (bars, plates, bent links, discs, free bodies), joints and ground
symbols: revolute joints, fixed pivots, sliders and guides, pins in slots,
bearings and the structural supports of the stanli LaTeX package."""

from __future__ import annotations

import math

import numpy as np

from . import geometry as g
from . import symbols as sym
from .element import Element, register
from .primitives import Z_GROUND, Z_LINK, Z_SLIDER, Label, Path, Style


def _link_style(ctx, fill=None, color=None):
    th = ctx.theme
    if fill == "none":
        return Style(stroke=color or th.link_stroke, width=th.lw_normal, fill=None)
    return Style(stroke=color or th.link_stroke, width=th.lw_normal, fill=fill or th.link_fill)


def _hatch_path(ctx, path, z):
    """Section hatching inside a closed path."""
    pl = path.polylines()
    if pl:
        sym.hatch_polygon(ctx, pl[0][0], z=z + 1e-4)


def _number_label(ctx, n, a, b, side_clear, text=False, side=None):
    """Circled link number (or, with text=True, a plain label such as a
    length) next to the segment a-b (paper mm)."""
    if text:
        lab = Label(tex=n, priority=25)
    else:
        lab = Label(tex=f"${n}$" if not str(n).startswith("$") else str(n), frame="circle",
                    priority=30, font=ctx.theme.font_small)
    u = g.unit(b - a)
    nrm = g.perp(u)

    def cands(w, h):
        out = []
        R = w / 2 if not text else abs(float(np.dot((w / 2, h / 2), np.abs(nrm))))
        for t, pen_t in ((0.5, 0.0), (0.38, 0.4), (0.62, 0.4), (0.27, 0.9), (0.73, 0.9)):
            sides = ((1, 0.0), (-1, 0.05)) if side is None else ((side, 0.0), (-side, 3.0))
            for sgn, pen_s in sides:
                for extra, pen_e in ((0.0, 0.0), (1.2, 1.0)):
                    c = g.lerp(a, b, t) + sgn * (side_clear + 0.7 + R + extra) * nrm
                    out.append((c, pen_t + pen_s + pen_e))
        return out

    lab.candidates = cands
    return ctx.add(lab)


def inside_number(ctx, n, center, reach: float):
    """Circled number inside the body it names, near ``center`` (mm), within
    ``reach`` mm, avoiding pins and other symbols."""
    lab = Label(tex=f"${n}$", frame="circle", priority=30, font=ctx.theme.font_small,
                ignore_owner=True)
    c = g.P(center)
    cands = [(c, 0.0)]
    for k, r in enumerate((0.35, 0.6, 0.85)):
        for i in range(8):
            cands.append((c + g.polar(r * reach, 22.5 + 45 * i), 0.5 + k))
    lab.candidates = cands
    return ctx.add(lab)


# ==========================================================================
# Links
# ==========================================================================

@register("bar")
class Bar(Element):
    """Binary link between joints a and b.

    number: link number, drawn circled next to the bar.
    label: text next to the bar (a length, a name...).
    width: bar width (mm on paper); fill/color override the theme.
    """

    def __init__(self, a, b, number=None, width=None, fill=None, color=None, z=None, label=None,
                 side=None):
        """side: +1 or -1 to prefer the number and label to the left or to
        the right of a->b."""
        self.a, self.b = g.P(a), g.P(b)
        self.number, self.width, self.fill, self.color, self.z = number, width, fill, color, z
        self.label, self.side = label, side

    def link_ends(self):
        return ((self.a, self.b, self.width), (self.b, self.a, self.width))

    def build(self, ctx):
        th = ctx.theme
        a, b = ctx.T(self.a), ctx.T(self.b)
        z = ctx.link_z(self.z, (self.a, self.b)) + ctx.next_order()
        if th.link_style == "lines":
            w = self.width if self.width is not None else th.lw_line_link
            ctx.add(Path(Style(stroke=self.color or th.link_line_color, width=w), z=z).move(a).line(b))
            half = w * 0.3515 / 2
        else:
            w = th.link_width if self.width is None else self.width
            sym.stadium(ctx.path(_link_style(ctx, self.fill, self.color), z=z), a, b, w)
            half = w / 2
        if self.number is not None:
            _number_label(ctx, self.number, a, b, half, side=self.side)
        if self.label is not None:
            _number_label(ctx, self.label, a, b, half, text=True, side=self.side)


@register("plate")
class Plate(Element):
    """Rigid link with three or more joints, drawn as a plate around them
    (the convex hull of the points, with rounded corners)."""

    def __init__(self, points, number=None, fill=None, color=None, radius=None, z=None,
                 number_at=None):
        self.points = [g.P(p) for p in points]
        self.number, self.fill, self.color, self.radius, self.z = number, fill, color, radius, z
        self.number_at = None if number_at is None else g.P(number_at)

    def build(self, ctx):
        th = ctx.theme
        pts = [ctx.T(p) for p in self.points]
        z = ctx.link_z(self.z, self.points) + ctx.next_order()
        if th.link_style == "lines":
            st = Style(stroke=self.color or th.link_line_color, width=th.lw_line_link * 0.75,
                       fill=self.fill or th.link_fill)
            ctx.path(st, z=z).polyline(g.convex_hull(pts), closed=True)
        else:
            r = th.link_width / 2 if self.radius is None else self.radius
            sym.rounded_hull(ctx.path(_link_style(ctx, self.fill, self.color), z=z), pts, r).body = True
        if self.number is not None:
            c = ctx.T(self.number_at) if self.number_at is not None else np.mean(pts, axis=0)
            reach = min(g.dist(c, q) for q in pts)
            inside_number(ctx, self.number, c, 0.8 * reach)


@register("bent")
class BentLink(Element):
    """Link following a polyline (L-shaped or curved arms)."""

    def __init__(self, points, number=None, fill=None, color=None, width=None, z=None):
        self.points = [g.P(p) for p in points]
        self.number, self.fill, self.color, self.width, self.z = number, fill, color, width, z

    def link_ends(self):
        p = self.points
        return ((p[0], p[1], self.width), (p[-1], p[-2], self.width))

    def build(self, ctx):
        th = ctx.theme
        pts = [ctx.T(p) for p in self.points]
        z = ctx.link_z(self.z, (self.points[0], self.points[-1])) + ctx.next_order()
        if th.link_style == "lines":
            ctx.add(Path(Style(stroke=self.color or th.link_line_color, width=th.lw_line_link),
                         z=z).polyline(pts))
            half = th.lw_line_link * 0.3515 / 2
        else:
            w = th.link_width if self.width is None else self.width
            wpt = w / 0.3515
            # outline: a wide dark stroke under a narrower light one
            ctx.add(Path(Style(stroke=self.color or th.link_stroke, width=wpt + 2 * th.lw_normal),
                         z=z).polyline(pts))
            ctx.add(Path(Style(stroke=self.fill or th.link_fill, width=wpt), z=z + 1e-4,
                         obstacle=False).polyline(pts))
            half = w / 2
        if self.number is not None:
            i = max(range(len(pts) - 1), key=lambda k: g.dist(pts[k], pts[k + 1]))
            _number_label(ctx, self.number, pts[i], pts[i + 1], half)


def _on_segment(q, a, b, tol=1e-6) -> bool:
    """True if q lies on the segment ab (model units)."""
    d = b - a
    t = float(np.dot(q - a, d) / max(np.dot(d, d), 1e-30))
    return 0.0 <= t <= 1.0 and g.dist(q, a + t * d) <= tol * (1.0 + g.dist(a, b))


@register("slotted_bar")
class SlottedBar(Element):
    """Bar with a slot along its axis, from fraction t0 to t1 of its length,
    for a pin that slides in it (pin-in-slot joint)."""

    def __init__(self, a, b, slot=(0.15, 0.85), number=None, width=None, fill=None, z=None):
        self.a, self.b = g.P(a), g.P(b)
        self.slot, self.number, self.width, self.fill, self.z = slot, number, width, fill, z

    def build(self, ctx):
        th = ctx.theme
        a, b = ctx.T(self.a), ctx.T(self.b)
        # over a slider pinned to it or whose pin runs in the slot (the pin
        # must show inside the slot)
        s0, s1 = g.lerp(self.a, self.b, self.slot[0]), g.lerp(self.a, self.b, self.slot[1])
        in_slot = [q for q in ctx.pinned if _on_segment(q, s0, s1)]
        z = ctx.link_z(self.z, (self.a, self.b, *in_slot)) + ctx.next_order()
        w = self.width if self.width is not None else max(th.link_width * 1.55, 2 * th.pin_radius + 2.2)
        sym.stadium(ctx.path(_link_style(ctx, self.fill), z=z), a, b, w)
        sw = 2 * th.pin_radius + 0.45
        s0, s1 = g.lerp(a, b, self.slot[0]), g.lerp(a, b, self.slot[1])
        sym.stadium(ctx.path(Style(stroke="ink", width=th.lw_normal, fill="white"), z=z + 1e-4,
                             obstacle=False), s0, s1, sw)
        if self.number is not None:
            _number_label(ctx, self.number, a, b, w / 2)


@register("slot")
class Slot(Element):
    """Slot (a rounded hole) from a to b cut in a body drawn before it, for
    a pin that slides inside. width: mm on paper (default: fits a pin)."""

    def __init__(self, a, b, width=None, z=None):
        self.a, self.b, self.width, self.z = g.P(a), g.P(b), width, z

    def build(self, ctx):
        th = ctx.theme
        w = self.width if self.width is not None else 2 * th.pin_radius + 0.45
        z = (Z_LINK + 5 if self.z is None else self.z) + ctx.next_order()
        sym.stadium(ctx.path(Style(stroke="ink", width=th.lw_normal, fill="white"), z=z,
                             obstacle=False), ctx.T(self.a), ctx.T(self.b), w)


@register("disc")
class Disc(Element):
    """Disc or wheel of radius r (model units)."""

    def __init__(self, center, r, number=None, fill=None, color=None, center_pin=False, z=None,
                 hole=None):
        self.c, self.r = g.P(center), float(r)
        self.number, self.fill, self.color, self.center_pin, self.z = number, fill, color, center_pin, z
        self.hole = hole

    def build(self, ctx):
        th = ctx.theme
        c, r = ctx.T(self.c), ctx.L(self.r)
        z = (Z_LINK if self.z is None else self.z) + ctx.next_order()
        ctx.path(_link_style(ctx, self.fill, self.color), z=z).circle(c, r).body = True
        if self.hole:
            ctx.path(Style(stroke="ink", width=th.lw_normal, fill="white"), z=z + 1e-4).circle(
                c, ctx.L(self.hole))
        if self.center_pin:
            sym.pin(ctx, c)
        if self.number is not None:
            inside_number(ctx, self.number, c, 0.7 * r)


@register("wheel")
class Wheel(Element):
    """Wheel with a tire (a dark ring), a rim and a hub with its axle: r is
    the outer radius (model units)."""

    def __init__(self, center, r, tire=0.22, number=None, center_pin=True, z=None):
        self.c, self.r, self.tire, self.number, self.center_pin, self.z = g.P(center), float(r), tire, number, center_pin, z

    def build(self, ctx):
        th = ctx.theme
        c, r = ctx.T(self.c), ctx.L(self.r)
        z = (Z_LINK if self.z is None else self.z) + ctx.next_order()
        ctx.path(Style(stroke="ink", width=th.lw_normal, fill="ink!75"), z=z).circle(c, r).body = True
        ctx.path(Style(stroke="ink", width=th.lw_normal, fill=th.link_fill), z=z + 1e-4).circle(
            c, r * (1 - self.tire))
        ctx.path(Style(stroke="ink", width=th.lw_normal * 0.8, fill=th.slider_fill), z=z + 2e-4).circle(
            c, 0.32 * r)
        if self.center_pin:
            sym.pin(ctx, c)
        if self.number is not None:
            inside_number(ctx, self.number, c, 0.55 * r)


@register("body")
class Body(Element):
    """Free closed shape through points (smooth by default): cams, curved
    links, frames..."""

    def __init__(self, points, smooth=True, fill=None, color=None, number=None, z=None,
                 tension=0.5, number_at=None, hatch=False):
        self.hatch = hatch
        self.points = [g.P(p) for p in points]
        self.smooth, self.fill, self.color, self.number, self.z = smooth, fill, color, number, z
        self.tension = tension
        self.number_at = None if number_at is None else g.P(number_at)

    def build(self, ctx):
        pts = [ctx.T(p) for p in self.points]
        z = (Z_LINK if self.z is None else self.z) + ctx.next_order()
        p = ctx.path(_link_style(ctx, self.fill, self.color), z=z)
        p.body = True
        if self.smooth:
            sym.smooth_closed(p, pts, self.tension)
        else:
            p.polyline(pts, closed=True)
        if self.hatch:
            _hatch_path(ctx, p, z)
        if self.number is not None:
            c = ctx.T(self.number_at) if self.number_at is not None else np.mean(pts, axis=0)
            inside_number(ctx, self.number, c, 0.6 * min(g.dist(c, q) for q in pts))


@register("block")
class Block(Element):
    """Rectangular body given in model units (a cart, a frame, a mass...)."""

    def __init__(self, center, length, height, angle=0.0, fill=None, color=None, corner=0.0,
                 number=None, z=None, hatch=False):
        """fill="none" leaves it empty (a housing); hatch=True adds section
        hatching."""
        self.hatch = hatch
        self.c = g.P(center)
        self.length, self.height, self.angle = float(length), float(height), float(angle)
        self.fill, self.color, self.corner, self.number, self.z = fill, color, corner, number, z

    def build(self, ctx):
        z = (Z_LINK if self.z is None else self.z) + ctx.next_order()
        c = ctx.T(self.c)
        p = sym.rect(ctx.path(_link_style(ctx, self.fill, self.color), z=z), c, ctx.L(self.length),
                     ctx.L(self.height), self.angle, self.corner)
        p.body = True
        if self.hatch:
            _hatch_path(ctx, p, z)
        if self.number is not None:
            inside_number(ctx, self.number, c, 0.4 * min(ctx.L(self.length), ctx.L(self.height)))


# ==========================================================================
# Joints
# ==========================================================================

@register("pin")
class Pin(Element):
    """Revolute joint (pin) at p. label: LaTeX text placed automatically;
    label_dir: preferred direction of the label (degrees)."""

    def __init__(self, p, label=None, label_dir=None, radius=None):
        self.p, self.label, self.label_dir, self.radius = g.P(p), label, label_dir, radius

    def build(self, ctx):
        c = ctx.T(self.p)
        sym.pin(ctx, c, self.radius)
        if self.label:
            r = ctx.theme.pin_radius if self.radius is None else self.radius
            ctx.point_label(self.label, c, clearance=r, prefer=self.label_dir)


@register("pivot")
class Pivot(Element):
    """Revolute joint to the ground (fixed pivot).

    angle rotates the symbol counterclockwise: 0 stands on the ground below,
    180 hangs from a ceiling, 90 is fixed to a wall on the right, -90 to a
    wall on the left. style: "triangle", "pedestal" or "stem" (default from
    the theme). ground=False omits the hatched ground line.
    """

    def __init__(self, p, label=None, angle=0.0, style=None, label_dir=None, ground=True,
                 ground_width=None, front=False):
        """front=True draws the symbol over the links (for a pulley or a
        disc pivoted at its center)."""
        self.front = front
        self.p, self.label, self.angle, self.style = g.P(p), label, float(angle), style
        self.label_dir, self.ground, self.ground_width = label_dir, ground, ground_width

    def build(self, ctx):
        th = ctx.theme
        c = ctx.T(self.p)
        style = self.style or th.support_style
        down = g.polar(1.0, self.angle - 90)
        along = g.polar(1.0, self.angle)
        h, w = th.support_height, th.support_width
        base = c + h * down
        st = Style(stroke="ink", width=th.lw_normal, fill=th.support_fill)
        zs = Z_SLIDER - 1 if self.front else Z_GROUND + 1
        if style == "triangle":
            ctx.path(st, z=zs).polyline(
                [c, base - w / 2 * along, base + w / 2 * along], closed=True)
        elif style == "pedestal":
            R = 0.42 * w
            p = ctx.path(st, z=zs)
            p.move(base - R * along).line(c - R * along)
            p.arc(c, R, self.angle + 180, self.angle)
            p.line(base + R * along).close()
        elif style == "stem":
            ctx.path(Style(stroke="ink", width=th.lw_thick), z=zs).move(c).line(base)
        else:
            raise ValueError(f"unknown pivot style {style!r}")
        if self.ground:
            gw = self.ground_width if self.ground_width is not None else th.ground_width
            sym.hatching(ctx, base - gw / 2 * along, base + gw / 2 * along, side=-1,
                         z=zs - 0.5 if self.front else Z_GROUND)
        sym.pin(ctx, c)
        if self.label:
            ctx.point_label(self.label, c, clearance=th.pin_radius, prefer=self.label_dir)


@register("ground")
class Ground(Element):
    """Hatched ground line from a to b (model units). side=-1 hatches to the
    right of a->b (below, for a line drawn left to right)."""

    def __init__(self, a, b, side=-1, depth=None, line=True):
        self.a, self.b, self.side, self.depth, self.line = g.P(a), g.P(b), side, depth, line

    def build(self, ctx):
        sym.hatching(ctx, ctx.T(self.a), ctx.T(self.b), side=self.side, depth=self.depth,
                     line=self.line)


@register("slider")
class Slider(Element):
    """Prismatic joint: a block centered at p that slides along `angle`.

    guide: "ground" (block on a hatched surface), "rails" (between two
    hatched rails), "rod" (around a fixed rod) or None (block on a moving
    link, a collar). extent: guide length before and after p, in model
    units (default: three block lengths in total). side: -1 puts the ground
    to the right of the sliding direction (below, for angle 0), +1 to the
    left. pin: draws a revolute joint at the center of the block; links
    that end there are drawn over the block, ending at the pin, so that
    they are not mistaken for links fixed to it. pin=False: a rigid
    joint; the links that end at the center stop at the edge of the block,
    with a weld bead on each side (only one if the other would fall off
    the block).
    balls: the block rolls on balls (a linear bearing) on "one" side (the
    ground side), on "both" sides, or False; by default (None) as set by
    the theme (slider_balls): under the block on a ground guide, on both
    sides otherwise.
    """

    def __init__(self, p, angle=0.0, guide="ground", extent=None, side=-1, pin=True, label=None,
                 label_dir=None, size=None, number=None, balls=None, number_at=None):
        """number_at: point (model units) for the link number, if the
        automatic position is not good."""
        self.number_at = None if number_at is None else g.P(number_at)
        self.p, self.angle, self.guide, self.extent, self.side = g.P(p), float(angle), guide, extent, side
        self.pin, self.label, self.label_dir, self.size, self.number = pin, label, label_dir, size, number
        self.balls = balls

    def pinned_points(self):
        return (self.p,) if self.pin else ()

    def _welds(self, ctx, c, L, H, u, z):
        """Weld beads where the links that end at the center (a rigid
        joint) leave the block (L x H, paper mm, along u)."""
        th = ctx.theme
        v = g.perp(u)
        half = np.array([L / 2, H / 2])
        k = th.weld_size
        for end, nxt, width in ctx.link_ends:
            if g.dist(end, self.p) > 1e-6 * (1.0 + float(np.hypot(*self.p))):
                continue
            d = g.unit(ctx.T(nxt) - ctx.T(end))
            if width is None:
                width = th.lw_line_link * 0.3515 if th.link_style == "lines" else th.link_width
            nd = g.perp(d)
            for e in (1, -1):
                # where this edge of the link leaves the block (local coords)
                s0 = e * width / 2 * nd
                p = np.array([np.dot(s0, u), np.dot(s0, v)])
                dd = np.array([np.dot(d, u), np.dot(d, v)])
                ts = [((np.sign(dd[i]) * half[i] - p[i]) / dd[i], i) for i in (0, 1) if abs(dd[i]) > 1e-9]
                t, i = min(ts)
                q = p + t * dd
                j = 1 - i                       # the face runs along axis j
                f = np.zeros(2)
                f[j] = 1.0 if np.dot([u, v][j], e * nd) > 0 else -1.0
                if abs(q[j] + k * f[j]) > half[j] - 0.1:
                    continue                    # it would fall off the block
                Q = c + q[0] * u + q[1] * v
                F = f[0] * u + f[1] * v
                ctx.path(Style(stroke="ink", width=th.lw_thin, fill="ink"), z=z).polyline(
                    [Q, Q + k * F, Q + k * d], closed=True)

    def _ball_sides(self, th):
        b = self.balls
        if b is None:
            if not th.slider_balls:
                return ()
            b = "one" if self.guide == "ground" else "both"
        if b is False or b == "none":
            return ()
        if b is True or b == "both":
            return (1, -1) if self.guide != "ground" else (1,)
        if b == "one":
            return (1,)
        raise ValueError(f"unknown balls option {b!r}")

    def build(self, ctx):
        th = ctx.theme
        c = ctx.T(self.p)
        L, H = self.size or th.slider_size
        u = g.polar(1.0, self.angle)
        n = g.perp(u) * (1 if self.side > 0 else -1)   # towards the ground
        sgn = 1 if self.side > 0 else -1
        if self.extent is None:
            e0 = e1 = 1.5 * L
        else:
            e0, e1 = ctx.L(self.extent[0]), ctx.L(self.extent[1])
        sides = self._ball_sides(th)            # +1: ground side, -1: the other one
        db = th.ball_diameter
        xs = (-L / 3, 0.0, L / 3)              # three balls per side
        z = Z_SLIDER + ctx.next_order()
        st = Style(stroke="ink", width=th.lw_normal, fill=th.slider_fill)
        ball_st = Style(stroke="ink", width=th.lw_normal * 0.8, fill="white")
        through = self.guide in ("rod", None)    # a rod or a link passes through
        if through:
            if self.guide == "rod":
                w = max(1.1, 0.32 * H)
            elif th.link_style == "lines":
                w = th.lw_line_link * 0.3515
            else:
                w = th.link_width
            bore = w + (2 * db if sides else 0.0)
            Hb = max(H, bore + 1.4) if sides else H
            if sides and self.size is None:
                L = max(L, 1.35 * Hb)   # an elongated sleeve, not a square
                xs = (-L / 3, 0.0, L / 3)
            sym.rect(ctx.path(st, z=z), c, L, Hb, self.angle)
            if sides:
                # bore with the rod (or link) inside and the balls around it
                sym.rect(ctx.path(Style(stroke="ink", width=th.lw_thin, fill="white"), z=z + 1e-4,
                                  obstacle=False), c, L, bore, self.angle)
                if self.guide == "rod":
                    rod_st = Style(stroke="ink", width=th.lw_normal, fill=th.support_fill)
                elif th.link_style == "lines":
                    rod_st = Style(stroke=None, fill=th.link_line_color)
                else:
                    rod_st = Style(stroke="ink", width=th.lw_normal, fill=th.link_fill)
                sym.rect(ctx.path(rod_st, z=z + 2e-4, obstacle=False), c, L, w, self.angle)
                for s_ in sides:
                    for x in xs:
                        ctx.path(ball_st, z=z + 3e-4).circle(c + x * u + s_ * (w / 2 + db / 2) * n, db / 2)
            H_eff = Hb
        else:
            sym.rect(ctx.path(st, z=z), c, L, H, self.angle)
            for s_ in sides:
                for x in xs:
                    ctx.path(ball_st, z=z + 3e-4).circle(c + x * u + s_ * (H / 2 + db / 2) * n, db / 2)
            H_eff = H + 2 * db * len(sides)
        off = {s_: H / 2 + (db if s_ in sides and not through else 0.0) for s_ in (1, -1)}
        if self.guide == "ground":
            sym.hatching(ctx, c + off[1] * n - e0 * u, c + off[1] * n + e1 * u, side=sgn)
        elif self.guide == "rails":
            for s_ in (1, -1):
                sym.hatching(ctx, c + s_ * off[s_] * n - e0 * u, c + s_ * off[s_] * n + e1 * u,
                             side=s_ * sgn)
        elif self.guide == "rod":
            rw = max(1.1, 0.32 * H)
            a, b = c - e0 * u, c + e1 * u
            sym.rect(ctx.path(Style(stroke="ink", width=th.lw_normal, fill=th.support_fill),
                              z=Z_GROUND + 2), (a + b) / 2, e0 + e1, rw, self.angle)
            for q, s_ in ((a, -1), (b, 1)):
                sym.hatching(ctx, q - 1.8 * n, q + 1.8 * n, side=-s_, depth=1.4)
        elif self.guide is not None:
            raise ValueError(f"unknown guide {self.guide!r}")
        if self.pin:
            sym.pin(ctx, c)
        else:
            self._welds(ctx, c, L, Hb if through else H, u, z + 4e-4)
        if self.label:
            ctx.point_label(self.label, c, clearance=0.5 * math.hypot(L, H_eff) - 0.6,
                            prefer=self.label_dir)
        if self.number is not None:
            lab = Label(tex=f"${self.number}$", frame="circle", priority=30, font=th.font_small)
            o = H_eff / 2 + 2.6
            if self.number_at is not None:
                lab.candidates = [(ctx.T(self.number_at), 0.0)]
            else:
                lab.candidates = [(c + s_ * (o + k) * n + t * L * u, p_ + abs(t) + 0.8 * k)
                                  for s_, p_ in ((-1, 0.0), (1, 0.2))
                                  for t in (0.0, 0.5, -0.5, 1.0, -1.0) for k in (0.0, 2.0, 4.0)]
            ctx.add(lab)


@register("bearing")
class Bearing(Element):
    """Shaft bearing (side view of a shaft along `angle` through p).

    kind: "ball" (rolling bearing: blocks with three balls), "plain"
    (sliding bearing) or "cross" (generic bearing, blocks with a cross).
    shaft: shaft diameter (mm on paper). ground: hatched housing outside.
    axis: also draws the shaft through the bearing and slightly beyond it,
    so that the shaft never seems to stop short of its bearing.
    """

    def __init__(self, p, angle=0.0, kind="ball", shaft=1.6, ground=True, axis=True):
        self.p, self.angle, self.kind, self.shaft, self.ground = g.P(p), float(angle), kind, shaft, ground
        self.axis = axis

    def build(self, ctx):
        th = ctx.theme
        c = ctx.T(self.p)
        u = g.polar(1.0, self.angle)
        n = g.perp(u)
        bl, bh = (3.6 if self.kind == "ball" else 3.0), 2.4
        if self.axis:
            ext = bl / 2 + 1.6
            if th.train_style == "line" or self.shaft < 1.0:
                ctx.path(Style(stroke="ink", width=th.lw_gear * 0.7, cap="butt"), z=Z_LINK - 1) \
                    .move(c - ext * u).line(c + ext * u)
            else:
                sym.rect(ctx.path(Style(stroke="ink", width=th.lw_normal, fill=th.link_fill),
                                  z=Z_LINK - 1), c, 2 * ext, self.shaft, self.angle)
        for sgn in (1, -1):
            bc = c + sgn * (self.shaft / 2 + bh / 2) * n
            st = Style(stroke="ink", width=th.lw_normal,
                       fill=("white" if self.kind != "plain" else th.support_fill))
            sym.rect(ctx.path(st, z=Z_SLIDER), bc, bl, bh, self.angle)
            if self.kind == "ball":
                for x in (-1.1, 0.0, 1.1):
                    ctx.path(Style(stroke="ink", width=th.lw_normal * 0.7, fill="white"),
                             z=Z_SLIDER + 0.01).circle(bc + x * u, 0.42)
            elif self.kind == "cross":
                k = ctx.path(Style(stroke="ink", width=th.lw_thin * 1.4), z=Z_SLIDER + 0.01)
                k.move(bc - bl / 2 * u - bh / 2 * n).line(bc + bl / 2 * u + bh / 2 * n)
                k.move(bc - bl / 2 * u + bh / 2 * n).line(bc + bl / 2 * u - bh / 2 * n)
            if self.ground:
                o = c + sgn * (self.shaft / 2 + bh) * n
                a, b = o - (bl / 2 + 1.0) * u, o + (bl / 2 + 1.0) * u
                sym.hatching(ctx, a, b, side=1 if sgn > 0 else -1)


@register("support")
class Support(Element):
    """Structural supports with the look of the stanli LaTeX package.

    kind: "pin" (fixed hinge), "roller" (sliding hinge), "roller2",
    "roller3" (with two or three rollers), "fixed" (clamp), "slider_fixed"
    (clamp free to slide). angle rotates the symbol counterclockwise.
    """

    def __init__(self, p, kind="pin", angle=0.0, label=None, label_dir=None, ground=True):
        self.p, self.kind, self.angle, self.label, self.label_dir = g.P(p), kind, float(angle), label, label_dir
        self.ground = ground

    def build(self, ctx):
        th = ctx.theme
        c = ctx.T(self.p)
        down = g.polar(1.0, self.angle - 90)
        along = g.polar(1.0, self.angle)
        h, w = th.support_height, th.support_width
        gw = th.ground_width
        st = Style(stroke="ink", width=th.lw_normal, fill=th.support_fill)
        z = Z_GROUND + 1
        k = self.kind
        if k in ("pin", "roller", "roller2", "roller3"):
            gap = 0.0 if k == "pin" else 1.0
            base = c + (h - gap) * down if k != "pin" else c + h * down
            ctx.path(st, z=z).polyline([c, base - w / 2 * along, base + w / 2 * along], closed=True)
            ground_at = c + h * down
            if k == "roller":
                ctx.path(Style(stroke="ink", width=th.lw_thick, cap="butt"), z=z) \
                    .move(base - 0.6 * gw * along).line(base + 0.6 * gw * along)
                ground_at = c + (h + 1.0) * down
            elif k in ("roller2", "roller3"):
                rr = 0.5
                xs = (-w / 5, w / 5) if k == "roller2" else (-w / 4, 0.0, w / 4)
                for x in xs:
                    ctx.path(Style(stroke="ink", width=th.lw_normal, fill="white"), z=z + 0.1) \
                        .circle(base + x * along + rr * down, rr)
                ground_at = base + 2 * rr * down
            if self.ground:
                sym.hatching(ctx, ground_at - gw / 2 * along, ground_at + gw / 2 * along, side=-1)
            sym.pin(ctx, c)
        elif k == "fixed":
            sym.hatching(ctx, c - gw / 2 * along, c + gw / 2 * along, side=-1)
        elif k == "slider_fixed":
            ctx.path(Style(stroke="ink", width=th.lw_thick, cap="butt"), z=z) \
                .move(c - gw / 2 * along).line(c + gw / 2 * along)
            q = c + 1.0 * down
            sym.hatching(ctx, q - gw / 2 * along, q + gw / 2 * along, side=-1)
        else:
            raise ValueError(f"unknown support kind {k!r}")
        if self.label:
            ctx.point_label(self.label, c, clearance=th.pin_radius, prefer=self.label_dir)

