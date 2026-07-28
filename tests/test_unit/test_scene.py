import pytest
from easymanim import Scene, Theme
from easymanim.element import Element

def test_scene_initialization():
    scene = Scene.dry_run()
    assert scene.theme is not None
    assert scene.adapter is not None

def test_scene_math_element():
    scene = Scene.dry_run()
    eq = scene.math("E=mc^2", parts={"E": "E", "m": "m", "c": "c"})
    assert isinstance(eq, Element)
    assert eq.kind == "math"
    assert "E" in eq.parts
    assert "m" in eq.parts
    assert "c" in eq.parts

def test_scene_text_element():
    scene = Scene.dry_run()
    txt = scene.text("Hello World")
    assert isinstance(txt, Element)
    assert txt.kind == "text"

def test_scene_title_element():
    scene = Scene.dry_run()
    title = scene.title("My Title")
    assert title.kind == "title"
    assert scene._current_title is title

def test_scene_group_element():
    scene = Scene.dry_run()
    t1 = scene.text("1")
    t2 = scene.text("2")
    grp = scene.group(t1, t2)
    assert grp.kind == "group"
    assert len(grp.children) == 2

def test_scene_plan_recording():
    scene = Scene.dry_run()
    eq = scene.math("A")
    scene.show(eq)
    plan = scene.plan
    assert len(plan) == 1
    assert plan[0].action == "show"
    assert plan[0].label == "math: A"

def test_scene_beat():
    scene = Scene.dry_run()
    eq = scene.math("A")
    with scene.beat("My Beat"):
        scene.show(eq)
    
    plan = scene.plan
    assert len(plan) == 1
    assert plan[0].action == "show"

def test_scene_morph():
    scene = Scene.dry_run()
    eq1 = scene.math("A")
    scene.show(eq1)
    eq2 = scene.morph(eq1, "B")
    
    plan = scene.plan
    assert len(plan) == 2
    assert plan[1].action == "morph"
    assert eq2.metadata.get("tex") == "B"

def test_scene_clear_stage():
    scene = Scene.dry_run()
    eq1 = scene.math("A")
    eq2 = scene.math("B")
    scene.show(eq1, eq2)
    scene.clear_stage(keep=[eq1])
    
    plan = scene.plan
    # show eq1, eq2
    # hide eq2
    assert len(plan) == 2
    assert plan[1].action == "hide"
    assert plan[1].label == "math: B"

def test_scene_wait():
    scene = Scene.dry_run()
    scene.wait(2.0)
    assert len(scene.plan) == 1
    assert scene.plan[0].action == "wait"
    assert scene.plan[0].duration == 2.0
