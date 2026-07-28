# Roadmap: visual quality

Reviewer feedback on two videos produced with EasyManim surfaced a set of
problems. This document translates each one into a **framework** change — a gap
in the primitives, not a fix to any one scene. Where a scene worked around a
gap by hand, that hand-work is the evidence the primitive is missing.

> **Status: all five root causes are implemented** (framework only; no video
> code was touched). Verified under Manim CE 0.20.1 — e.g. a 0.5-unit and a
> 6-unit arrow now render an *identical* 0.24-unit head, and an auto-sized
> panel measurably bounds its label. See `examples/visual_quality.py` for a
> single scene exercising every addition, and `tests/test_unit/test_visual_quality.py`
> for the checks. Where it lands in code:
>
> | Change | Lands in |
> |---|---|
> | A. Box model | `components.panel`/`frame`, `scene.column`/`row`/`stack`, `geometry.py`, `scene.layout_issues`/`assert_no_overflow`, `easy check --strict/--bounds/--collisions` |
> | B. One connector | `theme.ArrowStyle`, `manim_ce._arrow` (absolute tip), `scene.arrow`/`connect` |
> | C. Type system | `theme.TypeScale.tracking`/`leading`, `scene.text`/`label`, `fonts.py` (register + warn) |
> | D. Motion | cascade in `scene.show`, `scene.pop`/`draw_on`/`slide_in`/`pulse`/`counter`/`count_to` |
> | E. Narration | `scene.beat(say=)`, `NarrationCue`, `scene.narration`, `scene.narrate`, `estimate_speech` |
>
> The one deliberate follow-up: **C bundles no font files** — the registration
> hook and missing-font *warning* ship, and `easymanim/assets/fonts/` is ready,
> but dropping in a sans + mono face is left to whoever picks the faces.

## What the reviewers said, and what it means for the framework

| Reviewer note | Video | Root cause in the framework | Addressed by |
|---|---|---|---|
| Box does not bound its contents | IBM | `rect`/`panel` take explicit `width, height`; nothing measures the label | **A. Box model** |
| Text overflows outside the box | IBM | same — label is centered in a hand-guessed box | **A. Box model** |
| A lot of text on each frame | Limits | no layout manager pushes back on crowding; authors hand-place at `(x, y)` | **A. Box model** |
| Inconsistent arrows | IBM | tip size is *length-relative*; three divergent code paths | **B. One connector** |
| Uneven spacing between letters | IBM | heavy monospace use + system-font dependence + no tracking control | **C. Type system** |
| Elements are not interactive/fun | IBM | transition vocabulary is fade / write / create only, used uniformly | **D. Motion** |
| Visuals do not align with narration | Limits | narration is an external pipeline; nothing ties a beat to its spoken line | **E. Narration timeline** |
| A lot of text (again) | Limits | on-screen prose substitutes for a voice track that is not part of authoring | **E. Narration timeline** |

Five root causes. They are ordered below by leverage: **A** alone answers three
of the notes and underpins two more.

---

## A. A content-aware box model  ·  P0

**The gap.** Every container is sized by hand:

```python
self.rect(width, height, ...)          # explicit dimensions
self.panel(4.6, 2.0, at=(-3.4, 0.6), text="The Skeptic", ...)
```

Nothing measures the text. If the label is wider than the guessed box, it spills
out ("text overflowing outside the box"). If it is narrower, the box is too big.
The reviewer's "box is not bounding correctly" is this, exactly. And because the
only way to place anything is `at=(x, y)`, authors hand-pack a frame until it is
crowded — the "too much text" note.

**The change — three layers, each building on primitives that already exist**
(`Element.size`, `Element.at()`, and dry-run `width`/`height`, all added in the
last migration):

1. **Containers size to their content.** When `width`/`height` are omitted,
   `panel` measures its label and grows to fit plus padding:

   ```python
   self.panel(text="The Skeptic", sub="believes nothing", pad="md")   # no w, h
   box = self.frame(child, pad="sm", stroke="accent")                 # wrap anything
   ```

   A box can never be smaller than what it holds. Overflow becomes structurally
   impossible rather than a thing you eyeball.

2. **Real auto-layout owns positioning.** Today `Layout.row/column/grid` only
   nudge pre-built mobjects apart. Promote them to first-class containers that
   *place and space* children on a shared grid, align their edges, and report
   their own bounds:

   ```python
   panel = self.column(
       self.label("Homework", size="note", color="warning"),
       self.math(r"\frac{n}{n^2+1} \to 0"),
       self.math(r"\text{find } \varepsilon \text{ that kills } 0,1,0,2,\ldots"),
       gap="sm", align="center",
   )
   self.show(panel, at="center")
   ```

   Authors stop writing `at=(0, -2.3)`, `at=(0, -2.85)`, `at=(0, -3.35)` and
   stop colliding.

3. **Dry-run catches overflow and collisions.** The dry-run adapter now returns
   real `width`/`height`, so `easy check` can measure the built scene and fail on:
   - a label wider/taller than its panel,
   - two shown elements whose boxes overlap,
   - anything past the frame edge.

   This is the highest-value item in the whole document: it turns "a reviewer
   noticed it" into "CI noticed it", with no rendering. It is the natural home
   for a `scene.assert_no_overflow()` used in tests.

**Why framework, not scene.** Overflow is not a property of one label at one
coordinate; it is the absence of a measure-then-size contract that every
container should honor.

---

## B. One connector, with absolute tip geometry  ·  P1

**The gap.** Grounded in `adapters/manim_ce.py`:

```python
def make_arrow(...):
    return self.m.Arrow(..., max_tip_length_to_length_ratio=0.3)
```

`max_tip_length_to_length_ratio` makes the arrowhead a fraction of the arrow's
**length** — so a short arrow gets a large head and a long arrow a small one.
That is precisely the IBM→Intel→ARM screenshot: two arrows, two different heads.
On top of that there are three separate code paths — `make_arrow`,
`make_connector`, and `make_line` + `add_tip` — with different geometry, and the
scene-level `arrow()` default width (3.0) is routinely overridden ad hoc (2.0,
2.2, 2.5, 3.5).

**The change.**

1. **Arrow style lives in the theme**, in absolute scene units:

   ```python
   @dataclass(frozen=True)
   class ArrowStyle:
       tip_length: float = 0.22     # fixed, not a ratio of arrow length
       stroke_width: float = 3.0
       buff: float = 0.1
   ```

   Every arrow reads these unless a call explicitly overrides, so all arrows in
   a scene are identical by construction.

2. **`connect(a, b)` is the primary join** — anchored to element boundaries via
   the existing `.at()` anchors, so arrows always start and end cleanly on box
   edges. `arrow(p, q)` (free coordinates) shares the *same* tip/stroke code.
   The divergent `make_connector` is retired.

**Why framework.** Consistency cannot be an author's responsibility; it has to be
the default the primitive emits.

---

## C. A real type system, and deterministic fonts  ·  P1

**The gap.** Investigated directly: the sans face (Helvetica Neue) kerns
correctly here. The "uneven spacing" the reviewer saw is **monospace** — Menlo's
fixed advance width reads as loose, ragged gaps, and the framework uses mono
heavily (terminals, code, tables, every `mono=True` label). Two deeper problems
sit behind it:

- **Fonts are resolved from the system.** They happen to exist on this machine.
  On a machine without them, Pango substitutes silently and the result can be
  genuinely bad — with no warning. Output is not reproducible across machines.
- **There is no typographic control** beyond size and colour: no letter spacing
  (tracking), no line spacing (leading), no ligature policy.

**The change.**

1. **Bundle the fonts** (one sans, one mono) inside the package and register them
   with Manim/Pango at import. Rendering becomes identical everywhere. Warn — do
   not silently substitute — when a requested face is missing.
2. **Extend the type tokens** (`theme.type` already exists) with `tracking` and
   `leading`, and thread them through `label`/`text`.
3. **Use a tighter mono** chosen for screen legibility, and treat monospace as
   "machine speech" only (terminals, code) rather than a general body style, so
   the ragged look stops leaking into prose.

**Why framework.** "Looks the same on every machine" and "has typographic
controls at all" are platform guarantees, not per-scene choices.

---

## D. A livelier motion vocabulary  ·  P2

**The gap.** The transition set is `write / create / grow / fade`, applied
uniformly, plus a limited `reveal`. Everything enters by fading and then sits
still — the "not interactive and fun" note. Nothing draws an arrow on, counts a
number up, pops an element in, or gives a frame any life.

**The change — additive, low-risk, raises the ceiling:**

- **Stagger by default** for containers: showing a `column` cascades its
  children instead of popping the group at once.
- **More entrance/emphasis verbs**: `draw_on` (trace a line/arrow tip-first),
  `pop` (scale-in), `slide_in(from_="left")`, `pulse`/`glow` for emphasis,
  `count_to(n)` for numbers, and path-following motion for the "pulse travels the
  stack" idiom that currently uses bare `slide` hops.
- **Optional ambient life**: a subtle idle drift/breathe toggle so static frames
  are not dead frames.

**Why framework.** Authors reach for what the verbs make easy. A thin verb set is
why every beat looks like a fade.

---

## E. Narration as a first-class timeline concept  ·  P2 (strategic)

**The gap.** Narration is a separate folder, a separate virtualenv, and a
`narrate.py` that reconstructs the timeline and hand-authors timestamps against
it. Two consequences map straight to reviewer notes:

- **"Visuals don't align with narration."** Nothing in the framework ties a
  visual beat to its spoken line; alignment is manual and drifts. (The narration
  tool already had to reverse-engineer beat durations and reconcile against
  `concat.txt` — that reconciliation work *is* the missing abstraction.)
- **"A lot of text."** Because the voice is not part of authoring, authors put
  the words on screen. A frame ends up carrying the sentence that a narrator
  should be speaking.

**The change — a direction, not a sprint:**

- **A beat carries an optional narration cue, and the cue drives the timing.**
  The spoken length of the line sets how long its visual holds — so
  `self.wait("read")` generalizes from "guess from word count" to "exactly as
  long as this sentence takes to say." Alignment stops being hand-tuned.

  ```python
  with self.beat(say="The Skeptic names any tolerance you like."):
      self.show(band)          # on screen for exactly that sentence
  ```

- **A managed caption region**: one transient line at a time, auto-cleared —
  the same discipline the `LectureScene.say()` helper reinvented by hand, made
  native, so on-screen prose is a single caption backed by a voice rather than a
  wall of labels.
- **One build emits video + aligned audio** from the same timeline, folding the
  external pipeline back into `easy render`.

**Why framework.** The alignment problem is intrinsic: a spoken word and a drawn
thing share a clock. If the framework does not own that clock, every video
re-solves it by hand — which is exactly what happened twice.

---

## Suggested order

1. **A. Box model** (P0) — biggest leverage; answers three notes, unblocks the
   "too much text" ones, and the dry-run overflow check makes regressions
   testable. Builds directly on `Element.size`/`.at()`/dry-run bounds that are
   already in place.
2. **B. One connector** (P1) — small, self-contained, high visual payoff.
3. **C. Type system + bundled fonts** (P1) — medium; the determinism win matters
   the moment anyone runs this on another machine.
4. **D. Motion vocabulary** (P2) — additive polish, ship incrementally.
5. **E. Narration timeline** (P2) — the strategic bet; largest surface, but it
   dissolves the two Limits notes at the root instead of trimming word counts.

## A note on making quality testable

Threads through all of the above: **the dry-run adapter should be the source of
truth for geometry.** It now measures text and boxes, so overflow, overlap, and
out-of-frame content can all be asserted in `easy check` / unit tests without
rendering a frame. Every reviewer note in the "bounding / overflow / crowding"
family becomes a test that fails in CI rather than a thing a human has to catch.
That is the difference between fixing these two videos and making the class of
problem hard to reintroduce.
