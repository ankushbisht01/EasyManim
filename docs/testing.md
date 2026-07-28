# Testing EasyManim

If you are adding new features, components, or domains to EasyManim, you should add appropriate tests for them. Tests prevent the framework from breaking at each change. Our testing strategy closely mirrors the [Manim Community Testing Guidelines](https://docs.manim.community/en/stable/contributing/testing.html).

EasyManim uses `pytest` as its testing framework.

## Architecture

The `tests/` directory is structured into three main categories:

```text
tests/
├── conftest.py
├── test_unit/
│   └── test_registry.py
├── test_graphical/
│   ├── control_data/
│   └── test_components.py
└── test_video/
    ├── simple_scene.py
    └── test_rendering.py
```

## Running Tests

To start the testing process, activate your virtual environment, install the dependencies, and run `pytest`:

```bash
source .venv/bin/activate
pip install pytest pytest-cov
pytest tests/
```

### Useful pytest flags
- `-x` stop at the first failure.
- `-s` display all print messages (including EasyManim logs).
- `--show_diff` show a visual comparison if a graphical unit test is failing.

---

## Types of Tests

### 1. Unit Tests (`tests/test_unit/`)
Unit tests cover basic functionalities that don't involve rendering graphical frames. For instance, testing if the `Registry` successfully loads domain plugins or verifying the parsing logic in `scene.py`.

### 2. Graphical Unit Tests (`tests/test_graphical/`)
Because EasyManim is a wrapper around Manim, we can leverage Manim's `@frames_comparison` to verify pixel-perfect generation of elements.

When testing EasyManim elements, we need to mock or inject the `manim` context. Example:

```python
from manim import *
from manim.utils.testing.frames_comparison import frames_comparison
from easymanim import Scene
from easymanim.registry import registry

# Declare the module name to organize control data
__module_test__ = "components"

class MockScene(Scene):
    @property
    def manim(self):
        # returns the raw manim scene provided by the decorator
        return scene

@frames_comparison(last_frame=True)
def test_array_element(scene):
    es_scene = MockScene()
    
    # Resolve and invoke the element from the registry
    array_factory = registry.resolve("elements", "array")
    arr = array_factory(es_scene, [1, 2, 3])
    
    # Add the raw Manim Mobject to the scene
    scene.add(arr.raw)
```

#### Generating Control Data
If you write a new graphical test, you must generate the **control data** first. If you don't, you will get a `FileNotFoundError`.

Run pytest with the `--set_test` flag:
```bash
pytest tests/test_graphical/test_components.py::test_array_element --set_test -s
```
This generates `.npz` files in `tests/test_graphical/control_data/`. **You must commit these files to your repository** so the CI pipeline can compare future runs against them.

### 3. Video Tests (`tests/test_video/`)
Video tests verify that the `easy render` CLI commands work properly from end to end. We test this by copying a sample scene file into a temporary directory and invoking `subprocess.run()`.

To create a video test:
1. Write a minimal EasyManim scene (e.g. `simple_scene.py`).
2. Write a pytest function that runs the `easy render` CLI on that scene.
3. Assert that the exit code is `0` and that the expected `.mp4` file was generated in the output directory.

### 4. Structural Validation Tests
EasyManim has a built-in dry-run adapter that validates the logical structure of a scene without invoking Manim.

You can verify that a scene builds correctly using:
```bash
easy check my_scene.py SceneName
```

To run a deep check that actually instantiates the Manim Mobjects without rendering frames (useful for catching Manim configuration or import errors), use the `--real` flag:
```bash
easy check my_scene.py SceneName --real
```
If your test cases or components crash during dry-run, it is likely due to direct `manim` imports in the framework. All structural creation must go through `scene.adapter` factories (e.g., `make_circle`, `make_table`) rather than direct instantiation.
