"""mechfig: figures of mechanisms and machines, with the look of
professional textbooks.

Quick start::

    import mechfig as mf

    fig = mf.Figure(width=70)                 # 70 mm wide on paper
    A, B = mf.kin.fourbar((0, 0), (80, 0), 30, 90, 60, theta2=60)
    fig.pivot((0, 0), "$O_2$")
    fig.pivot((80, 0), "$O_4$")
    fig.bar((0, 0), A, number=2)
    fig.bar(A, B, number=3)
    fig.bar(B, (80, 0), number=4)
    fig.pin(A, "$A$")
    fig.pin(B, "$B$")
    fig.save("fourbar.pdf")                   # or .tex, .png, .svg

Every element is also a class (``mf.Bar``, ``mf.Pivot``...) that can be
created and added with ``fig.add(...)``.
"""

from . import cams
from . import geometry
from . import kinematics as kin
from .annotations import (Angle, Arc, Axes, Callout, CenterOfMass, Curve, Dimension, InstantCenter,
                          Line, Number, Point, RightAngle, Rotation, ScaleBar, Text, Vector)
from .cams import Cam, Follower, Program
from .element import Element, install, register
from .figure import Figure
from .links import (Bar, Bearing, BentLink, Block, Body, Disc, Ground, Pin, Pivot, Plate, Slider,
                    Slot, SlottedBar, Support, Wheel)
from .machine import (Belt, Cylinder, Damper, Gear, GearSide, Motor, Rack, Screw, Shaft, Spring,
                      involute_outline)
from .plots import Graph
from .threed import Axes3D, Box3D, Circle3D, Cylinder3D, Oblique, Rotation3D, circle_points_3d
from .theme import Theme

install(Figure)

__version__ = "0.1.0"

__all__ = [
    "Figure", "Theme", "Element", "register", "geometry", "kin",
    "Bar", "Plate", "BentLink", "SlottedBar", "Disc", "Body", "Block",
    "Pin", "Pivot", "Ground", "Slider", "Slot", "Bearing", "Support", "Wheel",
    "Spring", "Damper", "Cylinder", "Shaft", "GearSide", "Gear", "Rack", "Belt", "Screw", "Motor",
    "involute_outline",
    "Text", "Point", "Number", "Vector", "Rotation", "Angle", "Dimension", "Line", "Curve",
    "CenterOfMass", "Axes", "InstantCenter", "ScaleBar", "Callout", "Arc", "RightAngle",
    "Graph", "Cam", "Follower", "Program", "cams",
    "Oblique", "Axes3D", "Circle3D", "Cylinder3D", "Box3D", "Rotation3D", "circle_points_3d",
]
