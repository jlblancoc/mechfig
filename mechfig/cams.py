"""Disc cams: follower displacement laws (the standard segments of the cam
design tables), displacement programs made of segments, cam profiles for
translating followers (roller, knife edge and flat face), and the elements
that draw a cam and its follower.

Angles of the cam are in degrees in the public API; the derivatives of
the displacement are taken with respect to the cam angle in radians, so
that the follower velocity is ``y' * omega``.
"""

from __future__ import annotations

import math

import numpy as np

from . import geometry as g
from . import symbols as sym
from .element import Element, register
from .links import _link_style, inside_number
from .primitives import Z_LINK, Style

# ---------------------------------------------------------------------------
# Segments of displacement laws. Each function takes u = phi / beta in
# [0, 1] and returns (y, y', y'', y''') for L = 1 and beta = 1; the
# scaling is y = L f, y' = L f' / beta, y'' = L f'' / beta^2...
# Falling segments go from 1 to 0 (the table gives the height over the
# lower level).
# ---------------------------------------------------------------------------

PI = math.pi
_P1 = {3: 6.09755, 5: -20.78040, 6: 26.73155, 7: -13.60965, 8: 2.56095}
_P2 = {0: 1.0, 2: -2.63415, 5: 2.78055, 6: 3.17060, 7: -6.87795, 8: 2.56095}


def _poly(c, u):
    y = sum(a * u ** k for k, a in c.items())
    d1 = sum(k * a * u ** (k - 1) for k, a in c.items() if k >= 1)
    d2 = sum(k * (k - 1) * a * u ** (k - 2) for k, a in c.items() if k >= 2)
    d3 = sum(k * (k - 1) * (k - 2) * a * u ** (k - 3) for k, a in c.items() if k >= 3)
    return y, d1, d2, d3


def _c1(u):
    return u - np.sin(PI * u) / PI, 1 - np.cos(PI * u), PI * np.sin(PI * u), PI ** 2 * np.cos(PI * u)


def _c2(u):
    return u + np.sin(PI * u) / PI, 1 + np.cos(PI * u), -PI * np.sin(PI * u), -PI ** 2 * np.cos(PI * u)


def _neg(f):
    """Falling segment mirrored from a rising one: 1 - f(u)."""
    def h(u):
        y, d1, d2, d3 = f(u)
        return 1 - y, -d1, -d2, -d3
    return h


def _c5(u):
    a = 2 * PI * u
    return u - np.sin(a) / (2 * PI), 1 - np.cos(a), 2 * PI * np.sin(a), 4 * PI ** 2 * np.cos(a)


def _h1(u):
    a = PI * u / 2
    return 1 - np.cos(a), PI / 2 * np.sin(a), PI ** 2 / 4 * np.cos(a), -PI ** 3 / 8 * np.sin(a)


def _h2(u):
    a = PI * u / 2
    return np.sin(a), PI / 2 * np.cos(a), -PI ** 2 / 4 * np.sin(a), -PI ** 3 / 8 * np.cos(a)


def _h5(u):
    a = PI * u
    return (1 - np.cos(a)) / 2, PI / 2 * np.sin(a), PI ** 2 / 2 * np.cos(a), -PI ** 3 / 2 * np.sin(a)


def _uniform(u):
    z = np.zeros_like(u)
    return u, np.ones_like(u), z, z


def _acc(u):
    """Constant acceleration from rest (half of a parabolic rise)."""
    z = np.zeros_like(u)
    return u ** 2, 2 * u, 2 * np.ones_like(u), z


def _dec(u):
    """Constant deceleration to rest."""
    z = np.zeros_like(u)
    return 2 * u - u ** 2, 2 - 2 * u, -2 * np.ones_like(u), z


SEGMENTS = {
    # name: (function, rises)
    "P1": (lambda u: _poly(_P1, u), True),
    "P2": (lambda u: _poly(_P2, u), False),
    "C1": (_c1, True), "C2": (_c2, True),
    "C3": (_neg(_c1), False), "C4": (_neg(_c2), False),
    "C5": (_c5, True), "C6": (_neg(_c5), False),
    "H1": (_h1, True), "H2": (_h2, True),
    "H3": (_neg(_h1), False), "H4": (_neg(_h2), False),
    "H5": (_h5, True), "H6": (_neg(_h5), False),
    "U+": (_uniform, True), "U-": (_neg(_uniform), False),
    "A+": (_acc, True), "D+": (_dec, True),
    "A-": (_neg(_acc), False), "D-": (_neg(_dec), False),
    "dwell": (None, True),
}
"""Displacement segments. P1, P2: eighth-order polynomial rise and return;
C1-C6: cycloidal (C1, C2 half rises starting and ending with zero
velocity, C3, C4 half returns, C5 full rise, C6 full return); H1-H6:
harmonic (H1, H2 quarter-wave rises, H3, H4 quarter-wave returns, H5 full
rise, H6 full return); U+/U-: constant velocity; A+/D+: constant
acceleration from rest / deceleration to rest (rise), A-/D-: the same in a
return; "dwell": the follower at rest."""


def segment(name: str, phi, beta: float, L: float):
    """(y, y', y'', y''') of segment ``name`` at phi in [0, beta] (radians):
    y measured from the lower level of the segment, derivatives with
    respect to the cam angle in radians."""
    f, _ = SEGMENTS[name]
    phi = np.asarray(phi, dtype=float)
    if f is None:
        z = np.zeros_like(phi)
        return z, z, z, z
    y, d1, d2, d3 = f(phi / beta)
    return L * y, L * d1 / beta, L * d2 / beta ** 2, L * d3 / beta ** 3


class Program:
    """Displacement program of a cam: a list of segments (name, beta in
    degrees, L) covering 360 degrees. The level starts at y0 and each
    segment rises or falls by its L (dwells have L = 0)."""

    def __init__(self, segments, y0: float = 0.0):
        self.segments = [(n, float(b), float(L)) for n, b, L in segments]
        self.y0 = y0
        if abs(sum(b for _, b, _ in self.segments) - 360.0) > 1e-6:
            raise ValueError("the segments must add up to 360 degrees")

    def breaks(self) -> list:
        """Start angles of the segments (degrees) and 360."""
        out, a = [0.0], 0.0
        for _, b, _ in self.segments:
            a += b
            out.append(a)
        return out

    def levels(self) -> list:
        """Follower level at each break."""
        out, y = [self.y0], self.y0
        for n, _, L in self.segments:
            if n != "dwell":
                y += L if SEGMENTS[n][1] else -L
            out.append(y)
        return out

    def __call__(self, theta_deg):
        """(y, y', y'', y''') at the cam angles theta_deg (degrees; derivatives
        per radian)."""
        th = np.mod(np.asarray(theta_deg, dtype=float), 360.0)
        out = [np.zeros_like(th) for _ in range(4)]
        a0, y = 0.0, self.y0
        for n, b, L in self.segments:
            m = (th >= a0) & (th < a0 + b) if a0 + b < 360.0 else (th >= a0)
            rises = SEGMENTS[n][1]
            base = y if (rises or n == "dwell") else y - L
            v = segment(n, np.radians(th[m] - a0), math.radians(b), L)
            out[0][m] = base + v[0]
            for k in (1, 2, 3):
                out[k][m] = v[k]
            if n != "dwell":
                y += L if rises else -L
            a0 += b
        return tuple(out)


# ---------------------------------------------------------------------------
# Profiles (cam frame, center at the origin, model units)
# ---------------------------------------------------------------------------

def _rot(p, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.stack([c * p[:, 0] - s * p[:, 1], s * p[:, 0] + c * p[:, 1]], axis=1)


def translating_follower_curves(s, rb: float, rf: float = 0.0, e: float = 0.0, ccw: bool = True,
                                n: int = 720, follower_angle: float = 90.0):
    """Pitch curve and profile of a disc cam with a translating roller
    follower (knife edge if rf = 0) whose axis points along
    ``follower_angle`` (degrees) at offset e from the cam center.

    s: function of the cam angle (degrees) giving the displacement, or a
    ``Program``. rb: base circle radius (of the profile). The cam turns
    counterclockwise (ccw) or clockwise. Returns (pitch, profile): arrays
    of points in the cam frame at cam angle 0, in model units.
    """
    th = np.linspace(0.0, 360.0, n, endpoint=False)
    y = s(th)[0] if isinstance(s, Program) else np.asarray(s(th), dtype=float)
    rp = rb + rf
    if abs(e) >= rp:
        raise ValueError("the offset must be smaller than the prime circle radius")
    s0 = math.sqrt(rp ** 2 - e ** 2)
    # follower along +y in the fixed frame, then turned to follower_angle
    pts = np.stack([np.full_like(th, e), s0 + y], axis=1)
    pts = _rot(pts, follower_angle - 90.0)
    sgn = -1.0 if ccw else 1.0
    pitch = np.array([_rot(p[None, :], sgn * t)[0] for p, t in zip(pts, th)])
    if rf <= 0:
        return pitch, pitch.copy()
    return pitch, _offset_closed(pitch, -rf)


def flat_face_profile(s, rb: float, ccw: bool = True, n: int = 720, follower_angle: float = 90.0):
    """Profile of a disc cam with a centered translating flat-faced follower
    (face perpendicular to its axis). Returns the points of the profile and
    the contact offset x = y' (model units per radian) along the face."""
    th = np.linspace(0.0, 360.0, n, endpoint=False)
    if isinstance(s, Program):
        y, d1 = s(th)[:2]
    else:
        y = np.asarray(s(th), dtype=float)
        d1 = np.gradient(y, np.radians(th[1] - th[0]))
    x = d1 if ccw else -d1
    pts = _rot(np.stack([x, rb + y], axis=1), follower_angle - 90.0)
    sgn = -1.0 if ccw else 1.0
    prof = np.array([_rot(p[None, :], sgn * t)[0] for p, t in zip(pts, th)])
    return prof, x


def _offset_closed(pts, d: float):
    """Closed curve offset by d (positive: outwards)."""
    t = np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    nrm = np.stack([t[:, 1], -t[:, 0]], axis=1)     # right of the tangent
    area = 0.5 * np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
    if area < 0:          # clockwise curve: the right side is the inside
        nrm = -nrm
    return pts + d * nrm


def pressure_angle(s, rb: float, rf: float = 0.0, e: float = 0.0, ccw: bool = True, n: int = 720):
    """Pressure angle (degrees) of a translating roller or knife-edge
    follower along the cycle: tan(alpha) = (y' - e) / (s0 + y), with the
    sign convention of a counterclockwise cam (for a clockwise cam the
    offset changes sign). Returns (theta, alpha)."""
    th = np.linspace(0.0, 360.0, n, endpoint=False)
    if isinstance(s, Program):
        y, d1 = s(th)[:2]
    else:
        y = np.asarray(s(th), dtype=float)
        d1 = np.gradient(y, np.radians(th[1] - th[0]))
    ee = e if ccw else -e
    s0 = math.sqrt((rb + rf) ** 2 - e ** 2)
    return th, np.degrees(np.arctan2(d1 - ee, s0 + y))


# ---------------------------------------------------------------------------
# Elements
# ---------------------------------------------------------------------------

@register("cam")
class Cam(Element):
    """Disc cam: the closed ``profile`` (points in the cam frame, model
    units, from the functions of ``mechfig.cams``) drawn around ``center``
    turned by ``angle`` degrees, with its shaft. base_circle, prime_circle:
    radii of the base and prime circles drawn as construction lines;
    pitch: points of the pitch curve, drawn as a center line."""

    def __init__(self, center, profile, angle=0.0, number=None, fill=None, shaft=True,
                 base_circle=None, prime_circle=None, pitch=None, z=None):
        self.c = g.P(center)
        self.profile = np.asarray(profile, dtype=float)
        self.angle, self.number, self.fill, self.shaft = float(angle), number, fill, shaft
        self.base_circle, self.prime_circle = base_circle, prime_circle
        self.pitch = None if pitch is None else np.asarray(pitch, dtype=float)
        self.z = z

    def _place(self, ctx, pts):
        return [ctx.T(self.c + q) for q in _rot(pts, self.angle)]

    def build(self, ctx):
        th = ctx.theme
        z = (Z_LINK if self.z is None else self.z) + ctx.next_order()
        p = ctx.path(_link_style(ctx, self.fill), z=z)
        p.polyline(self._place(ctx, self.profile), closed=True)
        p.body = True
        c = ctx.T(self.c)
        cons = Style(stroke="construction", width=th.lw_thin, dash="dashed", cap="butt")
        for r in (self.base_circle, self.prime_circle):
            if r:
                ctx.path(cons, z=z + 2e-4, obstacle=False).circle(c, ctx.L(r))
        if self.pitch is not None:
            st = Style(stroke="construction", width=th.lw_thin, dash="dashdot", cap="butt")
            ctx.path(st, z=z + 3e-4, obstacle=False).polyline(self._place(ctx, self.pitch), closed=True)
        if self.shaft:
            ctx.path(Style(stroke="ink", width=th.lw_normal, fill=th.slider_fill), z=z + 4e-4).circle(
                c, 1.8 * th.pin_radius)
            sym.pin(ctx, c, z=z + 5e-4)
        if self.number is not None:
            r = 0.5 * float(np.min(np.linalg.norm(self.profile, axis=1)))
            inside_number(ctx, self.number, c + ctx.L(r) * g.polar(1.0, self.angle + 60.0), ctx.L(r))


@register("follower")
class Follower(Element):
    """Translating cam follower. ``p`` is the roller center (kind="roller"),
    the tip (kind="knife"), the center of the face (kind="flat") or the
    center of the curved face (kind="mushroom"); the stem goes from p
    along ``angle`` degrees with model length ``length``. radius: roller
    or face curvature radius; face: width of the flat face (model units).
    guide: draws a guide (two hatched walls) around the stem at
    ``guide_at`` (fraction of the length)."""

    def __init__(self, p, angle=90.0, kind="roller", length=30.0, radius=None, face=None,
                 guide=True, guide_at=0.62, number=None, z=None):
        if kind not in ("roller", "knife", "flat", "mushroom"):
            raise ValueError(f"unknown follower kind {kind!r}")
        self.p, self.angle, self.kind, self.length = g.P(p), float(angle), kind, float(length)
        self.radius, self.face, self.guide, self.guide_at = radius, face, guide, guide_at
        self.number, self.z = number, z

    def build(self, ctx):
        th = ctx.theme
        z = (Z_LINK if self.z is None else self.z) + 5 + ctx.next_order()
        u = g.polar(1.0, self.angle)
        v = g.perp(u)
        p = ctx.T(self.p)
        L = ctx.L(self.length)
        w = 0.8 * th.link_width
        st = _link_style(ctx, None)
        start = 0.0
        if self.kind == "roller":
            start = ctx.L(self.radius or 0.15 * self.length) * 0.4
        elif self.kind == "knife":
            hk = 2.2 * w
            ctx.path(st, z=z).polyline([p, p + hk * u + w / 2 * v, p + hk * u - w / 2 * v], closed=True)
            start = hk
        elif self.kind == "flat":
            fw = ctx.L(self.face) if self.face else 5.0 * w
            t = 0.55 * w
            sym.rect(ctx.path(st, z=z + 1e-4), p + t / 2 * u, fw, t, self.angle - 90.0)
            start = t
        elif self.kind == "mushroom":
            # spherical cap: an arc of radius r closed by its chord
            r = ctx.L(self.radius or 0.3 * self.length)
            half = math.degrees(math.asin(min(1.0, 2.4 * w / r)))
            cc = p + r * u
            a0 = self.angle + 180.0 - half
            pts = g.arc_points(cc, r, a0, a0 + 2 * half, 2.0)
            ctx.path(st, z=z + 1e-4).polyline(pts, closed=True)
            start = r * (1.0 - math.cos(math.radians(half)))
        a, b = p + start * u, p + L * u
        sym.rect(ctx.path(st, z=z), 0.5 * (a + b), g.dist(a, b), w, self.angle)
        if self.kind == "roller":
            r = ctx.L(self.radius or 0.15 * self.length)
            ctx.path(_link_style(ctx, None), z=z + 2e-4).circle(p, r)
            sym.pin(ctx, p, z=z + 3e-4)
        if self.guide:
            gc = p + self.guide_at * L * u
            gl = min(0.3 * L, 9.0)
            gap = w / 2 + 0.35
            for side in (1, -1):
                q0 = gc - gl / 2 * u + side * gap * v
                q1 = gc + gl / 2 * u + side * gap * v
                sym.hatching(ctx, q0, q1, side=side, z=z - 1)
        if self.number is not None:
            inside_number(ctx, self.number, p + 0.8 * L * u, w)
