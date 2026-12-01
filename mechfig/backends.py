"""Output backends: TikZ code, and PDF/PNG/SVG through a standalone LaTeX
document (pdfLaTeX, then pdftoppm or pdftocairo)."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile

from .primitives import DASHES, Label, Path


def _n(x: float) -> str:
    s = f"{x:.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _pt(p) -> str:
    return f"({_n(p[0])},{_n(p[1])})"


def _color_name(name: str) -> str:
    return "mf" + "".join(ch for ch in name if ch.isalnum())


class TikzWriter:
    def __init__(self, theme):
        self.theme = theme
        self.used_colors: set[str] = set()

    def col(self, name: str | None) -> str:
        if name is None:
            return "none"
        if name in self.theme.colors:
            self.used_colors.add(name)
            return _color_name(name)
        # an xcolor expression such as "linkfill!80!black": map the theme
        # colors it mentions
        parts = name.split("!")
        for i, p in enumerate(parts):
            if p in self.theme.colors:
                self.used_colors.add(p)
                parts[i] = _color_name(p)
        return "!".join(parts)

    def path(self, p: Path) -> str:
        st = p.style
        opts = []
        if st.stroke:
            opts.append(f"draw={self.col(st.stroke)}")
            opts.append(f"line width={_n(st.width)}pt")
            if st.cap != "butt":
                opts.append(f"line cap={st.cap}")
            if st.join != "miter":
                opts.append(f"line join={st.join}")
            if st.dash:
                opts.append(f"dash pattern={DASHES.get(st.dash, st.dash)}")
            if st.opacity < 1:
                opts.append(f"draw opacity={_n(st.opacity)}")
        if st.fill:
            opts.append(f"fill={self.col(st.fill)}")
            if st.fill_opacity < 1:
                opts.append(f"fill opacity={_n(st.fill_opacity)}")
        parts = []
        for op in p.ops:
            k = op[0]
            if k == "M":
                parts.append(_pt(op[1]))
            elif k == "L":
                parts.append("-- " + _pt(op[1]))
            elif k == "A":
                _, c, r, a0, a1 = op
                parts.append(f"arc[start angle={_n(a0)}, end angle={_n(a1)}, radius={_n(r)}mm]")
            elif k == "C":
                parts.append(f".. controls {_pt(op[1])} and {_pt(op[2])} .. {_pt(op[3])}")
            elif k == "Z":
                parts.append("-- cycle")
            elif k == "O":
                parts.append(f"{_pt(op[1])} circle[radius={_n(op[2])}mm]")
        body = " ".join(parts)
        return f"\\path[{', '.join(opts)}] {body};"

    def label(self, lab: Label, font: str) -> str:
        w, h = lab.size
        c = lab.center
        out = []
        if lab.frame == "circle":
            out.append(f"\\path[draw={self.col('ink')}, line width=0.45pt, fill={self.col('white')}] "
                       f"{_pt(c)} circle[radius={_n(lab.frame_radius)}mm];")
        opts = ["inner sep=0pt", "outer sep=0pt", "anchor=center",
                f"text={self.col(lab.color)}", f"font={font}{lab.font}"]
        if lab.rotate:
            opts.append(f"rotate={_n(lab.rotate)}")
        if lab.background:
            opts.append(f"fill={self.col(lab.background)}")
        # the node (text height + depth) is centered on the box
        out.append(f"\\node[{', '.join(opts)}] at {_pt(c)} {{{lab.tex}}};")
        return "\n".join(out)

    def document(self, items, font: str) -> str:
        body = []
        for it in items:
            if isinstance(it, Path):
                body.append(self.path(it))
            else:
                body.append(self.label(it, font))
        head = ["\\begin{tikzpicture}[x=1mm, y=1mm]"]
        for name in sorted(self.used_colors):
            r, g_, b = self.theme.colors[name]
            head.append(f"\\definecolor{{{_color_name(name)}}}{{RGB}}{{{r},{g_},{b}}}")
        return "\n".join(head + body + ["\\end{tikzpicture}"]) + "\n"


def standalone_source(tikz: str, theme, border_mm: float = 1.0) -> str:
    return ("\\documentclass[border=" + _n(border_mm) + "mm]{standalone}\n"
            + theme.preamble + "\\usepackage{tikz}\n\\begin{document}\n" + tikz
            + "\\end{document}\n")


def compile_pdf(tikz: str, theme, out_pdf: str, border_mm: float = 1.0):
    src = standalone_source(tikz, theme, border_mm)
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "fig.tex"), "w") as f:
            f.write(src)
        r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "fig.tex"],
                           cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            log = r.stdout
            i = log.find("\n!")
            raise RuntimeError("pdflatex failed:\n" + (log[i:i + 1500] if i >= 0 else log[-1500:]))
        shutil.copyfile(os.path.join(d, "fig.pdf"), out_pdf)


def pdf_to_png(pdf: str, png: str, dpi: int = 300):
    base = png[:-4] if png.endswith(".png") else png
    subprocess.run(["pdftoppm", "-r", str(dpi), "-png", "-singlefile", pdf, base], check=True)


def pdf_to_svg(pdf: str, svg: str):
    subprocess.run(["pdftocairo", "-svg", pdf, svg], check=True)
