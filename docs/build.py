"""Regenerates the documentation: the gallery images (docs/img/) from the
examples, and the element reference (docs/reference.md) from the
docstrings.

Run from the repository root: python3 docs/build.py
"""
import inspect
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from mechfig.element import REGISTRY  # noqa: E402

IMG = os.path.join(ROOT, "docs", "img")
EXAMPLES = ["fourbar", "double_slider", "quick_return", "free_body", "gearbox", "planetary",
            "belt_rolling", "momentum3d", "exam_bw", "gear_trains_lines", "cam_followers"]

GROUPS = [
    ("Links", ["bar", "plate", "bent", "slotted_bar", "disc", "wheel", "body", "block"]),
    ("Joints and ground", ["pin", "pivot", "slider", "slot", "ground", "bearing", "support"]),
    ("Machine elements", ["spring", "damper", "cylinder", "shaft", "gear", "gear_side", "rack",
                          "belt", "screw", "motor"]),
    ("Annotations", ["text", "point", "number", "vector", "rotation", "angle", "dimension",
                     "line", "curve", "arc", "right_angle", "cog", "axes", "ic", "scale_bar", "callout"]),
    ("3D sketches", ["axes3d", "circle3d", "cylinder3d", "box3d", "rotation3d"]),
    ("Cams", ["cam", "follower"]),
    ("Graphs", ["graph"]),
]


def images():
    os.makedirs(IMG, exist_ok=True)
    env = dict(os.environ, PYTHONPATH=ROOT)
    for e in EXAMPLES:
        subprocess.run([sys.executable, os.path.join(ROOT, "examples", e + ".py"),
                        os.path.join(IMG, e + ".png")], check=True, env=env)
    subprocess.run([sys.executable, os.path.join(ROOT, "examples", "catalog.py"),
                    os.path.join(IMG, "catalog")], check=True, env=env)


def reference():
    lines = ["# Element reference", "",
             "Every element is a method of `Figure` (``fig.bar(...)``) and a class",
             "(``mf.Bar``) that can be added with ``fig.add(...)``. Coordinates are in",
             "model units; sizes given in mm refer to the paper. This file is generated",
             "by `docs/build.py` from the docstrings.", ""]
    done = set()
    for title, names in GROUPS:
        lines += [f"## {title}", ""]
        for n in names:
            cls = REGISTRY[n]
            done.add(n)
            sig = str(inspect.signature(cls.__init__)).replace("(self, ", "(").replace("(self)", "()")
            lines += [f"### `fig.{n}{sig}`", "", f"Class `mf.{cls.__name__}`.", ""]
            doc = inspect.getdoc(cls) or ""
            lines += [doc, ""]
            idoc = inspect.getdoc(cls.__init__)
            if idoc and idoc != inspect.getdoc(object.__init__):
                lines += [idoc, ""]
    missing = sorted(set(REGISTRY) - done)
    if missing:
        raise SystemExit(f"elements missing in docs/build.py GROUPS: {missing}")
    with open(os.path.join(ROOT, "docs", "reference.md"), "w") as f:
        f.write("\n".join(lines).rstrip() + "\n")


if __name__ == "__main__":
    reference()
    if "--no-images" not in sys.argv:
        images()
