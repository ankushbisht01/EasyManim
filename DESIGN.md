# EasyManim Design

Target runtime: Manim Community Edition `v0.20.1`, current stable as of 2026-07-20.

EasyManim is a Python framework layered over Manim CE. It keeps code as the authoring medium, but shifts the everyday vocabulary from renderer mechanics to animation intent: scenes, elements, beats, and theme. Manim remains the rendering engine and the escape hatch.

References:

- Manim CE stable docs: https://docs.manim.community/en/stable/
- Manim CE v0.20.1 changelog: https://docs.manim.community/en/stable/changelog/0.20.1-changelog.html

## 1. Design Philosophy

### Principle 1: Intent First, Manim Always Reachable

The public API should name what the author means:

```python
self.highlight(pivot)
self.morph(equation, r"x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}", match="tex")
self.focus(graph, margin=0.4)
```

not what Manim mechanically requires:

```python
self.play(Circumscribe(pivot))
self.play(TransformMatchingTex(old_tex, new_tex))
self.play(self.camera.frame.animate.move_to(graph).set(width=graph.width + 0.8))
```

But every `Element` exposes `.raw`, and every scene exposes `.manim`. If EasyManim does not fit, users drop down one layer immediately.

Rejected alternative: hide Manim behind a fully abstract renderer interface. That creates a second animation engine with worse documentation and no ecosystem. EasyManim should be a Manim framework, not a replacement runtime.

### Principle 2: Four Concepts Maximum For Daily Use

The daily vocabulary is:

```python
Scene
Element
Beat
Theme
```

Everything else is a verb, option, or extension protocol. A user should not need to learn separate concepts for layout nodes, timelines, actions, tracks, transitions, layers, selections, fragments, and cameras before rendering a useful scene.

Rejected alternative: expose a formal timeline graph as the primary API. It is powerful, but it makes simple animation feel like configuring an editor. Use a compiled internal timeline, not an author-facing one.

### Principle 3: Conventions Are Data, Not Magic

Defaults live in a typed `Theme`, can be inspected, copied, and overridden at scene, beat, element, or call level.

```python
class MyScene(Scene):
    theme = Theme.dark().with_(timing={"write": 0.7, "morph": 0.9})

    def build(self):
        self.show(self.text("Fast intro"), run_time=0.3)
```

Rejected alternative: module-level globals like `set_default_duration(0.7)`. They are convenient until tests, previews, or nested templates silently inherit the wrong setting.

### Principle 4: Convenience Verbs Must Collapse Families, Not Cases

The framework should not add `show_title_then_equation_then_box()` because one tutorial used that pattern. It should add reusable verbs:

```python
self.title(...)
self.write(...)
self.highlight(...)
self.dim_except(...)
self.arrange(...)
self.clear_stage(...)
```

Rejected alternative: shipping dozens of hyper-specific helpers. That initially looks productive but produces the same memorization problem Manim already has.

### Principle 5: Compile Early, Render Late

EasyManim records enough metadata to validate common mistakes before Manim starts rendering: unknown element ids, impossible layout constraints, unmatched equation parts, missing data columns, invalid plugin names, and unsupported adapter methods.

Rejected alternative: let Manim tracebacks be the first error surface. Manim tracebacks are still available with `--debug-manim`, but the default failure mode should speak in EasyManim vocabulary.

## 2. Core Abstractions

### `Scene`

`Scene` is the author-facing unit of animation. It subclasses Manim's `Scene` or `MovingCameraScene` through an adapter-selected base class and asks users to implement `build()`, not `construct()`.

Responsibilities:

- create elements
- orchestrate beats
- own theme defaults
- manage stage membership
- provide escape hatches to the underlying Manim scene

```python
from easymanim import Scene


class SumFormula(Scene):
    def build(self):
        title = self.title("Sum of the first n integers")
        eq = self.math(r"1 + 2 + \cdots + n = \frac{n(n+1)}{2}")

        self.show(title)
        self.write(eq, below=title)
```

Why it earns its place: the scene is already Manim's conceptual root. EasyManim keeps that anchor but replaces repetitive `construct()` plumbing with framework conventions.

### `Element`

`Element[T]` wraps one Manim mobject and adds stable identity, semantic parts, layout metadata, style metadata, and convenient actions.

```python
eq = self.math(
    r"a^2 + b^2 = c^2",
    parts={"left": r"a^2 + b^2", "right": r"c^2"},
)

self.highlight(eq["right"])
eq.raw.set_z_index(20)
```

Responsibilities:

- own a Manim mobject via `.raw`
- expose named parts through `element["part"]`
- remember stage state and layout anchors
- provide fluent style/layout methods that return new elements or mutate predictably

Why it earns its place: raw mobjects are too mechanical, but replacing them completely would trap users. `Element` is the framework's main unit of composition and the main escape hatch.

### `Beat`

`Beat` groups actions that happen together and applies timing, easing, narration labels, and cleanup behavior.

```python
with self.beat("compare both sides", pace="quick") as beat:
    beat.highlight(eq["left"])
    beat.dim(eq["right"])
```

The shorthand methods create implicit beats:

```python
self.highlight(eq["left"])
```

Responsibilities:

- collect one or more actions
- resolve timing defaults
- decide sequential versus parallel execution
- attach labels for preview/debug output

Why it earns its place: users already think in moments: "introduce the variable", "compare the two cases", "reveal the answer". `Beat` is the smallest abstraction that makes timing coherent without exposing a full timeline editor.

### `Theme`

`Theme` is the typed source of visual and temporal defaults.

```python
from easymanim import Theme


class AlgoScene(Scene):
    theme = Theme.light().with_(
        colors={
            "accent": "#2D6CDF",
            "success": "#1A7F37",
            "danger": "#C62828",
        },
        timing={
            "show": 0.45,
            "write": 0.7,
            "morph": 0.9,
            "wait": 0.35,
        },
        spacing={"unit": 0.35, "section_gap": 0.7},
    )
```

Responsibilities:

- hold colors, fonts, spacing, camera margins, easing, default transitions, z-order policy
- make defaults discoverable through autocomplete and `scene.theme.describe()`
- support local overrides without global mutation

Why it earns its place: defaults are the product. If they are implicit, users cannot trust or customize the framework.

## 3. Public API Surface

The package exports a deliberately small top-level namespace:

```python
from easymanim import (
    Scene,
    Element,
    Beat,
    Theme,
    action,
    element,
    template,
)
```

Common scene methods:

```python
self.title(text, **style) -> Element
self.text(text, **style) -> Element
self.math(tex, *, parts=None, isolate=None, **style) -> Element
self.code(source, *, language="python", lines=None, **style) -> Element
self.axes(**spec) -> Element
self.plot(data_or_fn, *, on=None, **style) -> Element
self.table(data, **style) -> Element
self.group(*elements, layout=None) -> Element

self.show(element, *, at=None, below=None, beside=None, transition=None, **timing)
self.write(element, **timing)
self.hide(element, *, transition=None, **timing)
self.replace(old, new, *, match=None, **timing)
self.morph(element, into, *, match="auto", **timing)
self.highlight(target, *, color="accent", mode="box", **timing)
self.dim(target, *, amount=0.45, **timing)
self.dim_except(targets, *, amount=0.55, **timing)
self.focus(target, *, margin=None, **timing)
self.clear_stage(*, keep=(), transition="fade", **timing)
self.wait(duration=None)
self.beat(label=None, **defaults) -> Beat
self.section(title=None, *, clear=True, keep=()) -> context manager
```

### Archetype A: Math Derivation

Raw Manim:

```python
from manim import *


class QuadraticFormula(Scene):
    def build(self):
        title = Text("Quadratic formula").to_edge(UP)
        line1 = MathTex("ax^2 + bx + c = 0")
        line2 = MathTex("x^2 + {b \\over a}x = -{c \\over a}")
        line3 = MathTex(
            "x^2 + {b \\over a}x + {b^2 \\over 4a^2}",
            "=",
            "{b^2 \\over 4a^2} - {c \\over a}",
        )
        line4 = MathTex("x = {-b \\pm \\sqrt{b^2 - 4ac} \\over 2a}")

        line1.next_to(title, DOWN, buff=0.7)
        line2.move_to(line1)
        line3.move_to(line1)
        line4.move_to(line1)

        self.play(Write(title))
        self.play(Write(line1))
        self.wait(0.5)
        self.play(TransformMatchingTex(line1, line2))
        self.wait(0.5)
        self.play(TransformMatchingTex(line2, line3))
        self.play(Circumscribe(line3[0]))
        self.wait(0.5)
        self.play(TransformMatchingTex(line3, line4))
        self.play(line4.animate.set_color(YELLOW))
        self.wait()
```

EasyManim:

```python
from easymanim import Scene


class QuadraticFormula(Scene):
    def build(self):
        self.title("Quadratic formula")

        eq = self.math(r"ax^2 + bx + c = 0", parts={"standard": r"ax^2 + bx + c"})
        self.write(eq, at="center")

        self.morph(eq, r"x^2 + {b \over a}x = -{c \over a}", match="tex")

        self.morph(
            eq,
            r"x^2 + {b \over a}x + {b^2 \over 4a^2}"
            r"= {b^2 \over 4a^2} - {c \over a}",
            match="tex",
        )
        self.highlight(eq.part(r"{b^2 \over 4a^2}"), mode="box")

        self.morph(eq, r"x = {-b \pm \sqrt{b^2 - 4ac} \over 2a}", match="tex")
        self.highlight(eq, color="success")
```

Design decision: `morph()` mutates the `Element` handle so later calls still use `eq`. The rejected alternative was returning a new handle for every equation line. That is more immutable, but it creates accidental stale references and makes derivations noisier.

### Archetype B: Algorithm Walkthrough

Raw Manim:

```python
from manim import *


class BinarySearch(Scene):
    def build(self):
        values = [2, 4, 7, 10, 13, 19, 22]
        cells = VGroup(*[Square(0.75).add(Text(str(v)).scale(0.45)) for v in values]).arrange(
            RIGHT, buff=0.08
        )
        labels = VGroup(
            *[
                Text(str(i)).scale(0.3).next_to(cells[i], DOWN, buff=0.15)
                for i in range(len(values))
            ]
        )
        code = (
            Code(
                code_string="lo = 0\nhi = len(a) - 1\nmid = (lo + hi) // 2",
                language="python",
            )
            .scale(0.55)
            .to_edge(LEFT)
        )

        cells.to_edge(RIGHT).shift(UP * 0.3)
        labels.to_edge(RIGHT).shift(UP * 0.3)

        self.play(Create(cells), FadeIn(labels), FadeIn(code))
        self.play(cells[3].animate.set_fill(YELLOW, opacity=0.4))
        self.play(cells[:3].animate.set_opacity(0.25))
        self.play(Indicate(cells[5]))
        self.wait()
```

EasyManim:

```python
from easymanim import Scene


class BinarySearch(Scene):
    def build(self):
        a = self.array([2, 4, 7, 10, 13, 19, 22], indices=True)
        code = self.code(
            """
            lo = 0
            hi = len(a) - 1
            mid = (lo + hi) // 2
            """,
            language="python",
        )

        self.show(self.layout.row(code, a, gap="section"))

        with self.beat("first midpoint"):
            self.highlight(a[3], label="mid")
            self.highlight_line(code, 3)

        with self.beat("target is larger"):
            self.dim(a[:4])
            self.mark(a[5], label="target", color="success")
```

Design decision: arrays, graphs, code blocks, and equations are elements with specialized part access. The rejected alternative was separate top-level object models like `ArrayScene`, `CodeScene`, and `MathScene`; that creates framework silos instead of composable scenes.

### Archetype C: Data Visualization

Raw Manim:

```python
from manim import *


class SalesChart(Scene):
    def build(self):
        axes = Axes(
            x_range=[0, 5, 1],
            y_range=[0, 100, 20],
            x_length=6,
            y_length=3.5,
            axis_config={"include_numbers": True},
        )
        bars = VGroup()
        data = [30, 55, 42, 80, 65]
        for i, value in enumerate(data):
            bar = Rectangle(
                width=0.6,
                height=axes.y_axis.n2p(value)[1] - axes.y_axis.n2p(0)[1],
                fill_opacity=0.8,
                fill_color=BLUE,
                stroke_width=0,
            )
            bar.next_to(axes.c2p(i + 0.5, 0), UP, buff=0)
            bars.add(bar)

        title = Text("Weekly signups").to_edge(UP)
        self.play(Write(title), Create(axes))
        self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.1))
        self.play(bars[3].animate.set_fill(YELLOW))
        self.wait()
```

EasyManim:

```python
from easymanim import Scene


class SalesChart(Scene):
    def build(self):
        chart = self.bar_chart(
            [30, 55, 42, 80, 65],
            x_labels=["Mon", "Tue", "Wed", "Thu", "Fri"],
            y_label="Signups",
            title="Weekly signups",
        )

        self.show(chart)
        self.highlight(chart.bars.max(), label="best day")
        self.focus(chart, margin=0.5)
```

Design decision: `bar_chart()` is allowed because chart construction is a high-repetition domain primitive. The rejected alternative was only exposing `axes()` and `rectangles()`. That keeps the framework smaller, but it fails the objective: chart boilerplate is one of the clearest places EasyManim should save users.

### Archetype D: Conceptual Explainer

Raw Manim:

```python
from manim import *


class CacheExplainer(Scene):
    def build(self):
        app = RoundedRectangle(width=2.2, height=1).add(Text("App").scale(0.5))
        cache = RoundedRectangle(width=2.2, height=1).add(Text("Cache").scale(0.5))
        db = RoundedRectangle(width=2.2, height=1).add(Text("Database").scale(0.5))
        VGroup(app, cache, db).arrange(RIGHT, buff=1.1)

        a1 = Arrow(app.get_right(), cache.get_left(), buff=0.15)
        a2 = Arrow(cache.get_right(), db.get_left(), buff=0.15)
        miss = Text("miss").scale(0.35).next_to(a2, UP)
        hit = Text("hit").scale(0.35).next_to(a1, UP)

        self.play(FadeIn(app), FadeIn(cache), FadeIn(db))
        self.play(Create(a1), FadeIn(hit))
        self.play(cache.animate.set_fill(GREEN, opacity=0.2))
        self.play(Create(a2), FadeIn(miss))
        self.play(db.animate.set_fill(YELLOW, opacity=0.2))
        self.wait()
```

EasyManim:

```python
from easymanim import Scene


class CacheExplainer(Scene):
    def build(self):
        app, cache, db = self.nodes("App", "Cache", "Database", layout="row")
        request = self.flow(app, cache, label="read")
        fallback = self.flow(cache, db, label="miss")

        self.show(app, cache, db)
        self.trace(request, label="hit", color="success")
        self.highlight(cache, color="success")
        self.trace(fallback, color="warning")
        self.highlight(db, color="warning")
```

Design decision: conceptual primitives like `node()` and `flow()` belong in core because explainer videos constantly use boxes, arrows, labels, and state changes. The rejected alternative was a plugin-only diagram package. That would make the default framework too math-heavy and underserve common non-math animations.

## 4. Repetition Audit

### Positioning Chains

Manim pattern:

```python
obj.next_to(title, DOWN, buff=0.5).align_to(other, LEFT).shift(RIGHT * 0.2)
```

EasyManim API:

```python
self.show(eq, below=title, align="left", offset=(0.2, 0))
eq.place.below(title).align_left(other).shift(x=0.2)
```

Framework rule: common placement is accepted in action calls; advanced placement lives under `element.place`.

### Staged Reveals

Manim pattern:

```python
self.play(LaggedStart(*[FadeIn(x) for x in items], lag_ratio=0.08))
```

EasyManim API:

```python
self.reveal(items, stagger=0.08)
self.show(items, transition="fade", stagger="fast")
```

### Equation Transforms

Manim pattern:

```python
self.play(TransformMatchingTex(old, new))
```

EasyManim API:

```python
self.morph(eq, r"E = mc^2", match="tex")
self.replace(old_eq, new_eq, match={"x^2": "x^2", "c": "c"})
```

### Highlight And Dim

Manim pattern:

```python
self.play(target.animate.set_color(YELLOW), others.animate.set_opacity(0.3))
```

EasyManim API:

```python
self.highlight(target)
self.dim_except(target)
self.compare(left, right, mode="spotlight")
```

### Camera Framing

Manim pattern:

```python
self.play(self.camera.frame.animate.move_to(group).set(width=group.width + 1))
```

EasyManim API:

```python
self.focus(group)
self.focus(group, margin=0.5, duration=0.8)
self.reset_camera()
```

### Cleanup Between Sections

Manim pattern:

```python
self.play(*[FadeOut(m) for m in self.mobjects if m not in keep])
```

EasyManim API:

```python
self.clear_stage(keep=[title])

with self.section("Second proof", keep=[title]):
    ...
```

### Labels And Callouts

Manim pattern:

```python
label = Text("pivot").scale(0.35).next_to(cell, UP)
arrow = Arrow(label.get_bottom(), cell.get_top())
self.play(FadeIn(label), Create(arrow))
```

EasyManim API:

```python
self.label(cell, "pivot", side="top")
self.callout(cell, "This value splits the search space")
```

### Value Trackers And Updaters

Manim pattern:

```python
t = ValueTracker(0)
dot.add_updater(lambda m: m.move_to(path.point_from_proportion(t.get_value())))
self.play(t.animate.set_value(1))
```

EasyManim API:

```python
self.animate_value("t", 0, 1, bind=lambda t: dot.move_to(path.at(t)))
```

This is intentionally a thin wrapper. Complex updater logic should stay close to Manim because hiding it becomes confusing quickly.

### Code Line Emphasis

Manim pattern:

```python
self.play(code.code[2].animate.set_color(YELLOW))
```

EasyManim API:

```python
self.highlight_line(code, 3)
self.step_code(code, line=3, note="compute midpoint")
```

### Repeated Layouts

Manim pattern:

```python
VGroup(left, right).arrange(RIGHT, buff=1).to_edge(UP)
```

EasyManim API:

```python
self.layout.row(left, right, gap="section").top()
self.layout.grid(items, columns=3, gap="sm")
```

## 5. Defaults And Convention

Defaults should be boring, legible, and easy to override.

```python
Theme(
    canvas=CanvasConfig(
        background="#101214",
        frame_width=14.222,
        frame_height=8.0,
    ),
    colors=ColorScale(
        text="#F4F4F5",
        muted="#9CA3AF",
        accent="#4DA3FF",
        success="#34D399",
        warning="#FBBF24",
        danger="#F87171",
        surface="#1C1F24",
    ),
    timing=TimingScale(
        show=0.45,
        write=0.75,
        morph=0.9,
        hide=0.35,
        emphasize=0.5,
        wait=0.4,
        stagger=0.08,
    ),
    easing=EasingScale(
        default="ease_out_cubic",
        morph="ease_in_out_cubic",
        camera="ease_in_out_sine",
    ),
    spacing=SpacingScale(
        xs=0.12,
        sm=0.25,
        md=0.4,
        lg=0.7,
        section=1.1,
    ),
    z=ZOrderScale(
        background=-100,
        content=0,
        overlay=50,
        annotation=100,
    ),
)
```

Override levels, from broadest to narrowest:

```python
class MyScene(Scene):
    theme = Theme.dark().with_(colors={"accent": "#FF5A5F"})

    def build(self):
        with self.theme.override(timing={"write": 0.4}):
            self.write(self.text("Fast section"))

        with self.beat(pace="slow", easing="morph"):
            self.highlight(self.math("x^2"))

        self.show(self.text("One-off"), run_time=0.2, color="#FF5A5F")
```

Conventions EasyManim decides:

- `show()` defaults to `FadeIn` for text/diagrams, `Create` for geometric strokes, `GrowFromEdge(DOWN)` for bars, and `Write` for math/code unless overridden.
- `morph(..., match="auto")` uses tex matching for `MathTex`, shape transform for geometric mobjects, and replacement transform for incompatible element types.
- New content appears in the next available stage slot if no placement is given.
- Titles are placed at the top with stable spacing and preserved by `section(..., keep_title=True)`.
- Highlights use theme accent color, dimming uses opacity rather than grayscale, and annotations render above content.
- `wait()` without arguments uses theme wait duration; `wait("beat")`, `wait("read")`, and `wait("pause")` are named durations.

Discoverability:

```python
self.theme.describe()
self.theme.timing.write
self.defaults.for_action("morph")
self.explain(eq)
```

Pushback: do not over-personalize defaults in v1. The initial theme should be neutral and technical, not an attempt to imitate 3Blue1Brown. Style imitation creates expectations the framework cannot safely encode and may drift into copyrighted visual identity.

## 6. Extension Model

Extensions are plain Python packages that register factories, actions, themes, and templates through entry points.

### Custom Elements

```python
from easymanim import Element, element
from manim import VGroup, Circle, Text


@element("state")
def state_node(scene, name: str, *, accepting: bool = False, **style) -> Element:
    ring = Circle(radius=0.5)
    label = Text(name).scale(0.4)
    mob = VGroup(ring, label)

    if accepting:
        mob.add(Circle(radius=0.38))

    return Element(raw=mob, kind="state", parts={"label": label})
```

Usage:

```python
q0 = self.state("q0", accepting=True)
self.show(q0)
```

### Custom Actions

```python
from easymanim import action
from manim import Flash


@action("pulse")
def pulse(scene, target, *, color="accent", **opts):
    color = scene.theme.colors.resolve(color)
    return Flash(target.raw, color=color, **opts)
```

Usage:

```python
self.pulse(node)
```

### Custom Themes

```python
from easymanim import Theme, theme


@theme("paper")
def paper_theme() -> Theme:
    return Theme.light().with_(
        canvas={"background": "#FAFAF7"},
        colors={"text": "#1F2933", "accent": "#005F73"},
    )
```

Usage:

```python
class Proof(Scene):
    theme = "paper"
```

### Templates

Templates are reusable scene skeletons, not config files.

```python
from easymanim import template


@template("claim-proof-example")
def claim_proof_example(scene, claim, proof_steps, example):
    scene.title(claim)
    eq = scene.math(proof_steps[0])
    scene.write(eq)

    for step in proof_steps[1:]:
        scene.morph(eq, step, match="tex")

    scene.clear_stage(keep="title")
    scene.show(scene.text(example))
```

Usage:

```python
class MyProof(Scene):
    def build(self):
        self.use_template(
            "claim-proof-example",
            claim="Why the formula works",
            proof_steps=[...],
            example="For n = 5, the sum is 15.",
        )
```

### Plugin Package Registration

`pyproject.toml`:

```toml
[project.entry-points."easymanim.elements"]
state = "automata_manim:state_node"

[project.entry-points."easymanim.actions"]
pulse = "automata_manim:pulse"

[project.entry-points."easymanim.themes"]
paper = "automata_manim:paper_theme"

[project.entry-points."easymanim.templates"]
claim-proof-example = "teaching_templates:claim_proof_example"
```

Registration should be lazy. Importing `easymanim` must not import every plugin package.

Rejected alternative: central plugin registry file. It is simpler at first, but it prevents normal Python packaging and makes third-party plugins awkward.

## 7. Escape Hatches

Escape hatches must be precise and boring.

### Raw Manim Mobject

```python
eq = self.math("E = mc^2")
eq.raw.set_color_by_tex("E", "#FF5A5F")
```

### Raw Scene

```python
self.manim.play(eq.raw.animate.shift(UP), run_time=0.3)
self.manim.add_sound("click.wav")
```

`self.manim` is the underlying Manim scene object. For `Scene` subclasses that inherit directly from Manim, `self.manim is self` can be true; the property still exists to make intent explicit.

### Raw Animation Inside A Beat

```python
with self.beat("custom flourish") as beat:
    beat.manim_animation(Rotate(eq.raw, angle=0.2))
```

### Adapter Conversion

```python
from easymanim import as_element

raw = VGroup(Circle(), Square()).arrange(RIGHT)
shape = as_element(raw, kind="diagram")
self.show(shape)
```

### Opting Out Per Call

```python
self.play_raw(Transform(eq.raw, other.raw), run_time=1.2)
```

### Debugging Generated Manim Calls

```python
self.debug.plan()
self.debug.last_manim_call()
```

Policy: escape hatches are not second-class. Once raw Manim is used, EasyManim refreshes element bounds and stage state after the beat.

Rejected alternative: "advanced mode" requiring users to subclass a different base. That is a cage with a prettier name.

## 8. Errors And Developer Experience

### Error Types

```python
class EasyManimError(Exception): ...


class UnknownElementError(EasyManimError): ...


class ElementNotOnStageError(EasyManimError): ...


class LayoutConflictError(EasyManimError): ...


class EquationMatchError(EasyManimError): ...


class PluginRegistrationError(EasyManimError): ...


class ManimAdapterError(EasyManimError): ...
```

### Error Message Shape

Bad:

```text
IndexError: list index out of range
```

Good:

```text
EquationMatchError in QuadraticFormula, beat "complete the square"

Could not find tex part "{b^2 \over 4a^2}" in element "eq".

Known parts:
  - "x^2"
  - "{b \over a}x"
  - "-{c \over a}"

Try:
  eq = self.math(..., isolate=[r"{b^2 \over 4a^2}"])
  self.highlight(eq.part(r"{b^2 \over 4a^2}", required=False))

Run with --debug-manim to show the original Manim traceback.
```

### Validation Timing

`Scene.construct()` should:

1. initialize adapter and theme
2. call `build()` and record EasyManim operations
3. validate references, layout constraints, plugin availability, and known unsupported features
4. compile beats into Manim calls
5. render

For very dynamic scenes, users can force immediate execution:

```python
with self.immediate():
    self.play_raw(...)
```

Pushback: fully deferred rendering is elegant, but risky for Manim because many mobject measurements exist only after construction. The right model is hybrid: record EasyManim intent per beat, validate before playing that beat, then execute.

### Preview And Watch Workflow

CLI:

```bash
easy render scenes/quadratic.py QuadraticFormula --quality preview
easy watch scenes/quadratic.py --scene QuadraticFormula --quality low --open
easy check scenes/quadratic.py
easy plan scenes/quadratic.py QuadraticFormula
```

`easy check` imports scenes and runs build-time validation without rendering video.

`easy plan` prints:

```text
QuadraticFormula
  01 write title                      0.75s
  02 write eq                         0.75s
  03 morph eq using tex matching      0.90s
  04 highlight eq.part(...)           0.50s
```

### Debugging A Wrong Render

Author-facing tools:

```python
self.debug.bounds(eq)
self.debug.anchors(eq)
self.debug.parts(eq)
self.debug.freeze_after("complete the square")
self.debug.screenshot("after-midpoint")
```

CLI flags:

```bash
easy render scene.py Demo --freeze-after "complete the square"
easy render scene.py Demo --show-bounds
easy render scene.py Demo --debug-manim
```

## 9. Manim Coupling Strategy

### Dependency Policy

The project template should generate a lockfile with:

```toml
manim==0.20.1
```

The framework package should declare:

```toml
manim>=0.20.1,<0.21
```

This is deliberate pushback on strict pins inside a reusable library. Strictly pinning a library dependency makes downstream resolution brittle. The correct compromise is: lock applications, bound libraries tightly.

### Public Manim API EasyManim Depends On

Adapter-supported surface:

- `Scene`, `MovingCameraScene`, `ThreeDScene` only through selected scene base adapters
- `Mobject`, `VMobject`, `VGroup`
- common mobjects: `Text`, `MarkupText`, `MathTex`, `Tex`, `Code`, `Axes`, `NumberPlane`, `Table`, `Dot`, `Line`, `Arrow`, `Rectangle`, `Circle`, `Brace`
- animation classes: `FadeIn`, `FadeOut`, `Create`, `Write`, `Transform`, `ReplacementTransform`, `TransformMatchingTex`, `LaggedStart`, `AnimationGroup`, `Indicate`, `Circumscribe`, `GrowFromEdge`
- camera frame methods exposed by `MovingCameraScene`
- `ValueTracker` and mobject updaters, but only through thin helpers
- color parsing through Manim public color utilities or accepted color strings

Avoid:

- private modules
- renderer internals
- file writer internals
- submobject index assumptions when named parts can be generated
- monkey-patching Manim classes

### Adapter Layer

```python
class ManimAdapter(Protocol):
    version: str

    def make_text(self, text: str, style: TextStyle) -> Mobject: ...
    def make_math(self, tex: str, style: MathStyle, isolate: list[str]) -> Mobject: ...
    def make_code(self, source: str, spec: CodeSpec) -> Mobject: ...
    def make_axes(self, spec: AxesSpec) -> Mobject: ...

    def fade_in(self, mob: Mobject, opts: AnimationOpts) -> Animation: ...
    def write(self, mob: Mobject, opts: AnimationOpts) -> Animation: ...
    def morph_tex(self, old: Mobject, new: Mobject, opts: AnimationOpts) -> Animation: ...
    def focus_camera(self, scene: Scene, target: Mobject, opts: CameraOpts) -> Animation: ...
```

Versioned implementation:

```python
class ManimCE020Adapter:
    version = "0.20"
```

Startup check:

```python
adapter = adapter_for_installed_manim()
adapter.assert_supported()
```

Failure:

```text
ManimAdapterError

EasyManim supports Manim CE >=0.20.1,<0.21.
Installed version: 0.21.0

Upgrade EasyManim or install a supported Manim version:
  pip install "manim>=0.20.1,<0.21"
```

When Manim changes:

- add a new adapter class
- run adapter contract tests against all supported Manim versions
- keep framework-level tests mostly independent of Manim via fake adapter
- document behavior differences in `docs/manim-compat.md`

Rejected alternative: call Manim directly throughout the framework. It is faster to build for the first month and expensive forever after.

## 10. Build Sequence

### Phase 0: Spike, One Week

Goal: prove that the vocabulary is pleasant on real scenes.

Build:

- `Scene` with `build()`
- `Element` wrapper with `.raw`, `kind`, `parts`
- `text()`, `math()`, `group()`
- `show()`, `write()`, `morph(match="tex")`, `highlight()`, `dim_except()`, `clear_stage()`
- one neutral `Theme`
- direct Manim execution, minimal adapter
- 8 to 10 example scenes recreated from existing Manim snippets

Do not build:

- plugin system
- CLI watch
- charts
- full layout engine
- custom error taxonomy beyond one `EasyManimError`

Smallest version that proves the concept:

```python
class Demo(Scene):
    def build(self):
        self.title("Completing the square")
        eq = self.math("x^2 + 6x + 5 = 0")
        self.write(eq)
        self.morph(eq, "(x + 3)^2 = 4", match="tex")
        self.highlight(eq.part("(x + 3)^2"))
```

If that example is not dramatically simpler and still debuggable, the framework is not working.

### Phase 1: MVP, Four To Six Weeks

Goal: useful for math derivations and conceptual explainers.

Build:

- real `ManimCE020Adapter`
- typed `Theme`
- stage registry
- `section()`, `beat()`, named durations
- `layout.row()`, `layout.column()`, `layout.grid()`
- `nodes()`, `flow()`, `label()`, `callout()`
- better equation part isolation and error messages
- `easy render`, `easy check`, `easy plan`
- documentation with before/after recipes

Do not build:

- broad data visualization suite
- 3D abstractions
- GUI editor
- AI prompt-to-scene features
- plugin marketplace

### Phase 2: Repetition Pack, Six To Eight Weeks

Goal: cover the most common Manim project boilerplate.

Build:

- `array()`, `table()`, `code()` line access
- `bar_chart()`, `line_chart()`, `scatter()`
- `focus()`, `reset_camera()`, camera margin conventions
- `reveal(stagger=...)`
- `step_code()`
- bounds, anchors, and parts debug overlays
- watch mode
- golden video or frame snapshot tests for examples

### Phase 3: Extension System

Goal: let specialized domains grow outside core.

Build:

- entry point discovery
- `@element`, `@action`, `@theme`, `@template`
- plugin validation
- plugin docs and cookiecutter-style scaffold
- contract tests for plugin authors

Do not build:

- a central plugin store
- remote plugin execution
- automatic plugin installation from scene files

### Phase 4: Advanced Motion And Dynamic Scenes

Goal: make ValueTracker/updater patterns easier without hiding Manim.

Build:

- thin tracker helpers
- path tracing helpers
- state transition helpers
- live variable displays
- documented escape-hatch recipes for custom updaters

Do not build:

- a full reactive animation DSL
- a constraint solver
- a visual keyframe editor

### Phase 5: Compatibility Discipline

Goal: keep the framework stable as Manim evolves.

Build:

- adapter contract suite
- compatibility matrix
- migration notes
- CI against supported Manim versions
- automated smoke renders for canonical scenes

## Strong Opinions And Pushback

1. Do not make `Beat` mandatory syntax. Context managers are excellent for grouped moments, but one-line verbs must work. Mandatory ceremony kills the beginner path.

2. Do not chase full declarative purity. Manim is stateful and visual. A hybrid model with immediate element construction and beat-level compilation will be more reliable than a beautiful deferred AST.

3. Do not let charting consume the project too early. Add `bar_chart()` only after the math/explainer MVP feels good. Data visualization can become an entire library by itself.

4. Do not promise that users never need Manim knowledge. Promise that they need less of it earlier, and that learning Manim remains useful as they grow.

5. Keep the API verbs few and composable. If a proposed helper cannot be explained as one of create, place, show, transform, emphasize, focus, or clear, it probably belongs in a plugin.

## First Public README Example

This should be the first example because it sells the framework without pretending animation is magic.

```python
from easymanim import Scene


class WhyBinarySearchIsFast(Scene):
    def build(self):
        title = self.title("Binary search halves the problem")
        items = self.array(range(1, 17), indices=False)

        self.show(title)
        self.reveal(items, below=title, stagger="fast")

        for half in [items[:8], items[8:12], items[12:14], items[14:15]]:
            self.dim(half)
            self.label(items.remaining(), "still possible")

        self.highlight(items[15], label="found")
```

It is not a complete replacement for Manim. It is a good promise: fewer lines, clearer intent, and a visible path downward when the abstraction runs out.
