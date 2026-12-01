"""Drawing primitives in paper coordinates (millimeters).

Elements (links, joints, vectors...) are converted into these primitives
when a figure is rendered. Backends only know about primitives:

* ``Path``: lines, circular arcs and cubic Bezier curves, stroked and/or
  filled.
* ``Label``: a piece of LaTeX text. Its final position may be chosen by the
  label placer among several candidates.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from . import geometry as g
from .theme import PT

# Drawing order (lower values are drawn first)
Z_BACK = 0
Z_GROUND = 10
Z_CONSTRUCTION = 15
Z_TRACE = 18
Z_LINK = 20
Z_SLIDER = 40
Z_PIN = 50
Z_VECTOR = 60
Z_ANNOTATION = 70
Z_LABEL = 90

DASHES = {
    "dashed": "on 3pt off 2pt",
    "densely dashed": "on 2pt off 1.4pt",
    "dotted": "on 0.5pt off 1.4pt",
    "dashdot": "on 6pt off 1.6pt on 0.8pt off 1.6pt",  # center lines
}


@dataclass
class Style:
    stroke: Optional[str] = "ink"
    width: float = 0.7              # pt
    fill: Optional[str] = None
    dash: Optional[str] = None      # key of DASHES or an explicit pattern
    cap: str = "round"
    join: str = "round"
    opacity: float = 1.0
    fill_opacity: float = 1.0

    @property
    def width_mm(self) -> float:
        return self.width * PT


class Path:
    """A path made of move, line, arc, curve and close operations."""

    def __init__(self, style: Style | None = None, z: float = Z_LINK, obstacle: bool = True):
        self.ops: list = []
        self.style = style or Style()
        self.z = z
        self.obstacle = obstacle
        self.owner = None
        self.body = False   # main shape of a link: its own labels may sit on it
        self._cur = None
        self._start = None

    # ---- builders (all points in mm) ----
    def move(self, p) -> "Path":
        p = g.P(p)
        self.ops.append(("M", p))
        self._cur = p
        self._start = p
        return self

    def line(self, p) -> "Path":
        p = g.P(p)
        if self._cur is None:
            return self.move(p)
        self.ops.append(("L", p))
        self._cur = p
        return self

    def polyline(self, pts, closed: bool = False) -> "Path":
        pts = list(pts)
        self.move(pts[0])
        for p in pts[1:]:
            self.line(p)
        if closed:
            self.close()
        return self

    def arc(self, center, r: float, a0: float, a1: float) -> "Path":
        """Arc from angle a0 to a1 (degrees, any sign of sweep). If the
        current point is not the arc start, a line is drawn to it first."""
        start = g.polar(r, a0, center)
        if self._cur is None:
            self.move(start)
        elif g.dist(self._cur, start) > 1e-6:
            self.line(start)
        self.ops.append(("A", g.P(center), float(r), float(a0), float(a1)))
        self._cur = g.polar(r, a1, center)
        return self

    def curve(self, c1, c2, p) -> "Path":
        self.ops.append(("C", g.P(c1), g.P(c2), g.P(p)))
        self._cur = g.P(p)
        return self

    def close(self) -> "Path":
        self.ops.append(("Z",))
        self._cur = self._start
        return self

    def circle(self, center, r: float) -> "Path":
        self.ops.append(("O", g.P(center), float(r)))
        return self

    # ---- geometry ----
    def polylines(self, step_deg: float = 8.0) -> list[tuple[list, bool]]:
        """Flattened subpaths as (points, closed)."""
        out = []
        cur: list = []
        closed = False
        for op in self.ops:
            k = op[0]
            if k == "M":
                if len(cur) > 1:
                    out.append((cur, closed))
                cur, closed = [op[1]], False
            elif k == "L":
                cur.append(op[1])
            elif k == "A":
                _, c, r, a0, a1 = op
                cur.extend(g.arc_points(c, r, a0, a1, step_deg)[1:])
            elif k == "C":
                p0 = cur[-1]
                c1, c2, p1 = op[1], op[2], op[3]
                for i in range(1, 9):
                    t = i / 8
                    cur.append((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * c1
                               + 3 * (1 - t) * t * t * c2 + t ** 3 * p1)
            elif k == "Z":
                closed = True
            elif k == "O":
                _, c, r = op
                out.append((g.arc_points(c, r, 0, 360, step_deg)[:-1], True))
        if len(cur) > 1:
            out.append((cur, closed))
        return out

    def bbox(self):
        pts = [p for pl, _ in self.polylines() for p in pl]
        if not pts:
            return None
        a = np.array(pts)
        hw = (self.style.width_mm / 2) if self.style.stroke else 0.0
        return (a[:, 0].min() - hw, a[:, 1].min() - hw, a[:, 0].max() + hw, a[:, 1].max() + hw)


@dataclass
class Label:
    """LaTeX text. ``pos`` (lower-left corner of the box, mm) is set by the
    placer, which picks one of ``candidates`` (centers, with a penalty)."""
    tex: str
    color: str = "ink"
    font: str = ""                  # extra font switches, e.g. \footnotesize
    candidates: list = field(default_factory=list)   # [(center, penalty)]
    priority: int = 0               # lower values are placed first
    rotate: float = 0.0
    background: Optional[str] = None  # fill color behind the text
    frame: Optional[str] = None     # "circle" for circled link numbers
    frame_radius: float = 0.0
    z: float = Z_LABEL
    # set by the measurement and the placer
    w: float = 0.0
    h: float = 0.0
    d: float = 0.0
    pos: Optional[np.ndarray] = None
    obstacle: bool = True
    owner: Optional[int] = None
    ignore_owner: bool = False   # do not avoid the paths of its own element
    leader: Optional[np.ndarray] = None   # draw a leader line to this point

    @property
    def size(self):
        """Width and total height of the (framed) box, in mm."""
        if self.frame == "circle":
            s = 2 * self.frame_radius
            return s, s
        if abs(self.rotate) > 1e-6:
            a = math.radians(self.rotate)
            w, h = self.w, self.h + self.d
            return (abs(w * math.cos(a)) + abs(h * math.sin(a)),
                    abs(w * math.sin(a)) + abs(h * math.cos(a)))
        return self.w, self.h + self.d

    def rect_at(self, center):
        w, h = self.size
        return (center[0] - w / 2, center[1] - h / 2, center[0] + w / 2, center[1] + h / 2)

    @property
    def rect(self):
        w, h = self.size
        return (self.pos[0], self.pos[1], self.pos[0] + w, self.pos[1] + h)

    @property
    def center(self):
        w, h = self.size
        return self.pos + np.array([w / 2, h / 2])


DIRECTIONS = {
    "right": 0.0, "above right": 45.0, "above": 90.0, "above left": 135.0, "left": 180.0,
    "below left": 225.0, "below": 270.0, "below right": 315.0,
}


def direction(d):
    """Direction in degrees from a number or a name ("above", "below left"...)."""
    if d is None or isinstance(d, (int, float)):
        return d
    try:
        return DIRECTIONS[d.strip().lower()]
    except KeyError:
        raise ValueError(f"unknown direction {d!r}; use degrees or one of {list(DIRECTIONS)}")


def ring_candidates(target, size_hint=None, gap: float = 1.0, clearance: float = 0.0,
                    prefer: float | None = None, spread: float = 1.0, steps=(0.0, 1.0, 2.2, 3.6, 5.2),
                    n_dirs: int = 24):
    """Candidate label centers around a point.

    The candidates are filled lazily (they need the label size), so this
    returns a function of (w, h) giving [(center, penalty)].
    ``prefer`` is a preferred direction (degrees); ``spread`` scales the
    penalty for deviating from it.
    """
    target = g.P(target)
    prefer = direction(prefer)

    def make(w, h):
        out = []
        for i in range(n_dirs):
            th = 360.0 * i / n_dirs
            u = np.array([math.cos(math.radians(th)), math.sin(math.radians(th))])
            ext = (w / 2) * abs(u[0]) + (h / 2) * abs(u[1])
            pen = 0.0
            if prefer is not None:
                pen += 0.035 * spread * g.angle_diff(th, prefer)
            else:
                # small bias: the four sides read better than the diagonals
                d45 = min(abs(g.normalize_angle(th - k * 90.0)) for k in range(4))
                pen += 0.006 * d45
            for k, s in enumerate(steps):
                c = target + (clearance + gap + s + ext) * u
                out.append((c, pen + 0.9 * s))
        return out

    return make


# --------------------------------------------------------------------------
# Arrow heads
# --------------------------------------------------------------------------

def arrow_head(tip, direction_deg: float, length: float, width: float, color: str,
               kind: str = "stealth", z: float = Z_VECTOR) -> Path:
    """Filled arrow head with its tip at ``tip`` pointing to direction_deg."""
    tip = g.P(tip)
    u = g.polar(1.0, direction_deg)
    n = g.perp(u)
    base = tip - length * u
    st = Style(stroke=None, fill=color)
    p = Path(st, z=z)
    if kind == "stealth":
        inner = tip - 0.72 * length * u
        p.polyline([tip, base + width / 2 * n, inner, base - width / 2 * n], closed=True)
    elif kind == "triangle":
        p.polyline([tip, base + width / 2 * n, base - width / 2 * n], closed=True)
    elif kind == "latex":
        # slightly curved sides, like LaTeX's arrow
        p.move(tip)
        p.curve(tip - 0.45 * length * u + 0.18 * width * n, base + 0.48 * width * n, base + width / 2 * n)
        p.line(base - width / 2 * n)
        p.curve(base - 0.48 * width * n, tip - 0.45 * length * u - 0.18 * width * n, tip)
        p.close()
    else:
        raise ValueError(f"unknown arrow kind {kind!r}")
    return p


def head_setback(kind: str, length: float) -> float:
    """How much the shaft of an arrow must be shortened so that it ends
    inside the head."""
    return {"stealth": 0.6, "triangle": 0.9, "latex": 0.85}[kind] * length
