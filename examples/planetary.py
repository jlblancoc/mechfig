"""Planetary gear train in half section: sun S, planet P, ring C and
carrier L (the arm), as drawn in gear train schematics."""
import sys

import mechfig as mf

Zs, Zp = 20, 14
Zr = Zs + 2 * Zp
rs, rp, rr = Zs / 2, Zp / 2, Zr / 2
yp = rs + rp
fig = mf.Figure(width=60)
fig.shaft((-6, 0), (26, 0), label=r"$\omega_S$", label_at="b")
fig.gear_side((0, 0), 2 * rs, 5, half=True, label="$S$", fill="sunfill", label_pos="side")
fig.gear_side((0, yp), 2 * rp, 5, label="$P$", fill="planetfill", label_pos="side")
fig.gear_side((0, 0), 2 * rr, 5, internal=True, half=True, web=1, label="$C$", label_pos="side")
fig.shaft((-6, yp), (4, yp), center_line=False)
# carrier (arm) on a hollow shaft around the sun shaft
fig.bent([(-6, yp), (-10, yp), (-10, 2.4), (-26, 2.4)], width=1.4)
fig.text((-10, yp / 2), "$L$", direction="left")
fig.theme.colors["sunfill"] = (229, 238, 247)
fig.theme.colors["planetfill"] = (253, 240, 226)
fig.save(sys.argv[1] if len(sys.argv) > 1 else "planetary.pdf")
