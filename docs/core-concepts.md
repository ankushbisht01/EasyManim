# Core Concepts

EasyManim introduces four core abstractions. Understanding these is the key to writing intent-first animations.

## 1. Scene
The `Scene` is the root orchestrator. It manages timing, maintains the current Theme, and delegates rendering to the active Adapter (either Manim CE or Dry-Run).

When you build an animation, you subclass `easymanim.Scene` and implement the `build()` method, replacing Manim's traditional `construct()`:

```python
from easymanim import Scene


class MyAnimation(Scene):
    def build(self):
        # Your declarative animation steps go here
        pass
```

## 2. Element
An `Element` represents a logical entity on the screen. Unlike a Manim `Mobject` which is a bag of geometry, an Element tracks its own semantic parts. 

For example, when you create a math equation:
```python
eq = self.math(r"E = mc^2", isolate=[r"E", r"mc^2"])
```
`eq` is an Element that remembers that `E` and `mc^2` are distinct semantic parts, allowing you to manipulate them directly later:
```python
self.highlight(eq.part("E"), color="accent")
```

**Returned Elements**: Animation actions now return the normalized element or tuple of elements, allowing for inline assignment:
```python
circ = self.show(self.circle())  # Shows and binds the circle
```

**Mobject Interoperability**: If you pass a native Manim `Mobject` to an action like `show()`, EasyManim automatically wraps it into a tracked `Element`, meaning you don't need manual glue code to track external geometry.

**Variadic Targets**: Actions like `emphasize`, `dim`, and `show` accept multiple targets at once!
```python
self.emphasize(node_a, node_b, edge_1, color="accent")
```

**Math Color Mappings**: The `math` element natively maps mathematical strings directly to semantic theme colors via a dictionary:
```python
self.math(r"y = m x + b", colors={"y": "accent", "m": "warning"})
```

**Anchors**: every Element can report points on its own bounding box, so one
element is positioned against another without hand-computing half-widths:
```python
self.show(self.arrow(source.at("right"), sink.at("left")))
w, h = source.size
```
Valid anchors: `center`, `top`, `bottom`, `left`, `right`, and the four corners
(`top_left`, `top_right`, `bottom_left`, `bottom_right`).

Every Element exposes `.raw` if you need to drop down to the underlying Manim `Mobject`.

## 3. Beat
A `Beat` is a logical chunk of time. Instead of manually tracking `run_time` and `self.wait()`, you define beats using context managers:

```python
with self.beat("Introduce formula"):
    self.write(eq)
    self.show(pointer)
```

Beats allow the Dry-Run adapter to output a readable script of what happens and when, without rendering a single frame.

**Narrative Pacing**: For voiceover and reading, use `self.wait("read")`. It intelligently calculates a wait time based on the word count of the current `self.caption()`, ensuring reading times scale natively with the text on screen.

## 4. Theme
The `Theme` enforces visual consistency across your scenes. Instead of hardcoding hex colors and font sizes everywhere, you reference semantic tokens:

```python
self.highlight(eq, color="success")
self.cross_out(invalid_term, color="danger")
```

The built-in theme tokens are `text`, `muted`, `accent`, `success`, `warning`, `danger`, and `surface`. The theme determines exactly what "success" or "danger" means, ensuring your videos look cohesive.

The same idea applies beyond colour. A theme also carries:

- **`type`** — named font sizes (`title`, `heading`, `body`, `note`, `small`), so
  scenes stop hard-coding numbers. Anywhere that takes `size=` accepts a token
  or a number.
- **`font` / `mono_font`** — the prose face and the face for anything the
  machine says. `text()`, `label()` and `title()` all pick these up.
- **`timing.pace`** — a single multiplier over every hold in the scene.

```python
class MyScene(Scene):
    theme = Theme.dark().with_(
        font="Helvetica Neue",
        type={"heading": 30},
        timing={"pace": 1.5},
    )
```
