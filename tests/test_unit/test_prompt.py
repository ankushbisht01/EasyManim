"""The prompt pack must stay truthful: generated from the live registry,
carrying an example that actually builds. If these fail, the card is lying
to every LLM that reads it.
"""

import json

from easymanim import Scene
from easymanim.cli import main
from easymanim.prompt import PROMPT_EXAMPLE, build_prompt, build_prompt_json


def test_prompt_covers_core_and_registered_names():
    card = build_prompt()
    # Curated core verbs and registry entries (components + domains) all appear.
    for name in ("morph", "beat", "narrate", "panel", "array", "tree", "axes"):
        assert f"self.{name}" in card, f"missing {name!r} in prompt card"


def test_prompt_example_builds_under_dry_run():
    namespace: dict = {}
    exec(PROMPT_EXAMPLE, namespace)
    scene_cls = next(
        obj
        for obj in namespace.values()
        if isinstance(obj, type) and issubclass(obj, Scene) and obj is not Scene
    )
    scene = scene_cls.dry_run()
    scene.build()
    assert scene.plan, "example scene produced an empty plan"
    assert scene.narration, "example beats carry say= but recorded no narration cues"


def test_prompt_json_is_structured_and_serialisable():
    data = build_prompt_json()
    assert data["core"] and data["elements"] and data["actions"]
    names = {entry["name"] for entry in data["elements"]}
    assert {"array", "panel", "matrix"} <= names
    for entry in data["core"]:
        assert entry["signature"].startswith(f"self.{entry['name']}(")
    json.dumps(data)  # must round-trip cleanly for tool use


def test_cli_prompt_runs():
    assert main(["prompt"]) == 0
    assert main(["prompt", "--json"]) == 0
