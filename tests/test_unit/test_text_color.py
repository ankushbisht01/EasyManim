"""Rich text colouring and the colour/animation verbs.

Covers per-word colouring (``spans``), gradients (presets + lists), custom
named palette colours, and the ``recolor``/``rainbow``/``typewriter`` verbs.
"""

import pytest

from easymanim import RAINBOW, Scene, Theme, resolve_gradient
from easymanim.errors import UnknownElementError

# -- per-word colouring (spans / t2c) --------------------------------------


def test_spans_colour_individual_words():
    scene = Scene.dry_run()
    lbl = scene.label(
        "The Skeptic versus the Prover",
        spans={"Skeptic": "danger", "Prover": "success"},
    )
    t2c = lbl.raw.payload["style"]["t2c"]
    assert t2c == {"Skeptic": "#F87171", "Prover": "#34D399"}


def test_spans_resolve_custom_palette_colours():
    theme = Theme.dark().with_colors(coral="#FF6F61")
    scene = Scene.dry_run()
    scene.theme = theme
    lbl = scene.label("hi there", spans={"there": "coral"})
    assert lbl.raw.payload["style"]["t2c"]["there"] == "#FF6F61"


# -- gradients -------------------------------------------------------------


def test_gradient_preset_expands_to_stops():
    scene = Scene.dry_run()
    lbl = scene.label("EasyManim", gradient="fire")
    assert lbl.raw.payload["style"]["gradient"] == ("#FDE047", "#F97316", "#DC2626")


def test_gradient_list_resolves_theme_names():
    scene = Scene.dry_run()
    lbl = scene.label("mix", gradient=["accent", "danger"])
    assert lbl.raw.payload["style"]["gradient"] == ("#4DA3FF", "#F87171")


def test_unknown_gradient_is_rejected():
    scene = Scene.dry_run()
    with pytest.raises(UnknownElementError):
        scene.label("x", gradient="chartreuse-explosion")


def test_resolve_gradient_helper():
    assert resolve_gradient("rainbow") == RAINBOW
    assert resolve_gradient(["#000", "#fff"]) == ("#000", "#fff")
    with pytest.raises(UnknownElementError):
        resolve_gradient("nope")


def test_math_gradient_records_on_the_dry_run_mobject():
    scene = Scene.dry_run()
    m = scene.math(r"E=mc^2", gradient="ocean")
    # dry-run apply_gradient stashes the stops on the payload
    assert m.raw.payload["gradient"] == ["#67E8F9", "#3B82F6", "#1E3A8A"]


# -- custom named colours --------------------------------------------------


def test_with_colors_registers_named_colours():
    theme = Theme.dark().with_colors(lavender="#B57EDC", coral="#FF6F61")
    assert theme.colors.resolve("lavender") == "#B57EDC"
    assert theme.colors.resolve("coral") == "#FF6F61"


def test_with_colors_accumulates_across_calls():
    theme = Theme.dark().with_colors(a="#111").with_colors(b="#222")
    assert theme.colors.resolve("a") == "#111"
    assert theme.colors.resolve("b") == "#222"


def test_builtin_slots_win_and_unknown_passes_through():
    colors = Theme.dark().colors
    assert colors.resolve("accent") == colors.accent
    assert colors.resolve("#ABCDEF") == "#ABCDEF"  # raw hex passthrough


# -- verbs -----------------------------------------------------------------


def test_recolor_solid_and_gradient_record_plans():
    scene = Scene.dry_run()
    a = scene.label("a")
    scene.show(a)
    scene.recolor(a, color="warning")
    scene.recolor(a, gradient="sunset")
    recolors = [e for e in scene.plan if e.action == "recolor"]
    assert len(recolors) == 2


def test_rainbow_is_a_gradient_recolor():
    scene = Scene.dry_run()
    a = scene.label("fun")
    scene.show(a)
    scene.rainbow(a)
    assert scene.plan[-1].action == "recolor"
    grad_play = scene.adapter.plays[-1][0]
    assert grad_play.payload["colors"] == list(RAINBOW)


def test_typewriter_records_and_shows():
    scene = Scene.dry_run()
    t = scene.label("typing...")
    scene.typewriter(t)
    assert scene.plan[-1].action == "typewriter"
    # it goes through show, so the element lands on stage
    assert scene._stage.has(t)


def test_colour_verbs_defer_inside_a_beat():
    scene = Scene.dry_run()
    a = scene.label("x")
    with scene.beat():
        scene.show(a)
        scene.recolor(a, gradient="mint")
    # both executed on beat exit, in order
    actions = [e.action for e in scene.plan]
    assert actions.index("show") < actions.index("recolor")
