"""Tests for the visual-quality roadmap changes (docs/roadmap-visual-quality.md).

Grouped by the five root causes: A box model, B one connector, C type system,
D motion vocabulary, E narration timeline.
"""

import pytest

from easymanim import Scene, Theme
from easymanim.element import Element
from easymanim.errors import LayoutConflictError, LayoutOverflowError


# == A. content-aware box model ===========================================

def test_panel_auto_sizes_to_its_text():
    scene = Scene.dry_run()
    p = scene.panel(text="The Skeptic", sub="believes nothing")
    bw, bh = p.metadata["box_size"]
    cw, ch = p.metadata["content_size"]
    assert bw > cw > 0 and bh > ch > 0, "auto box must strictly contain its content"


def test_explicit_panel_records_content_for_overflow_checking():
    scene = Scene.dry_run()
    p = scene.panel(2.0, 1.0, text="hi")
    assert "content_size" in p.metadata and "box_size" in p.metadata


def test_overflow_is_detected_when_text_exceeds_a_fixed_box():
    scene = Scene.dry_run()
    tiny = scene.panel(1.0, 0.4, text="a very long label that cannot possibly fit")
    scene.show(tiny)
    issues = scene.layout_issues()
    assert any(i.kind == "overflow" for i in issues)


def test_auto_sized_panel_never_overflows():
    scene = Scene.dry_run()
    scene.show(scene.panel(text="believes nothing at all, ever"))
    assert scene.layout_issues() == []


def test_assert_no_overflow_raises_on_overflow():
    scene = Scene.dry_run()
    scene.show(scene.panel(0.5, 0.3, text="far too much text for this box"))
    with pytest.raises(LayoutOverflowError):
        scene.assert_no_overflow()


def test_frame_wraps_a_child_and_fits_it():
    scene = Scene.dry_run()
    inner = scene.label("wrap me")
    fr = scene.frame(inner, pad="sm")
    assert set(fr.parts) == {"box", "child"}
    bw, bh = fr.metadata["box_size"]
    cw, ch = fr.metadata["content_size"]
    assert bw > cw and bh > ch


def test_column_places_children_top_to_bottom():
    scene = Scene.dry_run()
    a, b, c = scene.label("a"), scene.label("b"), scene.label("c")
    scene.column(a, b, c, gap="sm")
    ys = [el.raw.center[1] for el in (a, b, c)]
    assert ys[0] > ys[1] > ys[2], "a column runs downward"


def test_row_places_children_left_to_right():
    scene = Scene.dry_run()
    a, b, c = scene.label("a"), scene.label("b"), scene.label("c")
    scene.row(a, b, c)
    xs = [el.raw.center[0] for el in (a, b, c)]
    assert xs[0] < xs[1] < xs[2]


def test_left_aligned_column_shares_a_left_edge():
    scene = Scene.dry_run()
    short, long = scene.label("hi"), scene.label("a much longer line")
    scene.column(short, long, align="left")
    # left edges (center - width/2) should match, not centers
    left_short = short.raw.center[0] - short.size[0] / 2
    left_long = long.raw.center[0] - long.size[0] / 2
    assert left_short == pytest.approx(left_long, abs=1e-6)


def test_column_rejects_unknown_alignment():
    scene = Scene.dry_run()
    with pytest.raises(LayoutConflictError):
        scene.column(scene.label("a"), align="sideways")


def test_container_reports_its_own_bounds():
    scene = Scene.dry_run()
    col = scene.column(scene.label("a"), scene.label("bb"), scene.label("ccc"))
    w, h = col.metadata["box_size"]
    assert w > 0 and h > 0


def test_out_of_frame_is_flagged_with_bounds_check():
    scene = Scene.dry_run()
    scene.show(scene.panel(3.0, 1.0, at=(9.0, 0.0), text="off the edge"))
    issues = scene.layout_issues(bounds=True)
    assert any(i.kind == "out_of_frame" for i in issues)


def test_centered_content_is_not_flagged_out_of_frame():
    scene = Scene.dry_run()
    scene.show(scene.panel(2.0, 1.0, at=(0.0, 0.0), text="ok"))
    assert [i for i in scene.layout_issues(bounds=True) if i.kind == "out_of_frame"] == []


def test_collision_between_overlapping_panels():
    scene = Scene.dry_run()
    scene.show(scene.panel(3.0, 2.0, at=(0.0, 0.0), text="a"))
    scene.show(scene.panel(3.0, 2.0, at=(0.3, 0.2), text="b"))
    issues = scene.layout_issues(collisions=True)
    assert any(i.kind == "collision" for i in issues)


def test_a_label_inside_its_panel_is_not_a_collision():
    scene = Scene.dry_run()
    scene.show(scene.panel(3.0, 2.0, at=(0.0, 0.0), text="kin"))
    assert [i for i in scene.layout_issues(collisions=True) if i.kind == "collision"] == []


# == B. one connector, absolute tip geometry ==============================

def test_theme_carries_an_arrow_style():
    t = Theme.dark()
    assert t.arrows.tip_length > 0 and t.arrows.stroke_width > 0


def test_arrow_uses_absolute_tip_from_theme():
    scene = Scene.dry_run()
    a = scene.arrow((0, 0), (1, 0))
    assert a.raw.payload["tip_length"] == scene.theme.arrows.tip_length


def test_short_and_long_arrows_get_the_same_tip():
    scene = Scene.dry_run()
    short = scene.arrow((0, 0), (0.5, 0))
    long = scene.arrow((0, 0), (6.0, 0))
    assert short.raw.payload["tip_length"] == long.raw.payload["tip_length"]


def test_connect_shares_the_arrow_tip_geometry():
    scene = Scene.dry_run()
    a = scene.panel(2, 1, at=(-3, 0), text="a")
    b = scene.panel(2, 1, at=(3, 0), text="b")
    conn = scene.connect(a, b)
    assert conn.raw.payload["tip_length"] == scene.theme.arrows.tip_length


def test_arrow_style_is_overridable_through_the_theme():
    class Bold(Scene):
        theme = Theme.dark().with_(arrows={"tip_length": 0.5})

    scene = Bold.dry_run()
    assert scene.arrow((0, 0), (1, 0)).raw.payload["tip_length"] == 0.5


# == C. type system + deterministic fonts =================================

def test_type_scale_has_tracking_and_leading():
    t = Theme.dark()
    assert t.type.tracking == 0.0 and t.type.leading == 1.0


def test_tracking_and_leading_thread_into_text():
    class Spaced(Scene):
        theme = Theme.dark().with_(type={"tracking": 0.04, "leading": 1.2})

    scene = Spaced.dry_run()
    style = scene.label("hello").raw.payload["style"]
    assert style["tracking"] == 0.04 and style["leading"] == 1.2


def test_label_can_override_spacing_locally():
    scene = Scene.dry_run()
    style = scene.label("hi", tracking=0.1).raw.payload["style"]
    assert style["tracking"] == 0.1


def test_spacing_knobs_are_not_valid_size_tokens():
    from easymanim.errors import UnknownElementError

    with pytest.raises(UnknownElementError):
        Theme.dark().type.resolve("tracking")


def test_generic_fonts_are_always_available():
    from easymanim import fonts

    assert fonts.is_available("monospace") is True
    assert fonts.is_available(None) is True


def test_missing_font_warns_only_once(recwarn):
    from easymanim import fonts

    fonts._warned.discard("Totally Made Up Face")
    # Force the "known fonts" set to be non-empty so the check can fire.
    import unittest.mock as mock

    with mock.patch.object(fonts, "available_fonts", return_value=frozenset({"arial"})):
        fonts.warn_if_missing("Totally Made Up Face")
        fonts.warn_if_missing("Totally Made Up Face")
    assert len(recwarn.list) == 1


# == D. motion vocabulary =================================================

def test_showing_a_column_cascades_its_children():
    scene = Scene.dry_run()
    col = scene.column(scene.label("a"), scene.label("b"), scene.label("c"))
    scene.show(col)
    assert len(scene.adapter.plays[-1]) == 3


def test_cascade_uses_the_theme_stagger_by_default():
    scene = Scene.dry_run()
    scene.show(scene.column(scene.label("a"), scene.label("b")))
    assert scene.adapter.plays[-1][0].options.stagger == scene.theme.timing.stagger


def test_layers_do_not_cascade_so_existing_scenes_are_unchanged():
    scene = Scene.dry_run()
    scene.show(scene.layers(["hw", "kernel", "app"]))
    assert len(scene.adapter.plays[-1]) == 1


def test_pop_and_draw_on_and_slide_in_and_pulse_record_plans():
    scene = Scene.dry_run()
    scene.pop(scene.rect(1, 1))
    scene.draw_on(scene.line((0, 0), (1, 0)))
    scene.slide_in(scene.label("hi"), from_="left")
    scene.pulse(scene.rect(1, 1), color="warning")
    actions = {e.action for e in scene.plan}
    assert {"pop", "draw_on", "slide_in", "pulse"} <= actions


def test_slide_in_rejects_a_bad_direction():
    scene = Scene.dry_run()
    with pytest.raises(LayoutConflictError):
        scene.slide_in(scene.label("hi"), from_="diagonal")


def test_counter_and_count_to_update_the_value():
    scene = Scene.dry_run()
    c = scene.counter(0, at=(0, 0))
    scene.show(c)
    scene.count_to(c, 16, run_time=1.0)
    assert c.metadata["value"] == 16
    assert scene.plan[-1].action == "count_to"


# == E. narration timeline ================================================

def test_beat_say_records_a_cue():
    class S(Scene):
        def build(self):
            with self.beat(say="A single spoken line here."):
                self.show(self.rect(1, 1), run_time=0.3)

    scene = S.dry_run()
    scene.build()
    assert len(scene.narration) == 1
    assert scene.narration[0].text == "A single spoken line here."


def test_beat_holds_for_at_least_the_spoken_length():
    class S(Scene):
        def build(self):
            with self.beat(say="one two three four five six seven eight nine ten"):
                self.show(self.rect(1, 1), run_time=0.2)

    scene = S.dry_run()
    scene.build()
    cue = scene.narration[0]
    assert cue.duration >= scene.estimate_speech(cue.text) - 1e-9
    assert scene._elapsed() >= cue.duration


def test_cues_carry_increasing_absolute_timestamps():
    class S(Scene):
        def build(self):
            with self.beat(say="First line spoken."):
                self.show(self.rect(1, 1), run_time=0.2)
            with self.beat(say="Second line spoken."):
                self.show(self.rect(1, 1), run_time=0.2)

    scene = S.dry_run()
    scene.build()
    starts = [c.start for c in scene.narration]
    assert starts == sorted(starts) and starts[0] < starts[1]


def test_narrate_shows_a_caption_and_records_a_cue():
    scene = Scene.dry_run()
    scene.narrate("A caption with a voice behind it.")
    assert len(scene.narration) == 1
    assert scene._current_caption is not None


def test_speech_estimate_scales_with_rate():
    slow = Scene.dry_run()
    fast_theme = Theme.dark().with_(timing={"speech_rate": 10.0})

    class Fast(Scene):
        theme = fast_theme

    fast = Fast.dry_run()
    line = "one two three four five six seven eight"
    assert fast.estimate_speech(line) < slow.estimate_speech(line)


def test_wait_read_uses_the_speech_estimate():
    scene = Scene.dry_run()
    scene.caption("A moderately long caption that should take a few seconds to read aloud.")
    scene.wait("read")
    # the last recorded hold should match the speech estimate (pace is 1.0)
    tex = scene._current_caption.metadata["tex"]
    assert scene.plan[-1].duration == pytest.approx(scene.estimate_speech(tex), rel=0.01)
