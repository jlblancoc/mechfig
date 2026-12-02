# mechfig

Figures of mechanisms and machines with the look of professional textbooks,
written in Python and rendered through LaTeX (TikZ), so that labels use the
same fonts as the document they go into.

It was written for the course book *Teoría de Mecanismos y Dinámica de
Máquinas* (University of Almería) and its exams, so that every figure shares
the same symbols and style.

![Four-bar linkage](docs/img/fourbar.png)

## Features

- **Symbols**: links (outlined bars, plates, bent links, slotted bars, discs,
  free bodies), revolute joints, fixed pivots (triangle, pedestal, stem),
  sliders on ground, on rails, on rods or on moving links (rolling on three
  balls by default, on one or both sides), pins in slots,
  shaft bearings (ball, plain, generic), springs (zigzag, coil), dampers,
  hydraulic cylinders, gears with exact involute teeth, racks, gear train
  schematics (side views as rectangles, or as lines with end ticks as in
  Avello's textbook; ring gears, half sections), belts, screws, motors,
  and the structural supports of the stanli LaTeX package.
- **Annotations**: velocity, acceleration, force, reaction (wavy: only for
  forces of unknown direction) and inertia (dashed) vectors, angular velocities and moments, angles, dimensions,
  centers of mass, instant centers, axes, center lines, traces, callouts with
  leader arrows, scale bars, simple 3D sketches (oblique projection).
- **Cams and graphs**: disc cams with roller, knife-edge, flat-faced and
  mushroom followers, the standard displacement segments (polynomial,
  cycloidal, harmonic, constant velocity and acceleration) and their
  profiles; function graphs with axes, ticks and labels in the same style.
- **Automatic label placement**: every label is measured with pdfLaTeX
  (cached) and placed where it does not overlap the drawing or other labels.
- **Fixed symbol and text sizes**: give the figure a width (or a scale) and
  draw in model units; symbols, line widths and fonts keep their size, so all
  the figures of a book look alike.
- **Themes**: `Theme.book()` (gray links, blue velocities, orange forces),
  `Theme.bw()` (black and white, for printed exams), `Theme.lines()` (links as
  thick lines, like structural drawings).
- **Exact geometry**: position solvers for four-bar, slider-crank and inverted
  slider-crank linkages, a Newton-Raphson solver for any loop, intersections
  and tangents.
- **Outputs**: TikZ code (`.tex`, to `\input` in a LaTeX document; it only
  needs the `tikz` package), and PDF, PNG and SVG through a standalone LaTeX
  document.

## Install

Requirements: Python 3.9+, numpy, a TeX distribution with pdfLaTeX (and the
fonts of the theme preamble, by default `newpxtext`/`newpxmath`), and
poppler-utils (`pdftoppm`, `pdftocairo`) for PNG and SVG output.

```bash
pip install -e .            # or just add the repository to PYTHONPATH
```

## Quick start

```python
import mechfig as mf

O2, O4 = (0, 0), (80, 0)
A, B = mf.kin.fourbar(O2, O4, 30, 90, 60, theta2=60)   # exact positions

fig = mf.Figure(width=75)              # 75 mm wide on paper
fig.pivot(O2, "$O_2$")
fig.pivot(O4, "$O_4$")
fig.bar(O2, A, number=2)
fig.bar(A, B, number=3)
fig.bar(B, O4, number=4)
fig.pin(A, "$A$")
fig.pin(B, "$B$")
fig.angle(O2, 0, A, r"$\theta_2$", radius=7, reference=14)
fig.rotation(O2, r"$\omega_2$", sweep=100, start=80, radius=5)
fig.vector(B, (-14, 8), r"$\vec{v}_B$", kind="velocity")
fig.dimension(O2, O4, "$80$ mm", offset=-9)
fig.save("fourbar.tex")                # also .pdf, .png, .svg
```

In the LaTeX document, `\input{fourbar}` inside a `figure` (do not scale it:
its size was set in Python).

## Gallery

| | |
|---|---|
| ![](docs/img/double_slider.png) | ![](docs/img/quick_return.png) |
| ![](docs/img/free_body.png) | ![](docs/img/momentum3d.png) |
| ![](docs/img/gearbox.png) | ![](docs/img/planetary.png) |
| ![](docs/img/belt_rolling.png) | ![](docs/img/exam_bw.png) |

Cam with a roller follower and its displacement diagrams:

![Cam and follower](docs/img/cam_followers.png)

Gear trains in "line" style (`Theme.copy(train_style="line")`):

![Gear trains as lines](docs/img/gear_trains_lines.png)

Symbol catalog:

![Joints](docs/img/catalog_joints.png)
![Links and machine elements](docs/img/catalog_links.png)
![Annotations](docs/img/catalog_annotations.png)

The code of every figure is in `examples/`.

## How it works

Elements (`fig.bar`, `fig.pivot`...) store model coordinates. When the figure
is rendered, each element is converted into primitives in paper millimeters
(paths made of lines, arcs and Bezier curves, and LaTeX labels). Symbols are
computed in Python (hatching, arrow heads, springs, involute teeth...), so
the TikZ output needs no TikZ library. Labels offer several candidate
positions; the placer picks, for each one, the position with the lowest
penalty (overlaps with the drawing or with other labels are expensive,
moving away from the preferred spot is cheap).

- `docs/reference.md`: every element and its parameters (generated from the
  docstrings by `docs/build.py`, which also regenerates the gallery).
- Labels accept a preferred direction in degrees or by name (`"above"`,
  `"below left"`...): `fig.pin(A, "$A$", label_dir="left")`.
- `Figure(theme=mf.Theme.bw())`; any theme value can be changed with
  `theme.copy(link_width=3.0)` or by editing `theme.colors`.
- The theme preamble (`theme.preamble`) must load the same fonts as the
  host document, since labels are measured with it.

## Relation with stanli

The supports, ground hatching and springs follow the proportions of
[stanli](https://ctan.org/pkg/stanli) (TikZ library for structural analysis),
in the improved version used by the strength of materials book of the same
department, so that figures of both subjects share their symbols.

## Tests

```bash
python3 -m pytest tests
```

## License

BSD 3-Clause, see [LICENSE](LICENSE).
