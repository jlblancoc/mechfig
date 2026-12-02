import inspect
import shutil

import pytest

import mechfig as mf
from mechfig import textsize
from mechfig.element import REGISTRY


@pytest.fixture(autouse=True)
def no_latex(monkeypatch):
    """Label sizes are estimated, so these tests do not need LaTeX."""
    monkeypatch.setattr(textsize, "_run_latex", lambda *a, **k: {})
    monkeypatch.setattr(textsize, "_save", lambda: None)
    monkeypatch.setattr(textsize, "_cache", {})


SAMPLES = {
    "bar": ((0, 0), (10, 5)), "plate": ([(0, 0), (10, 0), (5, 6)],), "bent": ([(0, 0), (5, 0), (8, 4)],),
    "slotted_bar": ((0, 0), (10, 0)), "disc": ((0, 0), 4), "body": ([(0, 0), (6, 0), (5, 5), (0, 4)],),
    "block": ((0, 0), 8, 4), "wheel": ((0, 0), 5), "pin": ((0, 0),), "pivot": ((0, 0),), "slider": ((0, 0),),
    "slot": ((0, 0), (5, 0)), "ground": ((0, 0), (10, 0)), "bearing": ((0, 0),), "support": ((0, 0),),
    "spring": ((0, 0), (20, 0)), "damper": ((0, 0), (20, 0)), "cylinder": ((0, 0), (20, 5)),
    "shaft": ((0, 0), (20, 0)), "gear": ((0, 0), 12, 1.0), "gear_side": ((0, 0), 10, 4),
    "rack": ((0, 0), 5, 1.0), "belt": ([((0, 0), 3), ((15, 0), 5)],), "screw": ((0, 0), (15, 0)),
    "motor": ((0, 0),), "text": ((0, 0), "$x$"), "point": ((0, 0), "$P$"), "number": ((0, 0), 3),
    "vector": ((0, 0), (5, 2), "$v$"), "rotation": ((0, 0), r"$\omega$"),
    "angle": ((0, 0), 0, 45, r"$\theta$"), "dimension": ((0, 0), (10, 0), "$L$"),
    "line": ((0, 0), (10, 0)), "curve": ([(0, 0), (3, 2), (6, 1)],), "cog": ((0, 0), "$G$"),
    "axes": ((0, 0),), "ic": ((0, 0), "$I$"), "scale_bar": ((0, 0), 5, "1 m/s"),
    "callout": ((0, 0), "contact"), "arc": ((0, 0), 5, 0, 90), "right_angle": ((0, 0), 0), "axes3d": (mf.Oblique(),),
    "circle3d": (mf.Oblique(), (0, 0, 0), 5), "cylinder3d": (mf.Oblique(), (0, 0, 0), (0, 10, 0), 3),
    "box3d": (mf.Oblique(), (0, 0, 0), (4, 6, 3)), "rotation3d": (mf.Oblique(), (0, 0, 0), (0, 0, 1), 4, r"$\omega$"),
    "graph": ((0, 0), (40, 20), (0, 360), (-1, 1)),
    "cam": ((0, 0), [(10, 0), (0, 12), (-10, 0), (0, -10)]), "follower": ((0, 12),),
}


def test_every_element_has_a_sample():
    assert set(SAMPLES) == set(REGISTRY)


@pytest.mark.parametrize("name", sorted(SAMPLES))
def test_element_renders_to_tikz(name):
    fig = mf.Figure(scale=2.0)
    getattr(fig, name)(*SAMPLES[name])
    code = fig.tikz()
    assert code.startswith("\\begin{tikzpicture}")
    assert code.rstrip().endswith("\\end{tikzpicture}")
    assert "nan" not in code


def test_methods_keep_signature_and_doc():
    sig = inspect.signature(mf.Figure.bar)
    assert "number" in sig.parameters
    assert mf.Figure.pivot.__doc__ == mf.Pivot.__doc__


def test_width_fit():
    fig = mf.Figure(width=60)
    fig.bar((0, 0), (1, 0.5))
    fig.pivot((0, 0))
    _, bbox, _ = fig.render()
    assert abs((bbox[2] - bbox[0]) - 60) < 1.0


def test_labels_do_not_overlap():
    fig = mf.Figure(scale=1.0)
    for k in range(5):
        fig.pin((k * 3.0, 0), f"$P_{k}$")
    items, _, _ = fig.render()
    rects = [it.rect for it in items if hasattr(it, "tex")]
    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            a, b = rects[i], rects[j]
            ov = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
            assert ov[0] <= 0 or ov[1] <= 0


@pytest.mark.skipif(shutil.which("pdflatex") is None, reason="needs pdflatex")
def test_compile_pdf(tmp_path, monkeypatch):
    fig = mf.Figure(width=40)
    A, B = mf.kin.fourbar((0, 0), (40, 0), 15, 45, 30, 60)
    fig.pivot((0, 0))
    fig.bar((0, 0), A)
    fig.save(str(tmp_path / "f.pdf"))
    assert (tmp_path / "f.pdf").stat().st_size > 1000



def _paths_by_owner(fig):
    ctx = fig._build(1.0)
    by = {}
    for p in ctx.paths:
        by.setdefault(p.owner, []).append(p)
    return by


def test_link_pinned_to_slider_goes_over_the_block():
    fig = mf.Figure(scale=1.0)
    fig.bar((-12, 0), (12, 0))            # guide, under the collar
    fig.slider((0, 0), guide=None)
    fig.bar((0, 0), (8, 8))               # pinned at the center: over it
    by = _paths_by_owner(fig)
    block = min(p.z for p in by[1])
    assert max(p.z for p in by[0]) < block
    assert min(p.z for p in by[2]) > block


def test_rigid_slider_welds_the_link_and_skips_beads_off_the_block():
    def beads(angle):
        fig = mf.Figure(scale=1.0)
        fig.slider((0, 0), guide=None, pin=False)
        fig.bar((0, 0), mf.geometry.polar(10, angle))
        by = _paths_by_owner(fig)
        assert min(p.z for p in by[1]) < min(p.z for p in by[0])   # ends at the edge
        return sum(1 for p in by[0] if p.style.fill == "ink")
    assert beads(90) == 2
    assert beads(60) == 1                 # one side leaves at the corner


def test_belt_stacks_in_call_order():
    fig = mf.Figure(scale=1.0)
    fig.disc((0, 0), 5)
    fig.belt([((0, 0), 5), ((20, 0), 3)])
    fig.bar((0, 3), (15, 10))
    by = _paths_by_owner(fig)
    assert max(p.z for p in by[0]) < min(p.z for p in by[1]) < min(p.z for p in by[2])
