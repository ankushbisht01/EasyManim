import pytest

from easymanim import Scene, Theme
from easymanim.element import Element
from easymanim.errors import EquationMatchError, LayoutConflictError, UnknownElementError

# -- panel -----------------------------------------------------------------


def test_panel_exposes_box_and_labels():
    scene = Scene.dry_run()
    p = scene.panel(3.0, 1.2, at=(0, 0), text="CPU", sub="16 cores")
    assert sorted(p.parts) == ["box", "label", "sub"]
    assert p["box"].kind == "rect"


def test_panel_without_text_is_just_a_box():
    scene = Scene.dry_run()
    p = scene.panel(2.0, 1.0)
    assert sorted(p.parts) == ["box"]


# -- layers ----------------------------------------------------------------


def test_layers_are_returned_bottom_up():
    scene = Scene.dry_run()
    stack = scene.layers(["hardware", "kernel", "app"], at=(0, -2))
    assert len(stack.children) == 3
    ys = [c.metadata["center"][1] for c in stack.children]
    assert ys == sorted(ys), "children must run bottom-up, the way data flows"
    assert stack.children[0].parts["label"].metadata["text"] == "hardware"


def test_layers_accept_per_layer_colour():
    scene = Scene.dry_run()
    stack = scene.layers([("a", "accent"), "b"])
    assert len(stack.children) == 2


# -- units -----------------------------------------------------------------


@pytest.mark.parametrize("count,cols", [(16, 8), (5, 3), (1, 4), (12, 12)])
def test_units_makes_one_cell_per_item(count, cols):
    scene = Scene.dry_run()
    u = scene.units(count, cols=cols)
    assert len(u.children) == count
    assert u.metadata["count"] == count


def test_units_children_are_sliceable_for_partial_emphasis():
    scene = Scene.dry_run()
    u = scene.units(8, cols=4)
    taken = u.children[:3]
    assert len(taken) == 3
    scene.emphasize(*taken, color="success")


# -- meter -----------------------------------------------------------------


def test_meter_fills_all_slots_by_default():
    scene = Scene.dry_run()
    m = scene.meter(6)
    assert len(m.children) == 6
    assert m.metadata["filled"] == 6


def test_meter_can_be_partially_filled_and_indexed():
    scene = Scene.dry_run()
    m = scene.meter(10, filled=3)
    assert len(m.children) == 3
    assert m["frame"] is not None
    assert m["2"].kind == "rect"
    # Indexing a cell that was never filled raises the framework's typed
    # "part not found" error.
    with pytest.raises(EquationMatchError):
        m["3"]


# -- terminal --------------------------------------------------------------


def test_terminal_lines_are_addressable_by_index():
    scene = Scene.dry_run()
    t = scene.terminal(["$ ls", ("a  b  c", "success")], title="shell")
    assert t["0"].metadata["text"] == "$ ls"
    assert t["1"].metadata["text"] == "a  b  c"
    assert "title" in t.parts


def test_terminal_plain_strings_default_to_text_colour():
    scene = Scene.dry_run()
    t = scene.terminal(["one", "two", "three"])
    assert [t[str(i)].metadata["text"] for i in range(3)] == ["one", "two", "three"]


# -- comparison ------------------------------------------------------------


def test_comparison_builds_a_row_per_criterion():
    scene = Scene.dry_run()
    c = scene.comparison([("speed", 0.4, 0.9), ("power", 0.8, 0.3)])
    assert c.metadata["rows"] == 2
    for i in range(2):
        assert {f"label_{i}", f"left_{i}", f"right_{i}"} <= set(c.parts)


# -- anchors ---------------------------------------------------------------


def test_element_anchors_return_points():
    scene = Scene.dry_run()
    p = scene.panel(2.0, 1.0)
    assert len(p.at("top")) == 2
    assert len(p.at("bottom_left")) == 2


def test_unknown_anchor_is_rejected():
    scene = Scene.dry_run()
    p = scene.panel(2.0, 1.0)
    with pytest.raises(UnknownElementError):
        p.at("nowhere")


def test_element_reports_size():
    scene = Scene.dry_run()
    p = scene.rect(3.0, 1.5)
    assert p.size == (3.0, 1.5)


# -- label: sizes, alignment, mono ----------------------------------------


def test_label_accepts_theme_size_tokens():
    scene = Scene.dry_run()
    lbl = scene.label("hi", size="heading")
    assert lbl.raw.payload["style"]["font_size"] == scene.theme.type.heading


def test_label_rejects_unknown_size_token():
    scene = Scene.dry_run()
    with pytest.raises(UnknownElementError):
        scene.label("hi", size="enormous")


def test_label_mono_uses_theme_mono_font():
    scene = Scene.dry_run()
    lbl = scene.label("$ ls", mono=True)
    assert lbl.raw.payload["style"]["font"] == scene.theme.mono_font


def test_left_aligned_label_shifts_right_by_half_its_width():
    scene = Scene.dry_run()
    lbl = scene.label("a fairly long line of text", at=(1.0, 0.0), align="left")
    placed = lbl.raw.placement["at"]
    assert placed[0] > 1.0, "left-aligned text must shift so its left edge lands on `at`"


def test_unknown_alignment_is_rejected():
    scene = Scene.dry_run()
    with pytest.raises(LayoutConflictError):
        scene.label("hi", at=(0, 0), align="diagonal")


# -- theme: type scale + pace ---------------------------------------------


def test_type_scale_resolves_tokens_and_numbers():
    t = Theme.dark()
    assert t.type.resolve("note") == t.type.note
    assert t.type.resolve(31) == 31.0


def test_pace_multiplies_every_hold():
    class Slow(Scene):
        theme = Theme.dark().with_(timing={"pace": 2.0})

    scene = Slow.dry_run()
    scene.wait(1.5)
    assert scene.plan[0].duration == pytest.approx(3.0)


def test_pace_defaults_to_no_change():
    scene = Scene.dry_run()
    scene.wait(1.5)
    assert scene.plan[0].duration == pytest.approx(1.5)


# -- regressions -----------------------------------------------------------


def test_cross_out_returns_the_mark_so_it_can_be_hidden():
    """Without a handle the X strands itself on every later beat."""
    scene = Scene.dry_run()
    box = scene.rect(1.0, 1.0)
    scene.show(box)
    mark = scene.cross_out(box)
    assert isinstance(mark, Element)
    scene.hide(mark)
    assert scene.plan[-1].action == "hide"


def test_slide_records_its_own_run_time():
    """slide used to play without a run_time, silently taking Manim's 1.0s."""
    scene = Scene.dry_run()
    box = scene.rect(1.0, 1.0)
    scene.show(box)
    scene.slide(box, (2.0, 0.0), run_time=0.4)
    entry = scene.plan[-1]
    assert entry.action == "slide"
    assert entry.duration == pytest.approx(0.4)


def test_travel_makes_one_hop_per_waypoint():
    scene = Scene.dry_run()
    dot = scene.dot((0, 0))
    scene.show(dot)
    scene.travel(dot, [(1, 0), (2, 0), (3, 0)], run_time=0.3)
    slides = [e for e in scene.plan if e.action == "slide"]
    assert len(slides) == 3


# -- latent bugs found while consolidating --------------------------------


def test_relabel_survives_the_morph():
    """relabel called Element.with_raw, a method renamed long ago."""
    scene = Scene.dry_run()
    txt = scene.text("before")
    scene.show(txt)
    scene.relabel(txt, "after")
    assert scene.plan[-1].action in ("relabel", "show")


def test_transform_space_updates_vectors():
    """transform_space had the same stale with_raw call."""
    scene = Scene.dry_run()
    grid = scene.plane()
    v = scene.vector([1, 0])
    scene.show(grid, v)
    scene.transform_space([[0, -1], [1, 0]], grid, v)
    assert any(e.action == "transform_space" for e in scene.plan)


def test_code_language_falls_back_when_pygments_cannot_guess():
    """A short snippet guesses as the null 'text' lexer and renders unhighlighted."""
    from easymanim.components import _resolve_language

    assert _resolve_language("def f():\n    pass", None) == "python"
    assert _resolve_language("x", "javascript") == "javascript"


def test_code_element_records_a_real_language():
    scene = Scene.dry_run()
    code = scene.code("def f():\n    pass")
    assert code.metadata["language"] == "python"


def test_dry_run_populates_structured_parts():
    """easy check must see the same part names a render would."""
    scene = Scene.dry_run()
    chart = scene.bar_chart([3, 5], bar_names=["a", "b"])
    assert chart.part("a") is not None and chart.part("[1]") is not None

    grid = scene.matrix([[1, 2], [3, 4]])
    assert grid.part("[0][0]") is not None and grid.part("[1][1]") is not None

    table = scene.table([["x", "y"], ["1", "2"]])
    assert table.part("(0,0)") is not None
