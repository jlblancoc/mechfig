"""Catalog of every symbol of the library (used for the documentation)."""
import sys

import mechfig as mf

out = sys.argv[1] if len(sys.argv) > 1 else "catalog"


def title(fig, p, t):
    fig.text(p, r"\textsf{" + t.replace("_", r"\_") + "}", auto=False, small=True)


# ---------------------------------------------------------------- joints
f = mf.Figure(scale=1.0)
x = 0
for st in ("triangle", "pedestal", "stem"):
    f.pivot((x, 0), style=st)
    f.bar((x, 0), (x + 6, 9))
    title(f, (x, -11), f"pivot {st}")
    x += 26
f.pivot((x, 0), angle=180)
f.bar((x, 0), (x + 6, -9))
title(f, (x, -11), "pivot angle=180")
x += 26
f.pivot((x, 0), angle=-90)
f.bar((x, 0), (x + 9, 5))
title(f, (x, -11), "pivot angle=-90")

y = -34
f.slider((0, y), guide="ground")
f.bar((0, y), (8, y + 9))
title(f, (0, y - 11), "slider ground")
f.slider((26, y), guide="rails")
title(f, (26, y - 11), "slider rails")
f.slider((52, y), guide="rod", angle=30)
title(f, (52, y - 11), "slider rod")
f.bar((70, y - 6), (88, y + 6))
f.slider((79, y), angle=33.7, guide=None)
f.bar((79, y), (85, y - 8))
title(f, (79, y - 11), "collar (on a link)")
f.slotted_bar((98, y - 5), (122, y + 6))
f.pin((112, y + 1.4))
title(f, (110, y - 11), "pin in slot")
f.bar((130, y), (150, y))
f.slider((140, y), guide=None, pin=False)
f.bar((140, y), (140, y + 9))
title(f, (140, y - 11), "collar, rigid (pin=False)")

y = -68
for i, k in enumerate(("pin", "roller", "roller2", "roller3", "fixed", "slider_fixed")):
    f.support((i * 22, y), kind=k)
    if k in ("fixed", "slider_fixed"):
        f.bar((i * 22, y), (i * 22, y + 9), width=1.2)
    title(f, (i * 22, y - 11), "support " + k)

y = -98
for i, k in enumerate(("ball", "plain", "cross")):
    f.shaft((i * 26 - 9, y), (i * 26 + 9, y))
    f.bearing((i * 26, y), kind=k)
    title(f, (i * 26, y - 11), "bearing " + k)
f.ground((78, y - 3), (104, y - 3))
f.disc((90, y + 3), 6, center_pin=True)
title(f, (90, y - 11), "rolling disc")
y = -124
f.slider((0, y), guide="ground", balls=False)
title(f, (0, y - 9), "slider, balls=False")
f.slider((26, y), guide="rails", balls="one")
title(f, (26, y - 9), "rails, balls=\"one\"")
f.bar((44, y - 4), (64, y + 6))
f.slider((54, y + 1), angle=26.6, guide=None, balls=False)
title(f, (54, y - 9), "collar, balls=False")
f.save(out + "_joints.png", dpi=200)

# ---------------------------------------------------------------- links
f = mf.Figure(scale=1.0)
f.plate([(0, 0), (20, 0), (8, 12)], number=3)
f.pin((0, 0)); f.pin((20, 0)); f.pin((8, 12))
title(f, (10, -9), "plate")
f.bent([(32, 0), (44, 0), (52, 10)], number=4)
f.pin((32, 0)); f.pin((52, 10))
title(f, (42, -9), "bent link")
f.body([(64, -2), (78, -4), (84, 6), (74, 13), (62, 8)])
title(f, (73, -9), "body")
f.block((100, 4), 16, 9, angle=10, corner=1.0)
title(f, (100, -9), "block")
y = -32
f.spring((0, y), (24, y))
title(f, (12, y - 9), "spring zigzag")
f.spring((32, y), (56, y), kind="coil")
title(f, (44, y - 9), "spring coil")
f.damper((64, y), (88, y))
title(f, (76, y - 9), "damper")
f.cylinder((96, y - 4), (124, y + 4))
title(f, (110, y - 9), "cylinder")
y = -84
f.gear((10, y), 12, 1.2, phase=90, number=2)
f.gear((10, y + 1.2 * (12 + 18) / 2), 18, 1.2, phase=-90 + 180 / 18, number=3)
title(f, (10, y - 12), "gears (involute)")
f.rack((-4, y - 22), 9, 1.2)
title(f, (10, y - 30), "rack")
f.shaft((40, y), (78, y))
f.gear_side((50, y), 16, 5)
f.gear_side((66, y), 26, 5, internal=True, web=1)
f.bearing((44, y), kind="ball")
title(f, (59, y - 22), "gear side views")
f.shaft((40, y - 44), (78, y - 44), style="line")
f.gear_side((50, y - 44), 16, 0, style="line")
f.gear_side((66, y - 44), 26, 0, internal=True, web=1, style="line")
f.bearing((44, y - 44), kind="ball", shaft=0.6)
title(f, (59, y - 64), "side views, style=\"line\"")
f.disc((94, y), 6, center_pin=True)
f.disc((116, y + 6), 9, center_pin=True)
f.belt([((94, y), 6), ((116, y + 6), 9)])
title(f, (105, y - 14), "belt")
f.screw((92, y - 24), (122, y - 24))
f.motor((128, y - 24))
title(f, (108, y - 30), "screw, motor")
f.save(out + "_links.png", dpi=200)

# ---------------------------------------------------------------- annotations
f = mf.Figure(scale=1.0)
f.bar((0, 0), (20, 10))
f.pin((0, 0), "$A$"); f.pin((20, 10), "$B$")
f.vector((20, 10), (10, 6), r"$\vec{v}_B$", kind="velocity")
f.vector((20, 10), (12, -2), r"$\vec{a}_B$", kind="acceleration")
f.vector((0, 0), (-10, 6), r"$\vec{F}$", kind="force", to=True)
f.vector((10, 5), (-8, -12), r"$\vec{F}_{12}$", kind="reaction", to=True)
f.vector((10, 5), (6, -10), r"$-m\vec{a}_G$", kind="inertia")
f.cog((10, 5), "$G$")
title(f, (12, -16), "vectors")
f.pin((52, 2), "$O$")
f.rotation((52, 2), r"$\omega$", sweep=120)
f.rotation((52, 2), r"$\alpha$", sweep=-100, start=60, radius=7, kind="acceleration")
title(f, (52, -16), "rotations")
f.bar((72, 0), (92, 12))
f.angle((72, 0), 0, (92, 12), r"$\theta$", reference=24, radius=10)
f.dimension((72, 0), (92, 12), "$L$", offset=6)
f.dimension((72, 0), (92, 12), "$d$", kind="horizontal", offset=-6)
title(f, (84, -16), "angle, dimensions")
f.callout((84, 6), "callout", direction="above left", distance=5)
f.ic((106, 6), "$I_{13}$")
f.point((114, 0), "$P$")
f.line((100, -4), (124, 12), style="construction")
f.axes((112, 12), 7)
title(f, (112, -16), "IC, point, axes")
f.save(out + "_annotations.png", dpi=200)
