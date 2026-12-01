"""Gear trains drawn as lines (Avello's style): each gear is a line along
its diameter with short ticks at its ends. Left: a recurrent two-stage
gearbox; right: a planetary train in half section."""
import sys

import mechfig as mf

th = mf.Theme.book().copy(train_style="line")
fig = mf.Figure(theme=th, width=110)

# recurrent gearbox (same data as gearbox.py, module in mm)
m1, m2 = 2.0, 3.0
r1, r2, r3, r4 = m1 * 18 / 2, m1 * 54 / 2, m2 * 20 / 2, m2 * 36 / 2
a = r1 + r2
fig.shaft((-12, 0), (26, 0), label="Ent.", label_at="a")
fig.shaft((64, 0), (102, 0), label="Sal.")
fig.shaft((8, a), (82, a))
fig.gear_side((20, 0), 2 * r1, 0, label="$Z_1$", label_dir="below")
fig.gear_side((20, a), 2 * r2, 0, label="$Z_2$")
fig.gear_side((70, a), 2 * r3, 0, label="$Z_3$")
fig.gear_side((70, 0), 2 * r4, 0, label="$Z_4$", label_dir="below")
for x in (5, 85):
    fig.bearing((x, 0), shaft=0.6)
    fig.bearing((x, a), shaft=0.6)

# planetary train in half section
x0 = 178
Zs, Zp = 20, 14
rs, rp = 1.5 * Zs / 2, 1.5 * Zp / 2
rr = rs + 2 * rp
yp = rs + rp
fig.shaft((x0 - 10, 0), (x0 + 30, 0), label=r"$\omega_S$")
fig.gear_side((x0, 0), 2 * rs, 0, half=True, label="$S$", label_pos="side")
fig.gear_side((x0, yp), 2 * rp, 0, label="$P$", label_pos="side")
fig.gear_side((x0, 0), 2 * rr, 0, internal=True, half=True, web=1, label="$C$", label_pos="side")
fig.shaft((x0 - 12, yp), (x0 + 3, yp))
fig.shaft((x0 - 12, yp), (x0 - 12, 3), )
fig.shaft((x0 - 12, 3), (x0 - 30, 3), label="$L$", label_at="b")
fig.save(sys.argv[1] if len(sys.argv) > 1 else "gear_trains_lines.pdf")
