"""Quick return mechanism (inverted slider-crank): crank O2-A, slider A on
the rocker O4-B, with the angular velocity and the Coriolis acceleration."""
import sys

import mechfig as mf

O2, O4 = (0, 60), (0, 0)
A, th4 = mf.kin.inverted_slider(O2, O4, 30, 25)
B = mf.geometry.polar(110, th4, O4)

fig = mf.Figure(width=60)
fig.pivot(O4, "$O_4$")
fig.pivot(O2, "$O_2$", style="pedestal")
fig.bar(O4, B, number=4)
fig.bar(O2, A, number=2)
fig.slider(A, angle=th4, guide=None, number=3)
fig.pin(B, "$B$")
fig.text(A, "$A$", direction="left")
fig.rotation(O2, r"$\omega_2$", sweep=110, start=60, radius=5.5)
fig.vector(A, mf.geometry.polar(16, th4 + 90), r"$\vec{a}^{\,\mathrm{cor}}_{A}$", kind="acceleration")
fig.angle(O4, 0, B, r"$\theta_4$", radius=10, reference=18)
fig.save(sys.argv[1] if len(sys.argv) > 1 else "quick_return.pdf")
