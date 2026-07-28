# Scene API Reference

The `easymanim.Scene` class is the orchestrator of your animation. It provides a rich set of declarative verbs (methods) to control elements, visibility, timing, and layout.

---

## 1. Lifecycle & Flow

### `build()`
The entry point of your animation. Override this method instead of Manim's traditional `construct()`.

### `wait(duration="beat")`
Pauses the animation.
- `duration`: Float (seconds), or named presets `"beat"`, `"pause"`, or `"read"`.
- `"read"`: Intelligently calculates wait time based on the word count of the current `caption`.

Every hold is multiplied by `theme.timing.pace`, so the durations written in a
scene are *relative*. One knob retimes a whole film — useful when a silent cut
has to grow room for narration:

```python
class MyScene(Scene):
    theme = Theme.dark().with_(timing={"pace": 1.9})   # every beat, 1.9x longer
```

### `beat(label=None)`
A context manager that groups multiple operations into a single logical beat of time. Operations within a beat are executed concurrently at the end of the beat.
```python
with self.beat("Show nodes"):
    self.show(node_a)
    self.show(node_b)
```

### `section(title=None, clear=True, keep=[])`
A context manager for larger narrative sections.
- `title`: Displays a title at the top of the screen.
- `clear`: If True, automatically hides all elements (except those in `keep`) when the section ends.

### `clear_stage(keep=[])`
Hides all elements currently on the screen, except those specified in `keep`.

---

## 2. Text & Narrative

### `title(text, **style)`
Places a prominent title at the top of the screen.

### `caption(text, **style)`
Places a stateful caption at the bottom of the screen. Automatically fades out the previous caption if one exists.
If using `self.wait("read")`, the wait time scales with the length of the caption.

### `text(text, **style)` / `rich(text, **style)`
Creates standard text (`text`, Pango) or rich text (`rich`, LaTeX text mode). `rich` allows inline math using `$math$`.

`rich` (and therefore `caption`) automatically escapes bare `<` and `>` in prose — so `"8 > 4"` renders correctly — while leaving `$...$` math spans and LaTeX commands untouched. Theme color names are resolved automatically, so `color="muted"` works anywhere.

### `math(tex, isolate=[], colors={}, **style)`
Creates mathematical equations.
- `isolate`: Extracts substrings as addressable parts.
- `colors`: Maps substrings to semantic theme colors (e.g., `{"x": "accent"}`).

---

## 3. Visibility Verbs

### `show(*elements, at=None, below=None, beside=None)`
Transitions elements onto the screen.
- Can position elements relative to the screen (`at="center"`, `"top"`) or relative to other elements (`below=other_element`, `beside=other_element`).

### `write(*elements)`
An alias for `show` with the "write" transition (typing out text, drawing paths).

### `hide(*elements)`
Transitions elements off the screen.

### `reveal(target, by="row", stagger=0.35)`
Progressively shows structured components (like a `TriangleElement` row by row) with a staggered delay.

---

## 4. Animation & Layout Verbs

### `morph(element, into, match="auto")`
Seamlessly transforms one element into another.
```python
eq = self.math("a^2 + b^2 = c^2")
self.show(eq)
self.morph(eq, "c = \sqrt{a^2 + b^2}")
```

### `swap(old, new)`
An alias for `morph`.

### `reset(*targets)`
Resets the style (color, etc.) of elements back to their default `text` appearance.

---

## 5. Attention Verbs

### `highlight(*targets, color="accent", mode="box")`
Draws a temporary highlight box or underline around elements to draw the viewer's eye.

### `emphasize(*targets, color="warning")`
Changes the physical color of the targets permanently to the specified theme color.

### `dim(*targets, amount=0.45)`
Reduces the opacity of the targets, pushing them into the background.

### `dim_except(targets, amount=0.55)`
Dims all elements on the stage *except* the provided targets.

### `focus(*targets, margin=md)`
Zooms the camera frame to tightly bound the given targets.

---

## 6. Geometry Verbs

Shapes are first-class verbs that resolve theme color **names** and accept an
optional coordinate `at=(x, y)`. Each returns a tracked `Element`.

### `rect(width, height, *, at=None, fill="surface", stroke="text", opacity=0.6, stroke_width=2.0, label=None)`
A rectangle. `fill=None` gives an outline only; `label="a^2"` centers a math label inside.
```python
box = self.rect(2.2, 1.4, at=(-3, 0), fill="accent", label="a^2")
self.show(box)
self.highlight(box["surface"])   # the box, not its label
```

### `dot(at, *, color="accent", radius=0.08)`
A dot at a coordinate. `at` is required.

### `line(start, end, *, color="muted", width=2.0)`
### `arrow(start, end, *, color="warning", width=3.0, buff=0.08)`
Straight line / arrow between two coordinates.

### `label(text, *, at=None, color="text", size=None, math=False, bold=False, mono=False, align="center")`
A text (or `math=True`) label, optionally placed at a coordinate.

- `size`: a number, or a theme token — `"title"`, `"heading"`, `"body"`, `"note"`, `"small"`.
- `mono`: use the theme's monospace face, for anything the machine says.
- `align`: which part of the label `at` pins — `"center"` (default), `"left"`,
  or `"right"`. Left alignment is what you want when labels stack into a
  column, where ragged widths otherwise make the column look crooked.

```python
self.show(self.label("$ uname -a", at=(-2, 1), mono=True, align="left"))
self.show(self.label("The interface is the product", size="heading"))
```

---

## 7. Linear Algebra Verbs

### `plane(*, x_range=(-8, 8, 1), y_range=(-5, 5, 1))`
A coordinate grid that fills the frame (it opts out of auto-fit scaling).

### `basis(*, i_color="success", j_color="danger")`
Returns the two basis vectors `(i_hat, j_hat)`.

### `vector(direction, *, color="accent", label=None)`
A vector arrow; remembers its `direction` so it can be transformed.

### `transform_space(matrix, *elements, run_time=2.5)`
Warps space under a 2×2 `matrix`: the grid (and any non-vector element) is warped
point-wise, while vectors morph to their image with crisp arrowheads.
```python
grid = self.plane()
i, j = self.basis()
v = self.vector([-1, 2], color="warning")
self.show(grid, i, j, v)
self.transform_space([[1, -1], [1, 1]], grid, i, j, v)
```

---

## 8. Motion Primitives

These are the low-level verbs that the data-structure operations (`array.swap`,
`stack.push`, …) compose from. You can also call them directly.

### `swap_slots(a, b)`
Two elements exchange positions along arcs.

### `open_gap(elements, vector)`
Shift one element or a list of elements by `vector` — used to make room (positive)
or close a gap (negative).

### `relabel(element, text)`
Morph an element's text to a new value in place.

### `connect(source, target, *, color="muted", width=3.0, buff=0.1)`
An arrow anchored to the **boundaries** of two elements (no manual offset guessing).

> These are real `Scene` methods. For registry-registered actions like
> `cross_out`, `mark`, and `highlight_line`, see the
> [Algorithmic Primitives](algorithmic-primitives.md) page.
