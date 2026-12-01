"""Position analysis helpers, so that figures are geometrically exact.

All functions work in model units and degrees.
"""

from __future__ import annotations

import numpy as np

from . import geometry as g


def fourbar(O2, O4, L2: float, L3: float, L4: float, theta2: float, branch: int = 1):
    """Four-bar linkage O2-A-B-O4. Returns (A, B).

    theta2: crank angle (degrees). branch=+1/-1 selects the assembly (B to
    the left/right of the line A->O4).
    """
    A = g.polar(L2, theta2, O2)
    B = g.circle_circle(A, L3, O4, L4, branch)
    return A, B


def slider_crank(O2, L2: float, L3: float, theta2: float, offset: float = 0.0,
                 slide_angle: float = 0.0, branch: int = 1):
    """Slider-crank O2-A-B, with B sliding along the line at distance
    ``offset`` from O2 (to the left of the sliding direction slide_angle).
    Returns (A, B). branch=+1 puts B ahead of A along the slide direction."""
    A = g.polar(L2, theta2, O2)
    u = g.polar(1.0, slide_angle)
    p = g.P(O2) + offset * g.perp(u)
    B = g.line_circle(p, u, A, L3, branch)
    return A, B


def inverted_slider(O2, O4, L2: float, theta2: float):
    """Crank O2-A with A sliding along a link that pivots at O4 (quick
    return, Whitworth). Returns (A, theta4) with theta4 the angle of the
    slotted link O4->A."""
    A = g.polar(L2, theta2, O2)
    return A, g.angle_between(O4, A)


def solve(residual, x0, tol: float = 1e-12, max_iter: int = 50):
    """Newton-Raphson for a system residual(x) = 0 (numerical Jacobian).

    Handy for closing any loop: write the loop equations as a function of
    the unknown angles or distances and give a rough initial guess.
    """
    x = np.asarray(x0, dtype=float).copy()
    for _ in range(max_iter):
        f = np.asarray(residual(x), dtype=float)
        if np.linalg.norm(f) < tol:
            return x
        J = np.empty((f.size, x.size))
        for j in range(x.size):
            h = 1e-7 * max(1.0, abs(x[j]))
            xp = x.copy()
            xp[j] += h
            J[:, j] = (np.asarray(residual(xp), dtype=float) - f) / h
        dx = np.linalg.lstsq(J, -f, rcond=None)[0]
        x += dx
        if np.linalg.norm(dx) < tol:
            return x
    raise RuntimeError("Newton-Raphson did not converge")


def path_of(func, t0: float, t1: float, n: int = 120):
    """Samples func(t) -> point for t in [t0, t1] (coupler curves...)."""
    pts = []
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        try:
            pts.append(g.P(func(t)))
        except ValueError:
            continue
    return pts

