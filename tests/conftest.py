"""Shared pytest configuration.

The unit tests run against the Manim-free dry-run adapter and are the CI gate:
fast, deterministic, no system dependencies. The tests under ``test_video/``
and ``test_graphical/`` instead drive a *real* Manim render — they need a LaTeX
toolchain and pixel-exact fonts, and the graphical ones compare against stored
control frames that drift with font/Manim/Pygments versions. Those are valuable
locally but flaky in CI, so they are skipped unless explicitly opted in with
``EASYMANIM_RENDER_TESTS=1`` (see ``make test-render``).
"""

import os

import pytest

#: Test directories whose tests perform a real Manim render.
RENDER_DIRS = ("test_video", "test_graphical")


def pytest_addoption(parser):
    parser.addoption(
        "--set_test",
        action="store_true",
        default=False,
        help="Update control data for graphical frames tests.",
    )
    parser.addoption(
        "--show_diff",
        action="store_true",
        default=False,
        help="Show a visual difference if graphical tests fail.",
    )


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "render: test performs a real Manim render (LaTeX + exact fonts); "
        "skipped unless EASYMANIM_RENDER_TESTS=1.",
    )


def pytest_collection_modifyitems(config, items):
    if os.environ.get("EASYMANIM_RENDER_TESTS") == "1":
        return
    skip_render = pytest.mark.skip(
        reason="render/graphical test — needs a full Manim render (LaTeX, exact "
        "fonts). Set EASYMANIM_RENDER_TESTS=1 to run."
    )
    for item in items:
        path = str(item.fspath).replace(os.sep, "/")
        if any(f"/{d}/" in path for d in RENDER_DIRS) or "render" in item.keywords:
            item.add_marker(skip_render)
