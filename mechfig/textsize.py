"""Exact size of LaTeX labels, measured by running pdfLaTeX once per batch.

Results are cached in ``~/.cache/mechfig/textsize.json`` (keyed by the
preamble, the font switches and the text), so normally LaTeX only runs when
a figure gets new labels. If LaTeX is not available, sizes are estimated.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile

from .theme import PT

_CACHE_FILE = os.path.join(os.path.expanduser("~"), ".cache", "mechfig", "textsize.json")
_cache: dict | None = None


def _load():
    global _cache
    if _cache is None:
        try:
            with open(_CACHE_FILE) as f:
                _cache = json.load(f)
        except (OSError, ValueError):
            _cache = {}
    return _cache


def _save():
    try:
        # merge with what other processes saved meanwhile
        try:
            with open(_CACHE_FILE) as f:
                disk = json.load(f)
            for k, v in disk.items():
                _cache.setdefault(k, v)
        except (OSError, ValueError):
            pass
        os.makedirs(os.path.dirname(_CACHE_FILE), exist_ok=True)
        tmp = f"{_CACHE_FILE}.{os.getpid()}.tmp"   # several processes may save at once
        with open(tmp, "w") as f:
            json.dump(_cache, f)
        os.replace(tmp, _CACHE_FILE)
    except OSError:
        pass


def _key(preamble: str, font: str, tex: str) -> str:
    return hashlib.sha1(f"{preamble}\x00{font}\x00{tex}".encode()).hexdigest()


def estimate(tex: str, font_pt: float):
    """Rough size (w, h, d) in mm when LaTeX cannot be run."""
    s = re.sub(r"\\[a-zA-Z]+|[{}$^_]", "", tex)
    n = max(len(s), 1)
    em = font_pt * PT
    return 0.5 * em * n + 0.3 * em, 0.72 * em, 0.22 * em


def measure(texts: list[str], preamble: str, font: str, font_pt: float) -> dict:
    """Returns {tex: (width, height, depth)} in mm."""
    cache = _load()
    out = {}
    missing = []
    for t in dict.fromkeys(texts):
        k = _key(preamble, font, t)
        if k in cache:
            out[t] = tuple(cache[k])
        else:
            missing.append(t)
    if missing:
        sizes = _run_latex(missing, preamble, font)
        for t in missing:
            if t in sizes:
                cache[_key(preamble, font, t)] = list(sizes[t])
                out[t] = sizes[t]
            else:
                out[t] = estimate(t, font_pt)
        if sizes:
            _save()
    return out


def _run_latex(texts, preamble, font) -> dict:
    lines = ["\\documentclass{article}", preamble, "\\begin{document}"]
    for i, t in enumerate(texts):
        lines.append(f"\\setbox0=\\hbox{{{font}{t}}}"
                     f"\\typeout{{MFDIM {i} \\the\\wd0/\\the\\ht0/\\the\\dp0}}")
    lines.append("\\end{document}")
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "m.tex")
        with open(src, "w") as f:
            f.write("\n".join(lines))
        try:
            r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-draftmode", "m.tex"],
                               cwd=d, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=120)
        except (OSError, subprocess.TimeoutExpired):
            return {}
        log = r.stdout
        try:
            with open(os.path.join(d, "m.log"), errors="replace") as f:
                log = f.read()
        except OSError:
            pass
    sizes = {}
    for m in re.finditer(r"MFDIM (\d+) ([\d.]+)pt/([\d.]+)pt/([\d.]+)pt", log):
        i = int(m.group(1))
        sizes[texts[i]] = tuple(float(m.group(k)) * PT for k in (2, 3, 4))
    return sizes
