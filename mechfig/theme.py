"""Drawing themes: line widths, symbol sizes, colors and fonts.

All lengths are in millimeters on paper (a figure is always drawn at its
final size, so symbols and text look the same in every figure), except line
widths, which are in points (1 pt = 0.3515 mm), as is usual in typesetting.

Three presets are provided:

* ``Theme.book()``: gray mechanism, blue velocities, orange forces. Matches
  the colors of the course book.
* ``Theme.bw()``: black and white, for printed exams.
* ``Theme.lines()``: links drawn as thick lines instead of outlined bars
  (the look of structural drawings, as in the stanli LaTeX package).
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field

PT = 25.4 / 72.27  # mm per TeX point


@dataclass
class Theme:
    name: str = "book"

    # ---- line widths (pt) ----
    lw_thin: float = 0.35        # hatching, extension lines
    lw_normal: float = 0.7       # outlines of links and symbols
    lw_thick: float = 1.0        # ground lines, guides
    lw_vector: float = 1.0       # vectors
    lw_line_link: float = 2.4    # links in "lines" style

    # ---- links ----
    link_style: str = "outline"  # "outline" (rounded bars) or "lines"
    link_width: float = 2.6      # bar width (mm)
    plate_radius: float = 1.3    # rounding of plates around their joints (mm)
    link_fill: str = "linkfill"
    link_stroke: str = "ink"
    link_line_color: str = "linkline"

    # ---- joints ----
    pin_radius: float = 0.85     # revolute joint circle (mm)
    pin_fill: str = "white"
    slider_size: tuple = (7.6, 3.6)   # block length x height (mm)
    slider_fill: str = "sliderfill"
    slider_balls: bool = True    # sliders roll on balls (a linear bearing)
    ball_diameter: float = 1.15  # (mm)
    weld_size: float = 1.0       # leg of the weld beads of a rigid joint (mm)

    # ---- gear trains ----
    train_style: str = "block"   # side views: "block" (rectangles) or "line"
    lw_gear: float = 1.6         # gears and shafts in "line" style (pt)
    gear_tick: float = 2.6       # length of the end ticks in "line" style (mm)

    # ---- ground ----
    hatch_spacing: float = 1.3   # distance between hatch lines (mm)
    hatch_depth: float = 1.9     # depth of the hatched band (mm)
    hatch_angle: float = 45.0
    support_style: str = "triangle"   # "triangle", "pedestal" or "iso"
    support_height: float = 4.2  # pin to ground line (mm)
    support_width: float = 6.0   # base of the triangle (mm)
    support_fill: str = "supportfill"
    ground_width: float = 9.0    # length of the ground line under a support

    # ---- springs and dampers ----
    spring_amplitude: float = 1.6
    spring_pitch: float = 1.5

    # ---- annotations ----
    arrow_length: float = 2.3    # arrow head length (mm)
    arrow_width: float = 1.55    # arrow head width (mm)
    dim_arrow_length: float = 1.8
    dim_arrow_width: float = 0.9
    font_size: float = 9.5       # labels (pt); absolute, so that the text has
    font_size_small: float = 8.0  # the same size in any host document
    label_gap: float = 0.9       # gap between a label and what it names (mm)
    number_radius: float = 1.75  # circled link numbers (mm)
    cog_radius: float = 1.25     # center of mass symbol (mm)

    # ---- colors (names used in the TikZ output, defined below) ----
    colors: dict = field(default_factory=lambda: {
        "ink": (0, 0, 0),
        "linkfill": (226, 230, 235),
        "linkline": (90, 90, 90),
        "sliderfill": (245, 246, 248),
        "supportfill": (236, 238, 241),
        "ground": (0, 0, 0),
        "velocity": (0, 82, 147),
        "acceleration": (110, 40, 140),
        "force": (214, 102, 0),
        "reaction": (0, 0, 0),
        "inertia": (190, 30, 45),
        "moment": (214, 102, 0),
        "dimension": (60, 60, 60),
        "construction": (120, 120, 120),
        "highlight": (0, 82, 147),
        "path": (214, 102, 0),
        "white": (255, 255, 255),
    })

    # ---- LaTeX preamble for standalone rendering (fonts like the book) ----
    preamble: str = (
        "\\usepackage[T1]{fontenc}\n"
        "\\usepackage{amsmath}\n"
        "\\usepackage{newpxtext}\n"
        "\\usepackage{newpxmath}\n"
    )

    def copy(self, **changes) -> "Theme":
        t = copy.deepcopy(self)
        for k, v in changes.items():
            if not hasattr(t, k):
                raise AttributeError(f"Theme has no attribute {k!r}")
            setattr(t, k, v)
        return t

    @property
    def font(self) -> str:
        return f"\\fontsize{{{self.font_size}}}{{{1.2 * self.font_size:.1f}}}\\selectfont "

    @property
    def font_small(self) -> str:
        return f"\\fontsize{{{self.font_size_small}}}{{{1.2 * self.font_size_small:.1f}}}\\selectfont "

    # ---------------------------------------------------------------- presets
    @classmethod
    def book(cls) -> "Theme":
        return cls()

    @classmethod
    def bw(cls) -> "Theme":
        t = cls(name="bw")
        for k in ("velocity", "acceleration", "force", "inertia", "moment",
                  "highlight", "path"):
            t.colors[k] = (0, 0, 0)
        t.colors["linkfill"] = (232, 232, 232)
        t.colors["supportfill"] = (255, 255, 255)
        return t

    @classmethod
    def lines(cls) -> "Theme":
        t = cls(name="lines", link_style="lines")
        t.colors["supportfill"] = (255, 255, 255)
        return t
