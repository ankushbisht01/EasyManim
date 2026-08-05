"""The agentic-loop toolchain: sync, camera, moves, storyboard, check --json,
and the `easy new` scaffold. Everything runs under the dry-run adapter."""

import json

from easymanim import Scene
from easymanim.cli import main


def test_sync_uses_real_audio_timings():
    class Narrated(Scene):
        def build(self):
            self.sync(
                [
                    {"word": "hello", "start": 0.5, "end": 0.9},
                    {"word": "world", "start": 0.9, "end": 1.4},
                    {"word": "again", "start": 2.0, "end": 2.6},
                ]
            )
            with self.beat(say="hello world"):
                self.write(self.title("Hi"))
            with self.beat(say="again"):
                self.write(self.caption("more"))

    scene = Narrated.dry_run()
    scene.build()
    first, second = scene.narration
    # Cues carry the audio clock, not the word-count estimate.
    assert first.start == 0.5 and abs(first.duration - 0.9) < 1e-9
    assert second.start == 2.0 and abs(second.duration - 0.6) < 1e-9


def test_sync_falls_back_to_estimate_for_unmatched_lines():
    class Narrated(Scene):
        def build(self):
            self.sync([{"word": "unrelated", "start": 0.0, "end": 0.4}])
            with self.beat(say="completely different sentence here"):
                self.write(self.title("Hi"))

    scene = Narrated.dry_run()
    scene.build()
    (cue,) = scene.narration
    assert cue.duration >= 1.2  # estimate_speech floor, not a crash


def test_camera_verbs_record_plan_entries():
    class Cam(Scene):
        def build(self):
            eq = self.math("x^2")
            self.write(eq)
            self.zoom(eq)
            self.pan_to(eq)
            self.pull_back()

    scene = Cam.dry_run()
    scene.build()
    actions = [entry.action for entry in scene.plan]
    assert "focus" in actions  # zoom delegates to the focus camera move
    assert "pan_to" in actions and "pull_back" in actions


def test_moves_compose_under_dry_run():
    class Movie(Scene):
        def build(self):
            arr = self.array([1, 2, 3])
            self.show(arr, at="center")
            noise = self.label("noise")
            self.show(noise, at="left")
            self.spotlight(arr)
            self.annotate(arr, "sorted region", side="below")
            self.ripple(arr)

    scene = Movie.dry_run()
    scene.build()
    actions = [entry.action for entry in scene.plan]
    assert "ripple" in actions
    assert "dim" in actions  # spotlight pushed the noise label back


def test_storyboard_captures_one_frame_per_beat(monkeypatch, tmp_path):
    monkeypatch.setenv("EASYMANIM_STORYBOARD_DIR", str(tmp_path))

    class Story(Scene):
        def build(self):
            with self.beat("intro"):
                self.write(self.title("A"))
            with self.beat(say="the second beat"):
                self.write(self.caption("B"))

    scene = Story.dry_run()
    scene.build()
    captures = scene.adapter.captures
    assert len(captures) == 2
    assert captures[0].endswith("01-intro.png")
    assert "02-the-second-beat" in captures[1]


def test_check_json_reports_did_you_mean(tmp_path, capsys):
    bad = tmp_path / "bad_scene.py"
    bad.write_text(
        "from easymanim import Scene\n\n\n"
        "class Bad(Scene):\n"
        "    def build(self):\n"
        "        self.hilight(self.title('x'))\n"
    )
    code = main(["check", str(bad), "Bad", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 1
    assert payload["ok"] is False
    assert "highlight" in payload["issues"][0]["did_you_mean"]


def test_check_json_ok_payload(tmp_path, capsys):
    good = tmp_path / "good_scene.py"
    good.write_text(
        "from easymanim import Scene\n\n\n"
        "class Good(Scene):\n"
        "    def build(self):\n"
        "        self.write(self.title('x'))\n"
    )
    code = main(["check", str(good), "Good", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 0 and payload["ok"] is True and payload["issues"] == []


def test_new_scaffold_creates_and_refuses_overwrite(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main(["new", "element", "orbit"]) == 0
    content = (tmp_path / "orbit_element.py").read_text()
    assert '@element("orbit")' in content
    assert main(["new", "element", "orbit"]) == 2  # EasyManimError exit code


def test_moves_and_extending_reach_the_prompt_card():
    from easymanim.prompt import build_prompt

    card = build_prompt()
    for name in ("spotlight", "annotate", "ripple", "zoom", "sync"):
        assert f"self.{name}" in card
    assert "easy new element" in card
