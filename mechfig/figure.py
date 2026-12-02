"""The Figure: a list of elements drawn at a given scale with a theme."""

from __future__ import annotations

import os
import tempfile

import numpy as np

from . import geometry as g
from . import textsize
from .backends import TikzWriter, compile_pdf, pdf_to_png, pdf_to_svg
from .placement import Obstacles, place_labels
from .primitives import Z_ANNOTATION, Z_LINK, Z_SLIDER, Label, Path, Style, arrow_head, head_setback, ring_candidates
from .theme import Theme


class Ctx:
    """Rendering context handed to every element's ``build`` method."""

    def __init__(self, theme: Theme, scale: float):
        self.theme = theme
        self.s = scale
        self.paths: list[Path] = []
        self.labels: list[Label] = []
        self._order = 0
        self.pinned: list = []     # joints whose links go over the element
        self.link_ends: list = []  # (end, next point, width) of every link

    def link_z(self, z, points) -> float:
        """Base drawing level of a link with joints at `points` (model
        units): an explicit z, or over the sliders if it is pinned to one
        (so that the link visibly ends at the pin of the block)."""
        if z is not None:
            return z
        for p in points:
            for q in self.pinned:
                if g.dist(p, q) <= 1e-6 * (1.0 + float(np.hypot(*q))):
                    return Z_SLIDER + 0.5
        return Z_LINK

    # model -> paper (mm)
    def T(self, p):
        return g.P(p) * self.s

    def L(self, length: float) -> float:
        return float(length) * self.s

    def next_order(self) -> float:
        self._order += 1
        return self._order * 1e-3

    def add(self, item):
        if isinstance(item, Label):
            self.labels.append(item)
        else:
            self.paths.append(item)
        return item

    def style(self, stroke="ink", width=None, fill=None, dash=None, cap="round", join="round",
              opacity=1.0, fill_opacity=1.0) -> Style:
        return Style(stroke=stroke, width=self.theme.lw_normal if width is None else width,
                     fill=fill, dash=dash, cap=cap, join=join, opacity=opacity,
                     fill_opacity=fill_opacity)

    def path(self, style=None, z=20.0, obstacle=True) -> Path:
        return self.add(Path(style or self.style(), z=z, obstacle=obstacle))

    def point_label(self, tex, at_mm, clearance=0.0, prefer=None, priority=10, color="ink",
                    font="", spread=1.0, gap=None):
        lab = Label(tex=tex, color=color, font=font, priority=priority)
        lab.candidates = ring_candidates(at_mm, gap=self.theme.label_gap if gap is None else gap,
                                         clearance=clearance, prefer=prefer, spread=spread)
        return self.add(lab)


def _leader(theme, lab, t):
    """Leader line from the label box to the target t, with a small arrow."""
    x0, y0, x1, y1 = lab.rect
    c = lab.center
    # start on the box border, on the segment from the center to the target
    d = t - c
    k = min(((x1 - x0) / 2 + 0.6) / abs(d[0]) if abs(d[0]) > 1e-9 else 1e9,
            ((y1 - y0) / 2 + 0.6) / abs(d[1]) if abs(d[1]) > 1e-9 else 1e9)
    start = c + min(k, 1.0) * d
    L = g.dist(start, t)
    if L < 1.0:
        return []
    u = (t - start) / L
    hl, hw = 1.5, 0.9
    st = Style(stroke="ink", width=theme.lw_thin * 1.3)
    line = Path(st, z=Z_ANNOTATION).move(start).line(t - head_setback("stealth", hl) * u)
    return [line, arrow_head(t, g.angle_of(u), hl, hw, "ink", z=Z_ANNOTATION)]


class Figure:
    """A mechanism drawing.

    Coordinates are given in model units (for instance mm or m). The drawing
    is scaled to paper with ``scale`` (paper mm per model unit) or so that
    its width (``width``, mm) or height (``height``, mm) has a given value.
    Symbol sizes, line widths and text sizes do not depend on the scale.
    """

    def __init__(self, theme: Theme | None = None, scale: float | None = None,
                 width: float | None = None, height: float | None = None):
        self.theme = theme or Theme.book()
        self.scale = scale
        self.width = width
        self.height = height
        self.elements: list = []

    # ------------------------------------------------------------------ core
    def add(self, element):
        self.elements.append(element)
        return element

    def _build(self, scale: float) -> Ctx:
        ctx = Ctx(self.theme, scale)
        ctx.pinned = [g.P(p) for el in self.elements for p in el.pinned_points()]
        ctx.link_ends = [(g.P(a), g.P(b), w) for el in self.elements for a, b, w in el.link_ends()]
        for k, el in enumerate(self.elements):
            n0, m0 = len(ctx.paths), len(ctx.labels)
            el.build(ctx)
            # labels of an element may sit on its own paths (a number inside
            # a plate), so the placer ignores them for that label
            for it in ctx.paths[n0:] + ctx.labels[m0:]:
                it.owner = k
        return ctx

    @staticmethod
    def _bbox(paths, labels=()):
        boxes = [p.bbox() for p in paths]
        boxes += [l.rect for l in labels if l.pos is not None]
        boxes = [b for b in boxes if b is not None]
        if not boxes:
            return (0, 0, 0, 0)
        a = np.array(boxes)
        return (a[:, 0].min(), a[:, 1].min(), a[:, 2].max(), a[:, 3].max())

    def _fit_scale(self) -> float:
        if self.scale is not None:
            return self.scale
        if self.width is None and self.height is None:
            return 1.0
        k = 0 if self.width is not None else 1
        target = self.width if self.width is not None else self.height

        def extent(s):
            b = self._bbox(self._build(s).paths)
            return b[2 + k] - b[k]

        # extent(s) is close to a s + b for large s (symbols have a fixed
        # size): the slope a is the model extent. Then secant iterations on
        # extent(s) = target.
        a = (extent(2000.0) - extent(1000.0)) / 1000.0
        if a <= 1e-12:
            return 1.0
        s1 = target / a
        s0 = 0.7 * s1
        e0 = extent(s0)
        for _ in range(10):
            e1 = extent(s1)
            if abs(e1 - target) < 0.05 or abs(e1 - e0) < 1e-9:
                break
            s0, e0, s1 = s1, e1, max(s1 + (target - e1) * (s1 - s0) / (e1 - e0), 1e-9)
        return s1

    def render(self):
        """Builds the primitives, measures and places the labels.

        Returns (items sorted by drawing order, bounding box in mm).
        """
        s = self._fit_scale()
        ctx = self._build(s)
        th = self.theme
        if ctx.labels:
            fonts = {l.font for l in ctx.labels}
            for f in fonts:
                sizes = textsize.measure([l.tex for l in ctx.labels if l.font == f],
                                         th.preamble, th.font + f, th.font_size)
                for l in ctx.labels:
                    if l.font == f:
                        l.w, l.h, l.d = sizes[l.tex]
                        if l.frame == "circle":
                            l.frame_radius = max(th.number_radius,
                                                 0.5 * np.hypot(l.w, l.h + l.d) + 0.25)
        obs = Obstacles()
        for p in ctx.paths:
            if p.obstacle:
                obs.add_path(p)
        frame = self._bbox(ctx.paths)
        place_labels([l for l in ctx.labels if l.pos is None], obs, frame)
        for l in ctx.labels:
            if l.leader is not None:
                targets = l.leader if isinstance(l.leader, list) else [l.leader]
                for t in targets:
                    ctx.paths.extend(_leader(th, l, g.P(t)))
        items = sorted(ctx.paths + ctx.labels, key=lambda it: it.z)
        return items, self._bbox(ctx.paths, ctx.labels), s

    # --------------------------------------------------------------- output
    def tikz(self) -> str:
        """TikZ code of the figure (a tikzpicture environment). It only
        needs the tikz package; fonts come from the host document."""
        items, _, _ = self.render()
        w = TikzWriter(self.theme)
        return w.document(items, self.theme.font)

    def save(self, filename: str, dpi: int = 300, border: float = 1.0):
        """Saves the figure. The format comes from the extension:

        * ``.tex``: TikZ code, to ``\\input`` in a LaTeX document;
        * ``.pdf``, ``.png``, ``.svg``: compiled with pdfLaTeX (standalone).
        """
        ext = os.path.splitext(filename)[1].lower()
        code = self.tikz()
        if ext == ".tex":
            with open(filename, "w") as f:
                f.write(code)
            return filename
        if ext == ".pdf":
            compile_pdf(code, self.theme, filename, border)
            return filename
        with tempfile.TemporaryDirectory() as d:
            pdf = os.path.join(d, "fig.pdf")
            compile_pdf(code, self.theme, pdf, border)
            if ext == ".png":
                pdf_to_png(pdf, filename, dpi)
            elif ext == ".svg":
                pdf_to_svg(pdf, filename)
            else:
                raise ValueError(f"unknown output format {ext!r}")
        return filename

    def _repr_png_(self):   # Jupyter
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "fig.png")
            self.save(f, dpi=150)
            with open(f, "rb") as fh:
                return fh.read()

