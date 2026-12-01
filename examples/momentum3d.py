"""Particle with position, velocity and linear momentum (3D sketch)."""
import sys

import mechfig as mf

pr = mf.Oblique()
fig = mf.Figure(scale=1.0)
fig.axes3d(pr, length=26)
O = pr(0, 0, 0)
m = pr(4, 16, 14)
fig.vector(O, m - O, r"$\vec{r}$", kind="generic", label_at="middle")
fig.point(m, "$m$", label_dir="above")
fig.vector(m, (11, -9.2), r"$\vec{p}=m\vec{v}$", kind="force")
fig.vector(m, (6, -5), r"$\vec{v}$", kind="velocity", label_dir="above right")
fig.text(O, "$O$", direction="left")
fig.save(sys.argv[1] if len(sys.argv) > 1 else "momentum3d.pdf")
