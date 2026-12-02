import numpy as np
import pytest

import mechfig as mf
from mechfig import cams


@pytest.mark.parametrize("name", [n for n in cams.SEGMENTS if n != "dwell"])
def test_segments_go_from_level_to_level(name):
    _, rises = cams.SEGMENTS[name]
    y0 = cams.segment(name, 0.0, 1.0, 1.0)[0]
    y1 = cams.segment(name, 1.0, 1.0, 1.0)[0]
    assert y0 == pytest.approx(0.0 if rises else 1.0, abs=1e-4)
    assert y1 == pytest.approx(1.0 if rises else 0.0, abs=1e-4)


@pytest.mark.parametrize("name", [n for n in cams.SEGMENTS if n != "dwell"])
def test_segment_derivatives_match_finite_differences(name):
    beta, L = np.radians(80.0), 15.0
    phi = np.linspace(0.05, beta - 0.05, 50)
    h = 1e-6
    for k in range(3):
        f = lambda x: cams.segment(name, x, beta, L)[k]       # noqa: E731
        d_num = (f(phi + h) - f(phi - h)) / (2 * h)
        d = cams.segment(name, phi, beta, L)[k + 1]
        assert np.allclose(d, d_num, rtol=1e-4, atol=1e-4 * L / beta ** (k + 1))


def test_boundary_values_of_the_table():
    # C1 starts with zero velocity and acceleration, ends with v = 2L/beta
    y, v, a, _ = cams.segment("C1", np.array([0.0, 1.0]), 1.0, 1.0)
    assert v == pytest.approx([0.0, 2.0])
    assert a == pytest.approx([0.0, 0.0], abs=1e-12)
    # the polynomial rise P1 starts at rest with zero acceleration and ends
    # at rest with a deceleration of 5.27 L/beta^2 (P2 is its mirror image)
    y, v, a, _ = cams.segment("P1", np.array([0.0, 1.0]), 1.0, 1.0)
    assert v == pytest.approx([0.0, 0.0], abs=1e-3)
    assert a == pytest.approx([0.0, -5.2683], abs=1e-3)
    y, v, a, _ = cams.segment("P2", np.array([0.0, 1.0]), 1.0, 1.0)
    assert a == pytest.approx([-5.2683, 0.0], abs=1e-3)


def test_program_levels_and_values():
    prog = mf.Program([("C5", 120, 20), ("dwell", 60, 0), ("H6", 120, 20), ("dwell", 60, 0)])
    assert prog.levels() == [0, 20, 20, 0, 0]
    y = prog(np.array([0.0, 60.0, 150.0, 240.0, 330.0]))[0]
    assert y == pytest.approx([0.0, 10.0, 20.0, 10.0, 0.0])
    with pytest.raises(ValueError):
        mf.Program([("C5", 100, 1)])


def test_roller_profile_is_at_roller_radius_from_pitch_curve():
    prog = mf.Program([("C5", 150, 12), ("dwell", 30, 0), ("C6", 150, 12), ("dwell", 30, 0)])
    pitch, prof = cams.translating_follower_curves(prog, 25.0, 5.0, e=3.0)
    d = np.min(np.linalg.norm(pitch[:, None, :] - prof[None, :, :], axis=2), axis=1)
    assert d == pytest.approx(5.0, rel=2e-2)
    # the profile is inside the pitch curve, and touches the base circle
    assert np.min(np.linalg.norm(prof, axis=1)) == pytest.approx(25.0, rel=1e-3)


def test_flat_face_profile_touches_base_circle():
    prog = mf.Program([("H5", 180, 10), ("H6", 180, 10)])
    prof, x = cams.flat_face_profile(prog, 30.0)
    assert np.min(np.linalg.norm(prof, axis=1)) == pytest.approx(30.0, rel=1e-3)
    assert np.max(np.abs(x)) == pytest.approx(10 * np.pi / 2 / np.pi, rel=1e-2)


def test_pressure_angle_of_a_centered_follower_is_zero_in_dwells():
    prog = mf.Program([("C5", 120, 20), ("dwell", 60, 0), ("H6", 120, 20), ("dwell", 60, 0)])
    th, a = cams.pressure_angle(prog, 30.0, 7.0)
    assert np.all(np.abs(a[(th > 125) & (th < 175)]) < 1e-9)
    assert np.max(a) > 10.0
