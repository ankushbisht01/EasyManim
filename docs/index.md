# EasyManim

**EasyManim** is a Python framework layer over Manim Community Edition. It keeps Manim as the runtime, but lets authors write scenes in terms of **intent**: elements, beats, themes, and common animation verbs.

---

## Why EasyManim?

Manim is incredibly powerful but often requires managing low-level visual states and geometry directly. EasyManim solves this by providing a declarative layer on top of Manim:

* **Intent First**: Describe *what* you want to happen (e.g. `highlight`, `morph`, `cross_out`) rather than *how* (e.g. `play(Transform(...))`).
* **Dry-Run Planning**: Rapidly validate scripts without rendering the full video. `easy check` and `easy plan` let you review timing instantly.
* **Manim Always Reachable**: EasyManim is not a replacement. You can always access the raw Manim objects when you need fine-grained control.

## Quickstart

### Installation

*EasyManim is not yet on PyPI, so install from source or use within the repository.*

### Basic Example

Here is a quick example of completing the square using EasyManim:

```python
from easymanim import Scene


class CompletingTheSquare(Scene):
    def build(self):
        title = self.title("Completing the square")
        self.write(title)

        eq = self.math(r"x^2 + 6x + 5 = 0", isolate=[r"x^2", r"6x", r"5"])
        self.write(eq, below=title)

        self.morph(eq, r"(x + 3)^2 = 4", match="tex")
        self.highlight(eq, color="success")
```

### CLI Commands

Use the EasyManim CLI to work with your files:

```bash
# Validate your code instantly without rendering (dry-run adapter)
easy check examples/quadratic_formula.py QuadraticFormula

# Validate against the REAL Manim constructors (catches bad kwargs etc.)
easy check --real examples/quadratic_formula.py QuadraticFormula

# View a dry-run text output of animation steps, with a total duration estimate
easy plan examples/quadratic_formula.py QuadraticFormula

# Render the final video using Manim CE
easy render examples/quadratic_formula.py QuadraticFormula --quality low

# Surface the original Manim traceback on failure
easy render --debug-manim examples/quadratic_formula.py QuadraticFormula
```

> `easy check` uses the dry-run adapter (fast, no LaTeX/render). Add `--real` to build the actual Manim mobjects and catch constructor-level errors before rendering.
