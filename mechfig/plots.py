"""Function graphs drawn with the look of the mechanism figures: axes with
arrows, ticks and labels, curves, and marks (cam displacement diagrams,
torque curves, responses in time...)."""

from __future__ import annotations

import math

import numpy as np

from . import geometry as g
from . import symbols as sym
from .annotations import Line
from .element import Element, register
from .primitives import Z_ANNOTATION, Z_CONSTRUCTION, Z_TRACE, Label, Style, arrow_head


def _fmt(v: float) -> str:
    """Default tick label: integers without decimals, a decimal comma."""
    if abs(v - round(v)) < 1e-9:
        return f"${int(round(v))}$"
    return "$" + f"{v:g}".replace(".", "{,}") + "$"


@register("graph")
class Graph(Element):
    """Graph of functions: the data box ``xlim`` x ``ylim`` is drawn in the
    rectangle of model size ``size`` (width, height) whose lower-left
    corner is ``origin``. Add curves and marks with the methods ``plot``,
    ``vline``, ``hline``, ``mark``, ``text`` and ``interval`` (each returns
    the graph); ``to_model(x, y)`` gives the model point of a data point,
    to draw other elements on the graph.

    The horizontal axis is drawn at ``y = x_axis_at`` (clamped to ylim)
    and the vertical one at the left side of the box; both end in an
    arrow (``arrows``) with its label. xticks, yticks: tick positions
    (data units), labeled with xticklabels / yticklabels (LaTeX strings;
    by default the values). grid: thin lines at the ticks. frame: draws
    the box instead of the two axes.
    """

    def __init__(self, origin, size, xlim, ylim, xlabel=None, ylabel=None, xticks=(), yticks=(),
                 xticklabels=None, yticklabels=None, x_axis_at=0.0, arrows=True, grid=False,
                 frame=False, overhang=3.0):
        self.o = g.P(origin)
        self.w, self.h = float(size[0]), float(size[1])
        self.xlim, self.ylim = (float(xlim[0]), float(xlim[1])), (float(ylim[0]), float(ylim[1]))
        self.xlabel, self.ylabel = xlabel, ylabel
        self.xticks, self.yticks = list(xticks), list(yticks)
        self.xticklabels = list(xticklabels) if xticklabels is not None else None
        self.yticklabels = list(yticklabels) if yticklabels is not None else None
        self.x_axis_at, self.arrows, self.grid, self.frame = x_axis_at, arrows, grid, frame
        self.overhang = overhang
        self.items: list = []

    # ------------------------------------------------------------ mapping
    def to_model(self, x, y):
        """Model point of the data point (x, y)."""
        (x0, x1), (y0, y1) = self.xlim, self.ylim
        return self.o + np.array([(x - x0) / (x1 - x0) * self.w, (y - y0) / (y1 - y0) * self.h])

    def _axis_y(self) -> float:
        return min(max(self.x_axis_at, self.ylim[0]), self.ylim[1])

    # ------------------------------------------------------------- content
    def plot(self, x, y, color="path", style="normal", width=None, label=None, label_at=None,
             label_dir=None):
        """Curve through the data points (x, y). NaN values split the curve
        (to draw jumps). style: "normal", "thick", "thin", "dashed",
        "dotted". label: LaTeX text next to the point of index (or x value
        if a float) label_at, by default the last point."""
        self.items.append(("plot", np.asarray(x, float), np.asarray(y, float), color, style, width,
                           label, label_at, label_dir))
        return self

    def vline(self, x, style="construction", y=None, label=None, label_dir=270.0, color=None):
        """Vertical line at x, over the whole box or between y = (y0, y1)."""
        self.items.append(("vline", float(x), y, style, label, label_dir, color))
        return self

    def hline(self, y, style="construction", x=None, label=None, label_dir=180.0, color=None):
        """Horizontal line at y, over the whole box or between x = (x0, x1)."""
        self.items.append(("hline", float(y), x, style, label, label_dir, color))
        return self

    def mark(self, x, y, label=None, kind="dot", label_dir=None, color="ink"):
        """Marked data point, with an optional label placed automatically."""
        self.items.append(("mark", float(x), float(y), label, kind, label_dir, color))
        return self

    def text(self, x, y, tex, color="ink", small=False, anchor="center"):
        """LaTeX text at the data point (x, y)."""
        self.items.append(("text", float(x), float(y), tex, color, small, anchor))
        return self

    def interval(self, x0, x1, label, y=None, offset=4.0, color="dimension"):
        """Interval [x0, x1] marked with a dimension line ``offset`` mm under
        the horizontal axis (or at data height y), labeled (a cam segment
        and its angle, for instance)."""
        self.items.append(("interval", float(x0), float(x1), label, y, offset, color))
        return self

    # ----------------------------------------------------------- drawing
    def build(self, ctx):
        th = ctx.theme
        T = lambda x, y: ctx.T(self.to_model(x, y))   # noqa: E731
        (x0, x1), (y0, y1) = self.xlim, self.ylim
        ya = self._axis_y()
        small = th.font_small
        tick = 1.1
        axis_st = Style(stroke="ink", width=th.lw_normal)
        thin = Style(stroke="construction", width=th.lw_thin * 0.8)

        if self.grid:
            for xt in self.xticks:
                ctx.path(thin, z=Z_CONSTRUCTION - 1, obstacle=False).move(T(xt, y0)).line(T(xt, y1))
            for yt in self.yticks:
                ctx.path(thin, z=Z_CONSTRUCTION - 1, obstacle=False).move(T(x0, yt)).line(T(x1, yt))

        if self.frame:
            ctx.path(axis_st, z=Z_ANNOTATION - 1).polyline(
                [T(x0, y0), T(x1, y0), T(x1, y1), T(x0, y1)], closed=True)
            xa_a, xa_b = T(x0, y0), T(x1, y0)
            ya_a, ya_b = T(x0, y0), T(x0, y1)
        else:
            xa_a, xa_b = T(x0, ya), T(x1, ya)
            ya_a, ya_b = T(x0, y0), T(x0, y1)
            oh = self.overhang if self.arrows else 0.0
            for a, b in ((xa_a, xa_b), (ya_a, ya_b)):
                u = g.unit(b - a)
                if self.arrows:
                    sym.arrow(ctx, a, b + oh * u, "ink", width=th.lw_normal, head_length=1.9,
                              head_width=1.2, z=Z_ANNOTATION - 1)
                else:
                    ctx.path(axis_st, z=Z_ANNOTATION - 1).move(a).line(b)
        # axis labels, at the arrow tips
        if self.xlabel:
            tip = xa_b + np.array([self.overhang + 0.6, 0.0])
            ctx.add(Label(tex=self.xlabel, priority=6, candidates=lambda w, h, t=tip: [
                (t + np.array([w / 2, 0.0]), 0.0), (t + np.array([0.0, -h / 2 - 0.8]), 1.0)]))
        if self.ylabel:
            tip = ya_b + np.array([0.0, self.overhang + 0.6])
            ctx.add(Label(tex=self.ylabel, priority=6, candidates=lambda w, h, t=tip: [
                (t + np.array([0.0, h / 2]), 0.0), (t + np.array([-w / 2 - 0.8, 0.0]), 1.0)]))
        # ticks and tick labels
        xl = self.xticklabels or [_fmt(v) for v in self.xticks]
        for xt, lab in zip(self.xticks, xl):
            p = T(xt, ya if not self.frame else y0)
            ctx.path(axis_st, z=Z_ANNOTATION - 1, obstacle=False).move(p + (0, tick / 2)).line(p - (0, tick / 2))
            if lab:
                ctx.add(Label(tex=lab, font=small, priority=7, candidates=lambda w, h, q=p: [
                    (q + np.array([0.0, -tick / 2 - 0.5 - h / 2]), 0.0)]))
        yl = self.yticklabels or [_fmt(v) for v in self.yticks]
        for yt, lab in zip(self.yticks, yl):
            p = T(x0, yt)
            ctx.path(axis_st, z=Z_ANNOTATION - 1, obstacle=False).move(p + (tick / 2, 0)).line(p - (tick / 2, 0))
            if lab:
                ctx.add(Label(tex=lab, font=small, priority=7, candidates=lambda w, h, q=p: [
                    (q + np.array([-tick / 2 - 0.5 - w / 2, 0.0]), 0.0)]))

        for it in self.items:
            kind = it[0]
            if kind == "plot":
                _, x, y, color, style, width, label, label_at, label_dir = it
                st = _curve_style(th, style, color, width)
                ok = np.isfinite(x) & np.isfinite(y)
                runs, cur = [], []
                for k in range(len(x)):
                    if ok[k]:
                        cur.append(T(x[k], y[k]))
                    elif cur:
                        runs.append(cur)
                        cur = []
                if cur:
                    runs.append(cur)
                for r in runs:
                    if len(r) >= 2:
                        ctx.path(st, z=Z_TRACE, obstacle=True).polyline(r)
                if label:
                    if label_at is None:
                        k = int(np.flatnonzero(ok)[-1])
                    elif isinstance(label_at, float):
                        k = int(np.argmin(np.abs(np.where(ok, x, np.inf) - label_at)))
                    else:
                        k = int(label_at)
                    ctx.point_label(label, T(x[k], y[k]), prefer=label_dir, color=st.stroke,
                                    gap=0.6)
            elif kind == "vline":
                _, xv, yr, style, label, label_dir, color = it
                ya_, yb_ = yr if yr is not None else (y0, y1)
                a, b = T(xv, ya_), T(xv, yb_)
                _line(ctx, th, a, b, style, color)
                if label:
                    ctx.point_label(label, a if label_dir and 180 < label_dir % 360 < 360 else b,
                                    prefer=label_dir, color=color or "ink", gap=0.5)
            elif kind == "hline":
                _, yv, xr, style, label, label_dir, color = it
                xa_, xb_ = xr if xr is not None else (x0, x1)
                a, b = T(xa_, yv), T(xb_, yv)
                _line(ctx, th, a, b, style, color)
                if label:
                    ctx.point_label(label, a if label_dir and 90 < label_dir % 360 < 270 else b,
                                    prefer=label_dir, color=color or "ink", gap=0.5)
            elif kind == "mark":
                _, xm, ym, label, mk, label_dir, color = it
                c = T(xm, ym)
                if mk == "open":
                    ctx.path(Style(stroke=color, width=th.lw_normal, fill="white"), z=Z_ANNOTATION).circle(c, 0.75)
                else:
                    ctx.path(Style(stroke=None, fill=color), z=Z_ANNOTATION).circle(c, 0.65)
                if label:
                    ctx.point_label(label, c, clearance=0.7, prefer=label_dir, color=color)
            elif kind == "text":
                _, xt, yt, tex, color, sm, anchor = it
                c = T(xt, yt)
                ax, ay = {"center": (0, 0), "west": (1, 0), "east": (-1, 0), "north": (0, -1),
                          "south": (0, 1)}[anchor]
                ctx.add(Label(tex=tex, color=color, font=small if sm else "", priority=5,
                              candidates=lambda w, h, q=c, ax=ax, ay=ay: [
                                  (q + np.array([ax * w / 2, ay * h / 2]), 0.0)]))
            elif kind == "interval":
                _, xa, xb, label, yv, off, color = it
                if yv is None:
                    a, b = T(xa, ya), T(xb, ya)
                    a, b = a - (0, off), b - (0, off)
                else:
                    a, b = T(xa, yv), T(xb, yv)
                st = Style(stroke=color, width=th.lw_thin)
                ctx.path(st, z=Z_ANNOTATION, obstacle=False).move(a).line(b)
                d = g.angle_of(b - a)
                for p, ang in ((a, d + 180.0), (b, d)):
                    ctx.add(arrow_head(p, ang, th.dim_arrow_length, th.dim_arrow_width, color,
                                       z=Z_ANNOTATION + 0.01))
                if label:
                    m = 0.5 * (a + b)
                    ctx.add(Label(tex=label, color=color, font=small, priority=6,
                                  candidates=lambda w, h, q=m: [(q + np.array([0.0, -h / 2 - 0.6]), 0.0)]))


def _curve_style(th, style, color, width):
    w = {"normal": th.lw_thick, "thick": th.lw_thick * 1.4, "thin": th.lw_normal,
         "dashed": th.lw_thick, "dotted": th.lw_thick}.get(style, th.lw_thick)
    dash = {"dashed": "dashed", "dotted": "dotted"}.get(style)
    return Style(stroke=color, width=width or w, dash=dash, cap="butt" if dash else "round")


def _line(ctx, th, a, b, style, color):
    s = Line.STYLES[style]
    st = Style(stroke=color or s["stroke"], width=getattr(th, s["w"]), dash=s["dash"],
               cap="butt" if s["dash"] else "round")
    ctx.path(st, z=Z_CONSTRUCTION, obstacle=False).move(a).line(b)


def ticks(a: float, b: float, step: float) -> list:
    """Tick positions from a to b (both included when they are multiples)."""
    n0, n1 = math.ceil(a / step - 1e-9), math.floor(b / step + 1e-9)
    return [k * step for k in range(n0, n1 + 1)]
