import math

import numpy as np
import pytest

from mechfig import geometry as g
from mechfig import kinematics as kin


def test_circle_circle_branches():
    p = g.circle_circle((0, 0), 5, (8, 0), 5, branch=1)
    q = g.circle_circle((0, 0), 5, (8, 0), 5, branch=-1)
    assert np.allclose(p, (4, 3))
    assert np.allclose(q, (4, -3))
    with pytest.raises(ValueError):
        g.circle_circle((0, 0), 1, (10, 0), 1)


def test_line_circle():
    p = g.line_circle((-10, 0), (1, 0), (0, 0), 2, branch=1)
    assert np.allclose(p, (2, 0))


def test_tangent_points_outer_and_inner():
    for kind in ("outer", "inner"):
        t1, t2 = g.tangent_points((0, 0), 3, (10, 2), 1.5, kind, 1)
        assert math.isclose(g.dist(t1, (0, 0)), 3)
        assert math.isclose(g.dist(t2, (10, 2)), 1.5)
        d = t2 - t1
        # the segment is tangent: perpendicular to both radii
        assert abs(np.dot(d, t1)) < 1e-9
        assert abs(np.dot(d, t2 - np.array([10, 2]))) < 1e-9


def test_convex_hull_ccw():
    h = g.convex_hull([(0, 0), (2, 0), (1, 1), (2, 2), (0, 2)])
    assert len(h) == 4
    assert g.polygon_area(h) > 0


def test_fourbar_lengths():
    A, B = kin.fourbar((0, 0), (80, 0), 30, 90, 60, theta2=60)
    assert math.isclose(g.dist(A, B), 90)
    assert math.isclose(g.dist(B, (80, 0)), 60)


def test_newton_solve_closes_a_loop():
    # four-bar loop closure for theta3, theta4
    L1, L2, L3, L4, t2 = 80, 30, 90, 60, math.radians(60)

    def f(x):
        t3, t4 = x
        return [L2 * math.cos(t2) + L3 * math.cos(t3) - L4 * math.cos(t4) - L1,
                L2 * math.sin(t2) + L3 * math.sin(t3) - L4 * math.sin(t4)]

    t3, t4 = kin.solve(f, [0.3, 1.2])
    A, B = kin.fourbar((0, 0), (L1, 0), L2, L3, L4, 60)
    assert math.isclose(math.degrees(t4) % 360, g.angle_between((L1, 0), B) % 360, abs_tol=1e-6)
