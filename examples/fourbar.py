"""Four-bar linkage with labels, angular velocity, an angle and a dimension."""
import sys

import mechfig as mf

O2, O4 = (0, 0), (80, 0)
A, B = mf.kin.fourbar(O2, O4, 30, 90, 60, theta2=60)

fig = mf.Figure(width=75)
fig.pivot(O2, "$O_2$")
fig.pivot(O4, "$O_4$")
fig.bar(O2, A, number=2)
fig.bar(A, B, number=3)
fig.bar(B, O4, number=4)
fig.pin(A, "$A$")
fig.pin(B, "$B$")
fig.angle(O2, 0, A, r"$\theta_2$", radius=7, reference=14)
fig.rotation(O2, r"$\omega_2$", sweep=100, start=80, radius=5)
fig.vector(B, (-14, 8), r"$\vec{v}_B$", kind="velocity")
fig.dimension(O2, O4, "$80$ mm", offset=-9)
fig.save(sys.argv[1] if len(sys.argv) > 1 else "fourbar.pdf")
