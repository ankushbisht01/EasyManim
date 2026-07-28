# EasyManim — Test Report, Solutions & Improvement Plan

**Tested against:** Manim Community Edition `v0.20.1` (the version pinned in `DESIGN.md`).
**Method:** static read of all `src/easymanim/` modules, `pytest`, `easy check`/`easy plan`,
real renders of all 8 examples (`manim -s -ql`), and visual inspection of every output frame.
Every finding below is backed by a rendered frame, a code reproduction, or a signature check.

**One-line verdict:** the architecture is sound (adapter protocol, typed themes, registry),
but the framework does not yet deliver its two headline promises — *"intent-first output that
looks right"* and *"validate before you render."* Several core primitives produce visibly broken
frames, the flagship `easy check` command passes scenes that crash on render, and theming is
half-wired. The examples only run because their authors patched Manim and added defensive guards.

---

## How the findings are scored

| Severity | Meaning |
|----------|---------|
| **Critical** | Produces broken output or breaks a core promise of the framework. |
| **High** | Materially wrong result or misleading behavior a normal user will hit. |
| **Medium** | Real defect with a workaround, or a large design-vs-reality gap. |
| **Low** | Polish / quality-of-life. |

---

## Test-run summary

| Step | Result |
|------|--------|
| `import easymanim`, Manim 0.20.1 present | Pass |
| `python -m pytest` (default invocation) | **Fail — collection error** (passes only with `--import-mode=importlib`) |
| `easy check` / `easy plan` (dry-run adapter) | Pass — but see **C3** |
| Render all 8 examples (`manim -s -ql`) | No crashes — but only via monkeypatches/guards; frames are wrong |
| Visual inspection of 8 frames | **6 of 8 have real defects** |

---

# Critical findings

## C1 — Theme background is never applied → light themes are unreadable

**Problem.** `Theme.light()`, `dracula()`, `monokai()`, `solarized_light()` all set
`CanvasConfig.background`, but `canvas.background` (and `frame_width/height`) is **read nowhere**
in the codebase. The adapter never touches `self.camera.background_color`.

**Evidence.** `beat_and_theme.py` uses `Theme.light()` and renders dark slate text (`#1F2933`)
on a black canvas — nearly invisible. Dracula/Monokai sections in `data_viz` also stay black.

**Why it matters.** Every light theme is non-functional, and the single most visible "convention
is data" promise (Design Principle 3, §5 "defaults are the product") is silently discarded.

**Solution.** Apply the theme canvas when EasyManim initializes, and re-apply it on scope entry/exit.

```python
# scene.py, inside _ensure_easymanim() after the theme is resolved
camera = getattr(self, "camera", None)
if camera is not None and hasattr(camera, "background_color"):
    camera.background_color = self.theme.canvas.background

# theme_scope(): set + restore the camera background alongside self.theme
@contextmanager
def theme_scope(self, theme=None, **updates):
    original = self.theme
    derived = (theme or self.theme).with_(**updates) if updates else (theme or self.theme)
    self.theme = derived
    self._apply_canvas(derived)          # new helper: sets camera.background_color
    try:
        yield derived
    finally:
        self.theme = original
        self._apply_canvas(original)
```

Note that mid-scene background changes in Manim require an explicit repaint animation
(`self.camera.background_color = ...` takes effect on the next `play`/`wait`). Document that a
theme switch inserts a background transition, or restrict background changes to scene start.

---

## C2 — `code()` crashes on the declared target Manim version

**Problem.** `components.py` builds `m.Code(code_string=..., insert_line_no=True,
style="monokai", font="monospace", ...)`. In Manim 0.20.1 the real signature uses
`formatter_style` and `add_line_numbers`; `insert_line_no`, `style`, and `font` are invalid.

```
TypeError: Code.__init__() got an unexpected keyword argument 'insert_line_no'
```

**Evidence.** `euclid.py` only runs because it monkeypatches `manim.Code.__init__` at module load
to strip these arguments. A core Phase-2 primitive is broken against the exact pinned version.

**Solution.** Move all mobject construction behind the adapter (never call `m.Code` from
`components.py`) and use the correct 0.20.1 kwargs:

```python
# adapters/manim_ce.py
def make_code(self, source: str, spec: CodeSpec) -> Any:
    return self.m.Code(
        code_string=source,
        language=spec.language,
        formatter_style=spec.style,       # was: style=
        add_line_numbers=spec.line_numbers,  # was: insert_line_no=
        background=spec.background,
        # font goes in paragraph_config now, not a top-level kwarg
        paragraph_config={"font": spec.font} if spec.font else None,
    )
```

This also fixes the deeper cause: `components.py` and the domain modules call `import manim as m`
and construct mobjects directly, bypassing the adapter that is supposed to isolate version drift
(see **S1**).

---

## C3 — `easy check` passes scenes that crash on render (false validation)

**Problem.** The "compile early, validate before rendering" pitch (Principle 5, §8) is defeated
because the dry-run adapter returns `DryRunMobject` and **never exercises the real Manim
constructors**. `check`/`plan` validate a program that is not the one that renders.

**Evidence.**

```
$ easy check codecheck.py CodeCrash   -> OK: CodeCrash builds ...
$ manim -s   codecheck.py CodeCrash   -> TypeError (insert_line_no)
```

**Why it matters.** `check` gives a confident green light for exactly the class of errors
(bad constructor args, unsupported features) it claims to catch. This is worse than no check,
because it manufactures false confidence.

**Solution (two layers).**

1. **Contract tests** that assert the dry-run and real adapters accept identical call shapes, so a
   kwarg that only the real adapter rejects fails CI. (See **S2**.)
2. A **`--real` mode for `check`** that constructs mobjects with the real adapter but skips the
   renderer — this catches constructor/type errors without producing video:

```python
def _cmd_check(args):
    scene_cls = _load_scene(Path(args.file), args.scene)
    if args.real:
        scene = scene_cls()                 # real ManimCE adapter
        scene._ensure_easymanim()
        scene.build()                       # constructs real mobjects, no render
    else:
        scene = scene_cls.dry_run()
        scene.build()
    print(f"OK: {args.scene} builds ({'real' if args.real else 'dry-run'} adapter).")
```

The structural fix is **S1**: keep every mobject constructor inside the adapter so the two adapters
can never drift.

---

## C4 — `mark()` destroys its own labels (green-on-green)

**Problem.** `mark()` runs `target.raw.animate.set_color(color)`. Cells are `VGroup(square, label)`,
so `set_color` recolors both the fill and the digit to the same color, making the label invisible.

**Evidence (reproduction).**

```
label after mark: #34D399   square fill after mark: #34D399   -> digit invisible
```

Visible in three frames: Sieve primes (2,3,5,7,11,13) are blank green boxes; the NN output node `y`
is blank; Euclid's state node is blank. The primary walkthrough verb corrupts the content it
should emphasize.

**Solution.** Emphasize by touching only the container's fill/stroke, or by outline/`Indicate` —
never the whole group's color. Give container elements a known "surface" sub-part:

```python
@action("mark")
def mark_action(scene, target, *, color="success", ...):
    resolved = scene.theme.colors.resolve(color)
    surface = target.parts.get("surface", target.raw)   # the box, not the label
    # animate fill only; leave the text color untouched
    anim = surface.animate.set_fill(resolved, opacity=0.35).set_stroke(resolved)
    scene.adapter.play(scene.manim, [anim], opts)
```

Have `array()`/`nodes()` register the background shape as `parts["surface"]` so emphasis verbs have
a stable, label-safe target.

---

## C5 — `morph()` loses placement and mis-tracks the live mobject

**Problem (two coupled bugs in `scene.py` `morph`).**

1. **Position loss.** The morph target from `self.math(into)` is created at the origin with no
   placement, and `TransformMatchingTex` lands the equation at the target's position — so the
   equation jumps to screen center.
2. **Wrong handle after `Transform`.** For the non-tex path, Manim's `Transform(old, new)` keeps
   *old* on screen and leaves *new* unadded, but the code sets `element.with_raw(new.raw)` — so the
   handle now points at an off-screen mobject.

**Evidence.** Reproduction shows the placed equation (y = 2.4) morphing to a target at y = 0.
Quadratic frame: a dead gap under the title with the formula floating at center despite
`write(eq, below=title)`. data_viz/domains: overlapping title mush; sieve: misplaced `p=3` pointer.

**Solution.** Preserve position before morphing, and reconcile which mobject remains on stage:

```python
def morph(self, element, into, *, match="auto", ...):
    new_element = into if isinstance(into, Element) else self._element_from_string(element, into)

    # 1. preserve placement: move the target onto the current mobject
    if hasattr(element.raw, "get_center") and hasattr(new_element.raw, "move_to"):
        new_element.raw.move_to(element.raw.get_center())

    animation = self.adapter.morph_animation(element.raw, new_element.raw, match, opts)
    self.adapter.play(self.manim, [animation], opts)

    # 2. point the handle at whatever actually stayed on screen
    #    TransformMatchingTex / ReplacementTransform -> new stays; Transform -> old stays
    survivor = self.adapter.morph_survivor(element.raw, new_element.raw, match)
    element.with_raw(survivor, parts=new_element.parts)
```

Add `morph_survivor()` to the adapter so the on-stage/off-stage rule lives with the Manim-specific
knowledge, not in the scene. Prefer `ReplacementTransform` for the generic path so "the new mobject
survives" is always true and the handle rule is simple.

---

# High findings

## H1 — No layout/bounds safety; content runs off-frame

**Problem.** `DESIGN.md` promises validation of "impossible layout constraints," but nothing checks
the frame. NN: "Prediction = 1.0" is clipped to "Prediction = 1." at the right edge. data_viz: the
table renders off the bottom edge.

**Solution.** After placement, clamp to the usable frame and optionally auto-scale:

```python
def _fit_to_frame(self, raw, pad=0.3):
    fw, fh = self.theme.canvas.frame_width, self.theme.canvas.frame_height
    if raw.width  > fw - 2*pad: raw.scale((fw - 2*pad) / raw.width)
    if raw.height > fh - 2*pad: raw.scale((fh - 2*pad) / raw.height)
    raw.shift(... )  # nudge back inside on any overflowing edge
```

Longer term, a real layout pass (see **S3**) should raise `LayoutConflictError` at build time when
content cannot fit, which is what the design already promises.

## H2 — `focus()` over-zooms and clips everything

**Problem.** `focus_animation` sets frame `width = raw.width + margin*2`. For a small target this is
~3x zoom, so `focus(eq)` in `beat_and_theme` blows up and clips the title.

**Solution.** Respect the frame aspect ratio, enforce a minimum frame size, and add the missing
`reset_camera()`:

```python
def focus_animation(self, scene, raw, *, margin, opts):
    fw, fh = default_frame_width, default_frame_height
    target_w = max(raw.width + 2*margin, MIN_FOCUS_WIDTH)
    target_w = max(target_w, (raw.height + 2*margin) * (fw/fh))  # keep aspect, fit height too
    return frame.animate(...).move_to(raw).set(width=target_w)
```

## H3 — `title()` unconditionally stacks at the same top slot

**Problem.** `title()` always `_place(at="top")`, so multiple titles (section headers, theme
switches — patterns the design encourages) overlap. Root cause of the data_viz/domains title
collisions, compounded by **C5**.

**Solution.** Track the current title in scene state; a new `title()` should replace/transform the
existing one rather than stack:

```python
def title(self, text, **style):
    element = self._wrap(...); self._place(element, at="top", buff="lg")
    if self._current_title is not None:
        self.morph(self._current_title, element)   # swap, don't stack
    self._current_title = element
    return element
```

## H4 — Error handling hides the real cause and points to a flag that doesn't exist

**Problem.** `construct()` wraps every non-EasyManim exception into a generic
`"TypeError while building X"` and appends *"Run with --debug-manim…"* — but that flag exists
nowhere (`grep` confirms it is only a hint string). Real tracebacks are *worse* than raw Manim, and
the suggested remedy is unavailable — the opposite of §8's promise.

**Solution.** Preserve the original exception and message; wire a real verbose switch:

```python
def construct(self):
    self._ensure_easymanim()
    try:
        self.build()
    except EasyManimError:
        raise
    except Exception as exc:
        if os.environ.get("EASYMANIM_DEBUG"):     # real, documented escape hatch
            raise
        raise EasyManimError(
            f"{type(exc).__name__} while building {type(self).__name__}: {exc}",  # keep the message
            hint="Set EASYMANIM_DEBUG=1 (or `easy render --debug-manim`) for the full traceback.",
        ) from exc
```

Then actually add `--debug-manim` to the CLI so the hint is true.

## H5 — `Scene.replace` collides with a real Manim method

**Problem.** `Scene.replace(old_mobject, new_mobject)` is a real, documented Manim method. The
framework overrides it with different semantics and an incompatible signature (`**opts` Manim does
not accept). `euclid.py` had to re-override `replace` to restore raw behavior — friction that
violates the "Manim always reachable" principle.

**Solution.** Do not shadow Manim methods. Rename the intent verb to something unambiguous
(e.g. `swap()` or `substitute()`), or detect the Manim call shape and delegate cleanly:

```python
def swap(self, old, new, **opts):        # new public name, no collision
    return self.morph(old, new, **opts)
# leave manim.Scene.replace untouched
```

---

# Medium findings

## M1 — Leaky dry-run abstraction

Because `.raw` is a `DryRunMobject` under `check`, real scenes must defensively write
`if hasattr(x.raw, "scale")` (see data_viz, domains_example). The escape hatch's type is not
stable, so the escape hatch is unreliable.

**Solution.** Make `DryRunMobject` a duck-typed stand-in that supports the common no-op geometry
methods (`move_to`, `shift`, `scale`, `next_to`, `get_center` returning a zero vector), so author
code never needs `hasattr` guards. Combined with **S1**, most user code stops touching `.raw` in
positioning at all.

## M2 — Test suite does not collect under plain `pytest`

Duplicate `test_registry.py` basename in `tests/` and `tests/test_unit/` with no `__init__.py`
causes `import file mismatch`. CI running the documented `pytest` fails at collection.

**Solution.** Add `__init__.py` files (or unique basenames), and pin the import mode in
`pyproject.toml`:

```toml
[tool.pytest.ini_options]
addopts = "--import-mode=importlib"
```

## M3 — Large design-vs-implementation gap

Promised in DESIGN/README but absent: adapter-selected base class (hardcoded to
`MovingCameraScene`), `ThreeDScene`, `easy watch`, `--freeze-after`, `--show-bounds`,
`self.debug.*`, `self.explain`, `reveal`, `callout`, `trace`, `animate_value`, `compare`,
`reset_camera`, `immediate()`, `section(keep_title=…)`. The README's own `WhyBinarySearchIsFast`
example calls `reveal`/`label`/`.remaining()` that do not exist.

**Solution.** Split `DESIGN.md` into "Implemented" vs "Roadmap," and make README examples run as
written (they double as tests — see **S4**). Ship fewer verbs that all work rather than many that
are documented but missing.

## M4 — `__getattr__` registry routing is a footgun

`Scene.__getattr__` runs a full entry-point scan on every missing attribute and silently loses to
any real Scene/Mobject attribute of the same name; `hasattr` probes trigger plugin loading.

**Solution.** Load entry points once at initialization (not per attribute miss), and resolve
registered names through an explicit namespace (`self.ext.pulse(...)`) or a guarded lookup that
warns on collisions with real attributes.

## M5 — Undeclared dependency

`tree()` imports `networkx`, but `pyproject.toml` lists only `manim` (works only transitively).

**Solution.** Declare it: `dependencies = ["manim>=0.20.1,<0.21", "networkx>=3"]`, or make the
domain packs optional extras (`easymanim[ada]`).

## M6 — Edge-unaware connectors

`flow()`/`pointer()` draw center-to-center arrows with a fixed `buff`, so arrowheads overlap node
bodies (visible in NN).

**Solution.** Anchor arrows to boundary points: `Arrow(source.raw.get_boundary_point(direction),
target.raw.get_boundary_point(-direction))`.

---

# Low findings

- **L1** — `easy plan` labels are uninformative: every morphed line shows `math_2` (id, no content
  preview). Include a short content snippet in the plan.
- **L2** — Easing silently degrades to `smooth` when `ease_*` names are missing, so theme easing may
  not match what is advertised. Validate easing names at theme construction.
- **L3** — `dim_except`/stage tracking only see elements added via `show()`; raw
  `self.manim.play(...)` additions are untracked, so stage-based verbs are partial. Refresh stage
  state after raw play (the design already promises this in §7).

---

# What is genuinely good (keep it)

- The **adapter `Protocol` + dry-run/real split** is the right seam; it only needs the two
  implementations to stay behaviorally equivalent.
- **Typed, immutable `Theme` with `with_`/override** is clean and testable — the data model is
  right; only its *application* (C1) is missing.
- The **`Beat` context manager + deferred enqueue** is an honest compromise over a full timeline.
- **Escape hatches** (`.raw`, `.manim`, `play_raw`) exist and the error taxonomy is well designed.
- The intent-first API reads better than raw Manim; Quadratic, NN structure, tree, and the normal
  distribution do render.

---

# Improvement suggestions (beyond bug fixes)

These are structural changes that would make the framework robust rather than demo-ready.

## S1 — Route *all* mobject construction through the adapter

Today `components.py` and every `domains/*.py` file do `import manim as m` and build mobjects
directly. That is the root cause of C2 (version drift), C3 (dry-run divergence), and M1 (leaky
raw types). Move every `m.Square(...)`, `m.Code(...)`, `m.Arrow(...)` behind adapter methods so
that:

- version-specific kwargs live in exactly one place,
- the dry-run adapter automatically mirrors the real one,
- primitives work unchanged when a future `ManimCE021Adapter` is added.

This single change retroactively hardens three of the critical/medium findings.

## S2 — Adapter contract test suite

Add a parametrized test that runs the same author-level script against **both** adapters and asserts
they accept identical calls and record equivalent plans. This is the mechanism that would have
caught C2/C3 automatically. `DESIGN.md` §9 already calls for it ("adapter contract suite") — it just
needs to exist.

## S3 — A real (small) layout pass

The current placement is immediate `next_to`/`to_edge` chains with no awareness of the frame or of
sibling elements. A minimal layout pass that (a) measures bounds, (b) fits to frame, and (c) raises
`LayoutConflictError` when content cannot fit would deliver H1/H3 and make the "compile early"
promise real. Keep it modest — bounding-box packing, not a constraint solver (the design explicitly
warns against the latter).

## S4 — Golden-frame snapshot tests for every example

The repo already scaffolds `tests/test_graphical` with control data. Turn every example (and every
README/DESIGN code block) into a rendered-frame snapshot test. This converts documentation into a
regression suite and would have flagged C1, C4, C5, H1, H2, H3 the moment they appeared. Gate CI on
these before adding new verbs.

## S5 — Make examples honest (remove monkeypatches and guards)

`euclid.py`'s `manim.Code` monkeypatch and the `hasattr(x.raw, ...)` guards are smells: they prove
the framework does not yet support what the examples claim. Once S1 lands, delete them. An example
that needs to patch Manim is a failing test in disguise.

## S6 — Theme application as a first-class lifecycle step

Backgrounds, fonts, and default colors should be applied at three well-defined moments: scene start,
`theme_scope` entry, and `theme_scope` exit. Add `Theme.apply(scene)` so the wiring is explicit,
testable, and impossible to forget (the cause of C1).

## S7 — A "does it look right?" preview harness

`easy check` validates structure but nobody looks at pixels until a full render. A
`easy preview <file> <Scene>` that renders just the final frame (fast, `-s`) and opens it would have
surfaced every visual defect in this report in seconds. Pair it with S4 so preview and CI share one
render path.

---

# Recommended fix order

1. **C1** (apply theme background) and **C4** (mark only fill/stroke) — cheapest fixes, biggest
   visual wins.
2. **C2** (correct `Code` kwargs) plus **S1** (all construction behind the adapter).
3. **C3 / S2** (adapter contract tests) — until `check` exercises the real path, nothing else is
   verifiable.
4. **C5 / H3** (morph placement + handle tracking + title stacking) — shared root causes.
5. **H4** (stop swallowing tracebacks; wire a real debug switch).
6. **M2** (repair test collection) then **S4** (golden-frame tests) before adding any new verbs.

**The central theme:** the dry-run path passes while the real render is wrong. Fix that seam
(S1 + S2 + S4) and the rest of the framework's guarantees become real instead of aspirational.

---

## Round 2 Verification

In the second round of fixes, we addressed the following critical issues:

1. **C2 (Code Component)**: `adapters/manim_ce.py` was updated to correctly map `make_code` arguments (`code_string`, `add_line_numbers`, `formatter_style`, and `paragraph_config`) for Manim CE 0.20.1. A golden-frame graphical test was added (`test_code_element`) to prevent regressions.
2. **C4 (Highlighting)**: Corrected `mark()` behavior by ensuring `array()` and `nodes()` components properly register `parts["surface"]` (their underlying shape) in their constituent element handles. `Element.part()` was also updated to seamlessly carry through these nested Elements. A golden-frame graphical test (`test_sieve_element`) was added.
3. **Double Morphing Title Bug (H3/C5)**: Removed auto-morphing logic from `scene.title()` creation so it behaves predictably when explicitly morphed in user beats.
4. **Unit Tests Restored**: Restored unit testing for `scene.py` and `element.py` covering element creation, beating, stage manipulation, theme application, and handle logic. Tests run cleanly on `pytest`.
