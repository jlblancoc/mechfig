"""Pulleys with a belt, and a wheel that rolls on the ground pushed by a
link (a degree of freedom exercise)."""
import sys

import mechfig as mf

fig = mf.Figure(width=80)
c1, c2 = (0, 0), (40, -6)
fig.disc(c1, 11, number=2)
fig.disc(c2, 6, number=3)
fig.belt([(c1, 11), (c2, 6)])
fig.pivot(c1, front=True)
fig.pivot(c2, front=True)
fig.bar(c2, (62, 2), number=4)
fig.pin((62, 2))
fig.disc((72, -9), 7, center_pin=True, number=5)
fig.bar((62, 2), (72, -9))
fig.ground((58, -16), (86, -16))
fig.callout((72, -16), "rodadura", direction="below right")
fig.save(sys.argv[1] if len(sys.argv) > 1 else "belt_rolling.pdf")
