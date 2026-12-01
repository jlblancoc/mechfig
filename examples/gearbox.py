"""Gear train schematic: a two-stage recurrent gearbox (input and output
on the same axis)."""
import sys

import mechfig as mf

m1, m2 = 2.0, 3.0
Z1, Z2, Z3, Z4 = 18, 54, 20, 36
r1, r2, r3, r4 = m1 * Z1 / 2, m1 * Z2 / 2, m2 * Z3 / 2, m2 * Z4 / 2
a = r1 + r2                       # center distance
fig = mf.Figure(width=80)
y0, y1 = 0, a
x1, x4 = 20, 70                   # gear positions along the shafts
# housing
fig.block((45, a / 2), 80, a + r2 + r4 + 14, fill="none")
fig.shaft((-12, y0), (x1 + 6, y0), label="Ent.", label_at="a")
fig.shaft((x4 - 6, y0), (102, y0), label="Sal.")
fig.shaft((8, y1), (82, y1))
fig.gear_side((x1, y0), 2 * r1, 8, label="$Z_1$", label_dir="below")
fig.gear_side((x1, y1), 2 * r2, 8, label="$Z_2$")
fig.gear_side((x4, y1), 2 * r3, 10, label="$Z_3$")
fig.gear_side((x4, y0), 2 * r4, 10, label="$Z_4$", label_dir="below")
for x in (5, 85):
    fig.bearing((x, y0), ground=False)
    fig.bearing((x, y1), ground=False)
fig.dimension((-10, y0), (-10, y1), "$a$", offset=6, kind="vertical")
fig.save(sys.argv[1] if len(sys.argv) > 1 else "gearbox.pdf")
