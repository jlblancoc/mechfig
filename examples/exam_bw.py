"""The four-bar linkage in the black and white "lines" theme, for exams."""
import sys

import mechfig as mf

O2, O4 = (0, 0), (80, 0)
A, B = mf.kin.fourbar(O2, O4, 30, 90, 60, theta2=60)
th = mf.Theme.lines()
th.colors.update(mf.Theme.bw().colors)
fig = mf.Figure(theme=th, width=70)
fig.pivot(O2, "$O_2$")
fig.pivot(O4, "$O_4$")
fig.bar(O2, A, label="$L_2$")
fig.bar(A, B, label="$L_3$")
fig.bar(B, O4, label="$L_4$")
fig.pin(A, "$A$")
fig.pin(B, "$B$")
fig.rotation(O2, r"$\omega_2$", sweep=100, start=100, radius=5)
fig.dimension(O2, O4, "$L_1$", offset=-9, gap=6)
fig.save(sys.argv[1] if len(sys.argv) > 1 else "exam_bw.pdf")
