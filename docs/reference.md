# Element reference

Every element is a method of `Figure` (``fig.bar(...)``) and a class
(``mf.Bar``) that can be added with ``fig.add(...)``. Coordinates are in
model units; sizes given in mm refer to the paper. This file is generated
by `docs/build.py` from the docstrings.

## Links

### `fig.bar(a, b, number=None, width=None, fill=None, color=None, z=None, label=None, side=None)`

Class `mf.Bar`.

Binary link between joints a and b.

number: link number, drawn circled next to the bar.
label: text next to the bar (a length, a name...).
width: bar width (mm on paper); fill/color override the theme.

side: +1 or -1 to prefer the number and label to the left or to
the right of a->b.

### `fig.plate(points, number=None, fill=None, color=None, radius=None, z=None, number_at=None)`

Class `mf.Plate`.

Rigid link with three or more joints, drawn as a plate around them
(the convex hull of the points, with rounded corners).

### `fig.bent(points, number=None, fill=None, color=None, width=None, z=None)`

Class `mf.BentLink`.

Link following a polyline (L-shaped or curved arms).

### `fig.slotted_bar(a, b, slot=(0.15, 0.85), number=None, width=None, fill=None, z=None)`

Class `mf.SlottedBar`.

Bar with a slot along its axis, from fraction t0 to t1 of its length,
for a pin that slides in it (pin-in-slot joint).

### `fig.disc(center, r, number=None, fill=None, color=None, center_pin=False, z=None, hole=None)`

Class `mf.Disc`.

Disc or wheel of radius r (model units).

### `fig.wheel(center, r, tire=0.22, number=None, center_pin=True, z=None)`

Class `mf.Wheel`.

Wheel with a tire (a dark ring), a rim and a hub with its axle: r is
the outer radius (model units).

### `fig.body(points, smooth=True, fill=None, color=None, number=None, z=None, tension=0.5, number_at=None, hatch=False)`

Class `mf.Body`.

Free closed shape through points (smooth by default): cams, curved
links, frames...

### `fig.block(center, length, height, angle=0.0, fill=None, color=None, corner=0.0, number=None, z=None, hatch=False)`

Class `mf.Block`.

Rectangular body given in model units (a cart, a frame, a mass...).

fill="none" leaves it empty (a housing); hatch=True adds section
hatching.

## Joints and ground

### `fig.pin(p, label=None, label_dir=None, radius=None)`

Class `mf.Pin`.

Revolute joint (pin) at p. label: LaTeX text placed automatically;
label_dir: preferred direction of the label (degrees).

### `fig.pivot(p, label=None, angle=0.0, style=None, label_dir=None, ground=True, ground_width=None, front=False)`

Class `mf.Pivot`.

Revolute joint to the ground (fixed pivot).

angle rotates the symbol counterclockwise: 0 stands on the ground below,
180 hangs from a ceiling, 90 is fixed to a wall on the right, -90 to a
wall on the left. style: "triangle", "pedestal" or "stem" (default from
the theme). ground=False omits the hatched ground line.

front=True draws the symbol over the links (for a pulley or a
disc pivoted at its center).

### `fig.slider(p, angle=0.0, guide='ground', extent=None, side=-1, pin=True, label=None, label_dir=None, size=None, number=None, balls=None, number_at=None)`

Class `mf.Slider`.

Prismatic joint: a block centered at p that slides along `angle`.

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

number_at: point (model units) for the link number, if the
automatic position is not good.

### `fig.slot(a, b, width=None, z=None)`

Class `mf.Slot`.

Slot (a rounded hole) from a to b cut in a body drawn before it, for
a pin that slides inside. width: mm on paper (default: fits a pin).

### `fig.ground(a, b, side=-1, depth=None, line=True)`

Class `mf.Ground`.

Hatched ground line from a to b (model units). side=-1 hatches to the
right of a->b (below, for a line drawn left to right).

### `fig.bearing(p, angle=0.0, kind='ball', shaft=1.6, ground=True, axis=True)`

Class `mf.Bearing`.

Shaft bearing (side view of a shaft along `angle` through p).

kind: "ball" (rolling bearing: blocks with three balls), "plain"
(sliding bearing) or "cross" (generic bearing, blocks with a cross).
shaft: shaft diameter (mm on paper). ground: hatched housing outside.
axis: also draws the shaft through the bearing and slightly beyond it,
so that the shaft never seems to stop short of its bearing.

### `fig.support(p, kind='pin', angle=0.0, label=None, label_dir=None, ground=True)`

Class `mf.Support`.

Structural supports with the look of the stanli LaTeX package.

kind: "pin" (fixed hinge), "roller" (sliding hinge), "roller2",
"roller3" (with two or three rollers), "fixed" (clamp), "slider_fixed"
(clamp free to slide). angle rotates the symbol counterclockwise.

## Machine elements

### `fig.spring(a, b, kind='zigzag', coils=None, amplitude=None, lead=1.6, label=None, label_dir=None)`

Class `mf.Spring`.

Linear spring from a to b. kind: "zigzag" or "coil".

### `fig.damper(a, b, width=3.4, label=None, label_dir=None)`

Class `mf.Damper`.

Viscous damper (dashpot) from a to b.

### `fig.cylinder(a, b, barrel=0.55, bore=3.6, rod=1.3, pins=True, label=None, label_dir=None)`

Class `mf.Cylinder`.

Hydraulic or pneumatic cylinder from a (base of the barrel) to b (end
of the rod). barrel: barrel length as a fraction of |ab|; extension:
fraction of the barrel covered by the rod.

### `fig.shaft(a, b, diameter=1.6, center_line=True, label=None, label_at='b', style=None)`

Class `mf.Shaft`.

Shaft from a to b (side view), with a center line. diameter in mm.

style: "block" (a narrow rectangle) or "line" (a single line, for
schematics where gears are lines too); default from the theme
(train_style).

label: text at the end ``label_at`` ("a" or "b") of the shaft.

### `fig.gear(center, z, m, alpha=20.0, x=0.0, phase=0.0, style='teeth', pitch_circle=True, base_circle=False, hub=0.18, number=None, fill=None, center_pin=True)`

Class `mf.Gear`.

Spur gear seen from the front.

z teeth, module m (model units), pressure angle alpha, profile shift x,
phase: angle (degrees) of the center line of a tooth. style: "teeth"
(exact involute profile) or "circles" (pitch circle and addendum
circle). pitch_circle: draws the pitch circle as a center line.

### `fig.gear_side(center, diameter, face, angle=0.0, internal=False, web=1, label=None, label_dir=None, hub=True, half=False, fill=None, label_pos='end', style=None)`

Class `mf.GearSide`.

Gear seen from the side, for gear train schematics.

center: point on the shaft axis; diameter (pitch) and face width in
model units; angle: direction of the axis. internal=True draws a ring
gear (teeth inside) with its web on the side given by web (+1/-1, or 0
for none).
half=True draws only the half on the left of the axis direction (above
it, for a horizontal axis), as in half-section schematics.
style: "block" (rectangles) or "line" (each gear is a line along its
diameter with short ticks at its ends, as in Avello's textbook); the
default comes from the theme (train_style).

label_pos: "end" puts the label beyond the end of the gear (as in
compound train schematics), "side" next to its middle.

### `fig.rack(p, n, m, alpha=20.0, angle=0.0, depth=None, phase=0.0, fill=None)`

Class `mf.Rack`.

Straight rack with involute (straight flank) teeth. p: a point of the
pitch line; angle: direction of the pitch line; teeth up (to the left of
the direction). m: module (model units); n: number of teeth.

### `fig.belt(pulleys, crossed=False, width=1.4, color='ink', z=None)`

Class `mf.Belt`.

Belt (or chain) around two or more pulleys, given as (center, radius)
pairs in model units, in the order the belt goes around them
(counterclockwise). crossed=True for a crossed belt between two pulleys.
It is stacked like a link: over the pulleys and links added before it,
under those added after it (a link pinned to a pulley goes over the
belt); z sets the level explicitly.

### `fig.screw(a, b, diameter=3.0, pitch=1.1, fill=None)`

Class `mf.Screw`.

Threaded rod from a to b (side view): outline at the major diameter
and thin thread lines. diameter in mm on paper.

### `fig.motor(p, r=3.2, letter='M')`

Class `mf.Motor`.

Motor symbol (a circle with an M) at p, of radius r mm.

## Annotations

### `fig.text(p, tex, direction=None, auto=True, color='ink', small=False, rotate=0.0, background=None, gap=None, anchor='center')`

Class `mf.Text`.

LaTeX text at p. With ``auto=True`` (default) it is placed next to p
where it does not overlap the drawing (``direction`` is the preferred
side, in degrees); with ``auto=False`` it is placed at p, centered or
by its ``anchor`` ("west" puts its left side at p, "north east" its
upper right corner...).

### `fig.point(p, label=None, kind='dot', label_dir=None, color='ink', radius=1.2)`

Class `mf.Point`.

Marked point (small dot) with an optional label.

kind: "dot", "open" (small circle), "cross", "mass" (a point mass: a
black disc of ``radius`` mm) or "none".

### `fig.number(p, n, auto=False)`

Class `mf.Number`.

Circled link number at p (exactly there, unless ``auto``).

### `fig.vector(p, v=None, label=None, kind='generic', to=False, angle=None, length=None, label_dir=None, color=None, offset=0.0, label_at='end')`

Class `mf.Vector`.

Vector drawn from p (or ending at p, with ``to=True``).

The vector is ``v`` in model units, or ``length`` mm on paper along
``angle`` degrees. kind: "velocity", "acceleration", "force",
"reaction" (wavy shaft), "inertia" (dashed), "generic" or "highlight".

Convention for free body diagrams: use "reaction" (wavy) only for forces
whose direction is unknown; a force of known direction (a component, a
normal or friction force, a force along a two-force member, a weight)
is a straight arrow ("force", or "generic" for black).

label_at: "end" (next to the free end) or "middle" (beside the
shaft, as usual for position vectors). offset: gap (mm) between the
point and the vector.

### `fig.rotation(center, label=None, sweep=120.0, start=None, radius=4.2, kind='velocity', label_dir=None, color=None)`

Class `mf.Rotation`.

Curved arrow around a point: angular velocity, angular acceleration
or moment.

radius: mm on paper. start: angle (degrees) where the arc starts; sweep:
signed angle (positive = counterclockwise).

### `fig.angle(vertex, a, b, label=None, radius=6.0, arrow='end', reference=None, color='ink', label_dir=None, cw=False)`

Class `mf.Angle`.

Angle mark at vertex, from direction a (degrees, or a point) to
direction b, counterclockwise. radius in mm on paper.

arrow: None, "end", "start" or "both". reference: draws a dashed line of
that length (mm) along direction a (useful for angles measured from the
horizontal).

### `fig.dimension(a, b, label=None, offset=6.0, kind='aligned', color='dimension', gap=0.8, text_side=1, upright=False)`

Class `mf.Dimension`.

Dimension between a and b, with extension lines and arrows.

kind: "aligned" (parallel to a-b), "horizontal" or "vertical". offset:
distance (mm on paper) from a-b to the dimension line, positive to the
left of a->b (above, for a horizontal dimension from left to right).

gap: free space (mm) between the dimensioned points and the
start of the extension lines, which are drawn behind everything.
upright=True keeps the text horizontal (better for short labels
such as "h" on vertical dimensions); text_side=-1 puts the text on
the other side of the dimension line.

### `fig.line(a, b, style='construction', extend=0.0, color=None, label=None, front=False, obstacle=None)`

Class `mf.Line`.

Auxiliary line from a to b.

style: "construction" (thin dashed gray), "center" (dash-dot center
line), "hidden" (dashed), "thin", "normal" or "thick". extend: extra
length (mm) at both ends.

front=True draws the line over the links (edges and details
drawn on a body). extend may be a pair (at a, at b). obstacle:
whether labels avoid the line (default: not for construction and
center lines).

### `fig.curve(points, smooth=True, closed=False, style='trace', color=None, width=None, arrow=False, label=None, front=False)`

Class `mf.Curve`.

Curve through points (a coupler curve, a trajectory...).

smooth: Catmull-Rom spline through the points. style: "trace" (theme
color "path"), or any style of ``Line``. arrow: arrow head at the end.

front=True draws the curve over the links.

### `fig.arc(center, r, a0=0.0, a1=360.0, style='construction', color=None)`

Class `mf.Arc`.

Circular arc (a compass arc of a graphical construction): center and
radius in model units, from angle a0 to a1 (degrees). style: any style
of ``Line``.

### `fig.right_angle(vertex, a, size=2.0, color='ink')`

Class `mf.RightAngle`.

Right angle mark at vertex between direction a (degrees or a point)
and the direction 90 degrees counterclockwise from it; size in mm.

### `fig.cog(p, label=None, label_dir=None, radius=None)`

Class `mf.CenterOfMass`.

Center of mass symbol (a circle with two black quadrants).

### `fig.axes(origin, length=10.0, angle=0.0, labels=('$x$', '$y$'), color='ink')`

Class `mf.Axes`.

Coordinate axes at origin: length in mm, rotated by angle.

### `fig.ic(p, label=None, label_dir=None, color='ink')`

Class `mf.InstantCenter`.

Instant center of rotation I_ij: a small marked point with its label.

### `fig.scale_bar(p, length, label, angle=0.0)`

Class `mf.ScaleBar`.

Scale bar for graphical constructions (velocity or force polygons):
a bar of ``length`` model units starting at p, with its label.

### `fig.callout(p, tex, direction=None, distance=7.0, small=True, also=(), circles=False, at=None)`

Class `mf.Callout`.

Text placed away from a point and joined to it by a leader arrow
("contact point", "rolling"...). distance: rough length of the leader
(mm); direction: preferred side (degrees or a name like "above left").

also: more points the text refers to (one leader to each);
circles=True marks every target with a small circle; at: fixed
position of the text (model units) instead of an automatic one.

## 3D sketches

### `fig.axes3d(proj, origin=(0, 0, 0), length=12.0, labels=('$X$', '$Y$', '$Z$'), color='ink', lengths=None, model_units=False)`

Class `mf.Axes3D`.

Three axes X, Y, Z at origin (3D point) with the projection proj;
length in mm on paper.

lengths: one length per axis; model_units=True gives them in
model units instead of mm on paper.

### `fig.circle3d(proj, c, r, axis=2, fill=None, style='normal', z=None)`

Class `mf.Circle3D`.

Circle of radius r centered at c (3D), normal to ``axis`` (0, 1 or 2
for X, Y, Z, or any 3D vector), projected with proj. fill: fills the
ellipse; style "hidden" draws it dashed.

### `fig.cylinder3d(proj, a, b, r, axis=None, fill=None, end_fill=None, z=None)`

Class `mf.Cylinder3D`.

Cylinder (a shaft, a disc, a drum) between 3D points a and b, radius
r, along any direction. The side is shaded from ``fill`` (default: the
link color) and the end face that faces the viewer is filled with
``end_fill`` (default: the link color).

axis is kept for compatibility: the axis is always b - a.

### `fig.box3d(proj, origin, size, fill=None, z=None)`

Class `mf.Box3D`.

Rectangular box with a corner at ``origin`` (3D) and edges ``size`` =
(dx, dy, dz) along X, Y, Z; only the faces seen by the viewer are drawn,
each with its own shade of ``fill``.

### `fig.rotation3d(proj, c, axis, r, label=None, start=0.0, sweep=270.0, kind='velocity', color=None, label_dir=None)`

Class `mf.Rotation3D`.

Curved arrow about an axis in 3D (angular velocity, right-hand rule):
an arc of radius r (model units) centered at c, in the plane normal to
``axis`` (index or vector), from ``start`` sweeping ``sweep`` degrees
(positive: counterclockwise seen from the tip of the axis).

## Cams

### `fig.cam(center, profile, angle=0.0, number=None, fill=None, shaft=True, base_circle=None, prime_circle=None, pitch=None, z=None)`

Class `mf.Cam`.

Disc cam: the closed ``profile`` (points in the cam frame, model
units, from the functions of ``mechfig.cams``) drawn around ``center``
turned by ``angle`` degrees, with its shaft. base_circle, prime_circle:
radii of the base and prime circles drawn as construction lines;
pitch: points of the pitch curve, drawn as a center line.

### `fig.follower(p, angle=90.0, kind='roller', length=30.0, radius=None, face=None, guide=True, guide_at=0.62, number=None, z=None)`

Class `mf.Follower`.

Translating cam follower. ``p`` is the roller center (kind="roller"),
the tip (kind="knife"), the center of the face (kind="flat") or the
center of the curved face (kind="mushroom"); the stem goes from p
along ``angle`` degrees with model length ``length``. radius: roller
or face curvature radius; face: width of the flat face (model units).
guide: draws a guide (two hatched walls) around the stem at
``guide_at`` (fraction of the length).

## Graphs

### `fig.graph(origin, size, xlim, ylim, xlabel=None, ylabel=None, xticks=(), yticks=(), xticklabels=None, yticklabels=None, x_axis_at=0.0, arrows=True, grid=False, frame=False, overhang=3.0)`

Class `mf.Graph`.

Graph of functions: the data box ``xlim`` x ``ylim`` is drawn in the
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
