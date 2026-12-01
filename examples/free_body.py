"""Free body diagram of a coupler link: reactions, inertia force and
moment, and the weight (d'Alembert)."""
import sys

import mechfig as mf

A, B, G = (0, 0), (60, 25), (30, 12.5)
fig = mf.Figure(width=62)
fig.bar(A, B)
fig.pin(A, "$A$", label_dir="below")
fig.pin(B, "$B$", label_dir="above")
fig.cog(G, "$G_3$")
fig.vector(A, (6, 15), r"$\vec{F}_{23}$", kind="reaction", to=True)
fig.vector(B, (8, -15), r"$\vec{F}_{43}$", kind="reaction", to=True)
fig.vector(G, (-16, 6), r"$-m_3\vec{a}_{G_3}$", kind="inertia")
fig.vector(G, (0, -14), r"$m_3\vec{g}$", kind="force")
fig.rotation(G, r"$-I_{G_3}\alpha_3$", sweep=-110, start=150, radius=6.5, kind="inertia")
fig.save(sys.argv[1] if len(sys.argv) > 1 else "free_body.pdf")
