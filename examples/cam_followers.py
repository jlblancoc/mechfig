"""Disc cam with a translating roller follower, and its displacement,
velocity and acceleration diagrams (mechfig.cams and fig.graph).

Run: python3 examples/cam_followers.py [output.png]
"""
import sys

import numpy as np

import mechfig as mf

out = sys.argv[1] if len(sys.argv) > 1 else "cam_followers.png"

# rise of 20 mm in 120 degrees (cycloidal), dwell, return in 120 (harmonic)
prog = mf.Program([("C5", 120, 20), ("dwell", 60, 0), ("H6", 120, 20), ("dwell", 60, 0)])
rb, rf = 30.0, 7.0
pitch, profile = mf.cams.translating_follower_curves(prog, rb, rf)

fig = mf.Figure(width=150)
th0 = 50.0                                  # cam angle of the drawing
fig.cam((0, 0), profile, angle=th0, number=2, base_circle=rb, pitch=pitch)
y = prog(th0)[0]
fig.follower((0, rb + rf + y), kind="roller", radius=rf, length=58, number=3)
fig.pivot((0, 0), ground=False)
fig.rotation((0, 0), r"$\omega$", start=200, sweep=70, radius=9)

# displacement diagram
th = np.linspace(0, 360, 721)
s, v, a = prog(th)[:3]
gr = fig.graph((95, 30), (100, 30), (0, 360), (0, 22), xlabel=r"$\theta$", ylabel=r"$s$",
               xticks=prog.breaks(), xticklabels=[f"${b:g}^\\circ$" for b in prog.breaks()],
               yticks=[20])
gr.plot(th, s)
for k, (n, b, _) in enumerate(prog.segments):
    a0 = prog.breaks()[k]
    gr.vline(a0 + b, y=(0, 22))
gr2 = fig.graph((95, -30), (100, 40), (0, 360), (-1.2, 1.2), xlabel=r"$\theta$",
                ylabel=r"$s'$, $s''$", x_axis_at=0.0)
gr2.plot(th, v / np.abs(v).max(), color="velocity", label=r"$s'$", label_at=60.0, label_dir=90)
gr2.plot(th, a / np.abs(a).max(), color="acceleration", label=r"$s''$", label_at=200.0,
         label_dir=270)
fig.save(out)
print(out)
