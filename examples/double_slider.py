"""Double slider with two bars (Avello, problem 4.3): point 1 slides on a
vertical guide, point 3 on a horizontal one."""
import sys

import mechfig as mf

P1, P2, P3 = (0, 1), (1, 1), (0, 0)
fig = mf.Figure(width=48)
fig.slider(P1, angle=90, guide="ground", side=1, extent=(0.45, 0.45))
fig.slider(P3, angle=0, guide="ground", extent=(0.4, 1.2))
fig.bar(P1, P2, label="$L=1$")
fig.bar(P3, P2)
fig.pin(P2, "$2$")
fig.text(P1, "$1$", direction="above right")
fig.text(P3, "$3$", direction="above left")
fig.angle(P3, 0, P2, r"$45^\circ$", radius=9, reference=14)
fig.vector(P1, angle=90, length=7, label=r"$\vec{v}_1$", kind="velocity", offset=0)
fig.vector(P3, angle=0, length=7, label=r"$\vec{v}_3$", kind="velocity")
fig.save(sys.argv[1] if len(sys.argv) > 1 else "double_slider.pdf")
