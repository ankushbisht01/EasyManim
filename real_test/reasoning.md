# Design notes: `llm_film.py`

How the LLM explainer video was built, and why it is built that way. Written for
whoever next needs to change it — including future me.

---

## 1. What existed at the start

Three things were already done, and they constrained everything after:

| Asset | What it gave me |
|---|---|
| `tts_output/transcript.json` | 26 sections, each with `text`, `start`, `duration`, `file` |
| `tts_output/transcript.vtt` | The same timings as captions (section-level, not per-line) |
| `tts_output/*.wav` | One narration clip per section, plus a merged `full_narration.wav` |

The first thing I checked was whether those three agree with each other, because
the entire build depends on it:

```
full_narration.wav   = 721.20 s
sum of JSON sections = 721.20 s   (26 sections)
```

They agree exactly. That is the single most important fact in this project: it
means the narration is a **fixed, known timeline**, and the video's only job is
to land on it. Nothing needs to be re-timed, stretched, or guessed.

Section lengths vary a lot — the longest is act 15 at 52.0 s, the shortest is
act 14 at 12.4 s — so a uniform "one visual per section" template would have
felt padded in some places and rushed in others. Each act needed its own pacing.

The VTT turned out to add nothing over the JSON (same section-level granularity,
no per-line timings), which mattered later — see §4.

---

## 2. The environment problem, found before writing any scene code

`easymanim` imports fine, but building a scene raises:

```
ManimAdapterError: Unsupported Manim Community Edition version.
Context: installed=0.19.1, supported=>=0.20.1,<0.21
```

The package's own metadata says `Requires-Dist: manim>=0.19.0`. So
`assert_supported()` in `adapters/manim_ce.py` is stricter than the dependency
the package ships with — a clean install on Manim 0.19.x passes `pip` and then
fails at render time.

Three options:

1. Upgrade Manim globally to 0.20.1 — mutates an environment I didn't own, and
   `manimgl 1.7.2` is installed alongside it.
2. Build a project-local venv — safe, but ~500 MB duplicated for a version-pin
   string.
3. Relax the check and verify empirically that 0.19.1 works.

I took (3), after actually testing it rather than assuming. A probe scene
exercised the verbs the film would need — `label`, `panel`, `array`, `counter` +
`count_to`, `pulse`, `highlight`, `math` (LaTeX), `terminal` — and rendered
clean. Every Manim API the adapter touches (`Text(line_spacing=)`,
`MathTex(substrings_to_isolate=)`, `Indicate`, `Circumscribe`,
`ChangeDecimalToValue`, `TransformMatchingTex`, `ApplyMatrix`,
`MovingCameraScene`) exists in 0.19.1.

So the workaround is four lines:

```python
class Adapter(ManimCE020Adapter):
    def assert_supported(self) -> None:
        return None
```

**This is a workaround, not a fix.** The real fix belongs upstream in EasyManim:
either loosen `assert_supported` to match the metadata, or tighten the metadata
to match the check. Right now they disagree, and the disagreement is only
discoverable at render time.

Also confirmed up front, because discovering any of these late would have forced
a redesign: LaTeX (`latex`, `dvisvgm`) present, `ffmpeg` present, and Pango
exposing `Avenir Next` + `Menlo` so the film isn't stuck on Manim's default
serif face.

---

## 3. The hard problem: what counts as "now"

This is the part that took the most thought, and it is where a naive
implementation silently fails.

EasyManim tracks a `plan` — every action records its `run_time`, and
`Scene._elapsed()` sums them. The obvious approach is to use that as the clock:
run an act's visuals, ask how much time they took, pad the difference.

I probed it instead of trusting it:

```
                      _elapsed()   renderer.time
after one show()          0.45         0.4667
after wait(2.0)           2.45         2.4667
after a staggered show    2.90         3.2000     <-- 0.30 s of drift, in one call
```

Two separate failures:

**Frame quantisation.** A 0.45 s animation cannot occupy 0.45 s of a 15 fps
render; it occupies 7 frames = 0.4667 s. Every single animation rounds *up*.
Across ~579 animations that is many seconds of accumulated error, always in the
same direction.

**`LaggedStart` lies about its duration.** EasyManim's `play()` wraps animations
in `LaggedStart` when `stagger` is set, and `LaggedStart`'s real duration is
`run_time × (1 + lag_ratio × (n−1))` — but `_record` logs the bare `run_time`.
One staggered `show()` of a 3-element column drifted 0.30 s. `show()` applies
stagger *automatically* to `column`/`row` containers, so this would have fired
without me ever typing `stagger=`.

Neither of these is visible while developing — the video just gradually slides
off the voice, worst at the end where nobody is watching closely any more.

**Resolution:** the clock is Manim's, not EasyManim's.

```python
def now(self) -> float:
    return self._t0 + float(getattr(self.renderer, "time", 0.0))
```

`renderer.time` is ground truth: it is what the file writer actually wrote.
`_t0` offsets a partial render (see §7) onto absolute script time. `hold_until`
then pads against reality rather than against bookkeeping:

```python
def hold_until(self, when: float) -> None:
    remaining = when - self.now()
    if remaining > 1e-3:
        self.wait(remaining)
```

Note it never rewinds. Time only moves forward in a render, so if a beat
overran, the honest thing is to continue and report it — which is what the
overrun warning in `_close_act` does.

A useful consequence: because sync no longer depends on `_record` being
accurate, I was free to use `play_raw` and direct `.animate` calls wherever
they were clearer, without corrupting the timeline.

---

## 4. Cueing on phrases instead of numbers

An act needs internal timing, not just a total. The picture of a token being
shredded should land on *"gets shredded into these little pieces"*, not at some
hand-tuned `wait(4.3)`.

The VTT gave no per-line timings, so there is no exact answer available. What I
used instead:

```python
def cue(self, fragment: str) -> float:
    text = self.act["text"]
    found = text.lower().find(fragment.lower())
    return self.act["start"] + self.act["duration"] * (found / len(text))
```

Position in the section's text, mapped linearly onto the section's audio. It is
a **single speaker at a near-constant rate**, so character offset is a good
proxy for time offset.

Why this shape and not something else:

- **It reads like the script.** `self.on("Meet the token")` says what it means.
  A reviewer can check a cue against the narration without running anything.
- **It survives re-timing.** Regenerate the TTS with a different voice or speed
  and every cue moves correctly, because they are all relative to `start` and
  `duration`.
- **It fails loudly.** A fragment that isn't in the section raises `ValueError`
  naming the section. The alternative — silently returning 0 and firing the beat
  at the wrong moment — is exactly the bug class that is hardest to notice.

**Known limitation:** it assumes uniform speaking rate. Real TTS pauses at
sentence boundaries, so a cue late in a section with many short sentences drifts
a few tenths of a second early. In practice this is under the threshold where
anyone notices a visual arriving slightly before the word. If it ever matters,
the fix is forced alignment (e.g. `whisper` timestamps) to produce per-sentence
times, and `cue()` becomes a lookup instead of an estimate — the call sites
don't change.

A static checker validated all cue strings against the section texts before
spending any render time on them. It caught exactly one: `'Look at the word
"bank"'` doesn't appear, because the script writes `Look at the word "bank."`
with the period *inside* the quotes.

---

## 5. Act boundaries, and why drift is one-directional

Each act is bracketed:

```python
def _open_act(self, index):
    self.act = SECTIONS[index]
    self.hold_until(self.act["start"])
    self.add_sound(str(TTS / self.act["file"]))
```

The first version of `_close_act` had a real bug. It did `hold_until(end - 0.42)`
then an unconditional `clear_stage()`. If an act ran even slightly long, the
`hold_until` became a no-op but the 0.4 s wipe still ran — pushing past `end`.
The next act then started late, its narration was added late, and **because
`hold_until` cannot rewind, that error is permanent and accumulates.**

Measured: acts 0–3 rendered as 94.8 s against a 94.32 s budget.

The fix is to make the wipe live inside the act's own budget:

```python
room = end - self.now()
if room > 0.12:
    self.clear_stage(run_time=min(0.4, room))
leftovers = list(self.mobjects)
if leftovers:          # hard cut when there was no room to fade
    self.remove(*leftovers)
self._stage = Stage()
```

So the transition degrades from a fade, to a shorter fade, to an instant cut —
but it never borrows time from the next act. A hard cut on one act is a much
smaller defect than every subsequent act being desynced.

The `self.remove(*self.mobjects)` + `Stage()` reset is a safety net:
`clear_stage()` only hides what EasyManim's `_stage` tracked, and several verbs
(`cross_out`, `morph`, raw `play_raw` animations) can leave mobjects that it
didn't. Without the reset, stray shapes bleed into later acts.

`_close_act` also prints an overrun warning. That is how acts 3, 4 and 7 were
found and re-paced during development; the final render reports zero.

---

## 6. Per-section audio, not the merged file

`full_narration.wav` exists and would have been one line at t=0. I add the 26
individual clips instead, each at its own act start.

The reason is **iteration speed**. It makes `ACTS=8,9,10` render a correct,
narrated three-act slice — the audio comes along automatically and lands in the
right place, because each clip is anchored to its own act rather than to a
global offset. Checking one act's sync costs ~20 s of render instead of ~15
minutes for the whole film. Given how much of this project was "adjust a beat,
look at it again," that mattered more than the one-liner.

It also means the merged file is not a build dependency — regenerate any single
section's audio and only that section changes.

---

## 7. Reading the brief

> *"Don't make the visualisation text heavy. Rather keep it interactive with
> different unique elements"*

**"Not text heavy"** is straightforward and drove a hard rule: nothing on screen
is a sentence from the narration. The voice already carries the prose. On-screen
text is limited to labels — a word in a chip, an axis tag, a number. Where a
concept needed a phrase (`"reusable pieces"`, `"one at a time"`), it is a small
muted caption next to the thing it names, not a bullet.

The corollary is that **meaning has to live in motion and structure**: a word
splitting, a bar out-growing its neighbours, an arc thickening, a grid
overflowing, a memory bar fading down its length.

**"Interactive"** is the ambiguous one. A Manim render is a video file; it cannot
be clicked. I read it as *dynamic and varied* — every act should animate a
mechanism rather than present a summary, and no two acts should reuse the same
device. That reading is stated openly rather than assumed, because the other
reading (genuinely clickable — hover an attention arc, drag a token, scrub a
parameter) is a legitimate thing to want and would need a different tool
entirely: a web canvas, not Manim.

The "different unique elements" half I took literally and treated as a hard
constraint, which turned out to be the most useful design pressure in the whole
project. Forbidding repetition forced a specific visual argument for each idea
instead of a default layout.

---

## 8. The 26 devices

Each act owns one mechanism. The constraint is that no device repeats.

| # | Section | Window (s) | Device | Why this one |
|---|---|---|---|---|
| 00 | Cold Open | 0.0–32.2 | Prompt → 3 answers → all struck out → rewinding timeline | The hook is a contradiction: it works, and it knows nothing. Strike-outs make that literal, then the timeline physically travels backwards |
| 01 | Intelligence | 32.2–56.3 | Three squiggles → shared hub → clean signal | "What connects them?" is a convergence, so it is drawn as convergence |
| 02 | Intelligent Machines | 56.3–80.9 | Rulebook terminal + a decade-vs-70-years meter, then attacked | Rules are literally text, so a terminal is the honest picture; the meter makes the 7× miss visible instantly |
| 03 | Enter the LLM | 80.9–94.3 | 70 dots rain into a box; name contracts to "LLM" | Scale of data as quantity you watch arrive, not a number |
| 04 | Language Model | 94.3–120.7 | "The sky is ___" + horizontal probability bars | Prediction *is* a distribution; the blank filling in is the payoff |
| 05 | Large | 120.7–144.3 | Counter → 45 TB, then a 160-cell parameter grid being nudged | Two meanings of "large" need two pictures: volume, then parameter count |
| 06 | Response Generation | 144.3–170.4 | Database cylinder struck out; tokens emitted one at a time | Kills the wrong mental model first, then shows the right one |
| 07 | Re-Hook | 170.4–185.1 | A lens sweeps the sentence; words become numbers | A literal change of viewpoint, for a beat that is about viewpoint |
| 08 | Tokens | 185.1–206.3 | A blade sweeps through each word; pieces survive on the right | Before/after stay side by side, so the split is legible |
| 09 | Why Tokens | 206.3–245.8 | Counter 170k → 50M + overflowing wall; then an "ing" chip docking | Two reasons get two devices — one about impossibility, one about reuse |
| 10 | Vocab | 245.8–273.0 | A bordered shelf of fixed slots; a long word bounces, then splits | "Fixed" is a border you can see the word fail to enter |
| 11 | Embeddings | 273.0–304.8 | Numbers → a signed bar strip; feature pointers from below | Makes a vector something with shape, not a row of digits |
| 12 | Static Embeddings | 304.8–336.1 | Two sentences, two arcs, **one** shared strip → struck out | The bug is a collision, so it is drawn as a collision |
| 13 | Contextual Embeddings | 336.1–356.4 | A plane; "bank" pulled to the river cluster, then the money cluster | Same word, two positions — only a coordinate space shows this |
| 14 | Re-Hook | 356.4–368.8 | A spotlight cone sweeps and lands on "attention" | Pre-figures the metaphor act 16 pays off |
| 15 | Old Models | 368.8–420.8 | Cell chain + a memory meter fading; read-head crosses a long sentence | The longest act (52 s) needs a mechanism that unfolds, not a diagram |
| 16 | Attention | 420.8–449.1 | Score bars over each word; a beam that re-aims | Scores are the mechanism; the beam is the intuition |
| 17 | Self-Attention | 449.1–480.7 | "it" steps out below; arcs fan up, thickness = weight | Putting the query outside the sentence uses the whole frame and shows it querying |
| 18 | With vs Without | 480.7–512.6 | Two students side by side + a back-to-back comparison | The script is explicitly a comparison |
| 19 | Transformer | 512.6–558.6 | Sequential row stepping vs parallel row firing at once; GPU grid | Parallelism is a timing difference, so it must be shown as timing |
| 20 | Token Prediction | 558.6–590.1 | Feedback arc: each emitted token loops back into the model | Auto-regression is a loop; anything else understates it |
| 21 | Masked Models | 590.1–621.4 | Masked cells fed by arcs from **both** sides; then GPT vs BERT arrows | Bidirectionality is the entire distinction from act 20 |
| 22 | Before Transformer | 621.4–642.9 | Translate terminal with wrong output; a chatbot that breaks | Failure is best shown by showing the failure |
| 23 | After Transformer | 642.9–671.2 | Shockwave from "2017"; fields light up radially | Broad simultaneous impact wants a radial burst, not a list |
| 24 | Full Pipeline | 671.2–694.1 | Six stages; a payload traverses them, each lighting as it passes | Recap should re-walk the path, colour-coded to earlier acts |
| 25 | Outro | 694.1–721.2 | A blob grows in stages, throwing off unpredictable sparks | Emergence = capabilities appearing that weren't placed there |

---

## 9. What the visual QA pass actually caught

I rendered every act individually at 480p15 and looked at frames. This was not
optional polish — it found four defects that no amount of reading the code would
have surfaced.

**Rows ran off both edges of the frame.** Act 15's 15-word sentence laid out to
~16.4 units against a 14.2-unit frame; "The" and "orange" were cut off, and the
arc pointing back at "cat" pointed off-screen. `chip_row` now measures itself and
scales down when it exceeds `fit=12.8`:

```python
if fit and total > fit:
    row = self.adapter.make_group([c.raw for c in chips])
    row.scale(fit / total, about_point=[at[0], at[1], 0.0])
```

Centres are recomputed *after* scaling, since arcs and pointers are anchored to
them.

**`morph` strands the target's children off-stage.** This is the subtle one, and
it bit me twice. `Scene.morph` calls `morph_survivor`, which for a non-Tex pair
returns **`old_raw`** — the original mobject, transformed to look like the
target. The target's own mobjects were never added to the scene. So:

```python
self.morph(numbers, vector)          # vector now looks present...
self.emphasize(vector.children[3])   # ...but this animates nothing, silently
```

Act 11 built a bar strip this way and then tried to point at individual bars;
act 21 morphed chips into masks and then tried to morph the *masks* back into
words. Both fixed by keeping the original handle live — act 21 morphs
`chips[i]` throughout, act 11 shows the strip directly instead of morphing into
it. `morph` also force-moves the target to the old element's centre, which
separately makes "morph into something positioned elsewhere" not do what it
looks like it does.

**`emphasize` recolours the text too.** `emphasize_animation` calls
`set_color()` on the whole group, so a labelled chip becomes a coloured box with
same-coloured text — low contrast. In act 24, where six pipeline stages light up
in sequence and legibility is the entire point, it now targets the box part
only: `self.emphasize(chip["box"], color=tone)`.

**Two compositions wasted most of the frame.** Act 17 originally arced between
words in a single row, leaving the bottom 60% empty; moving the query node below
the sentence uses the full height *and* reads better. Act 24's feedback loop
arced upward through its own pipeline boxes — the sign of the arc angle was
wrong, so "feed back" was drawn crossing the thing it fed back into.

---

## 10. Verification

- Final duration: **721.200000 s** — exactly the sum of all 26 sections, to six
  decimals. No accumulated drift.
- **0 overrun warnings, 0 errors** over 579 animations.
- Frames checked against the script at known timestamps. At t=118 s the
  probability bars are up with `blue` leading, just before the voice says "So it
  bets on blue" (cue ≈119.4 s). At t=476 s `cat` is green and `mat` dimmed, on
  "That's how self-attention resolves meaning."

The exact-duration match is the strongest available signal: because every act
pads to an absolute boundary derived from the JSON, a total that lands on
721.200000 means no act borrowed time from its neighbour anywhere in the film.

---

## 11. Working on this file

```bash
# full film
python3 -m manim -qm --disable_caching llm_film.py LLMFilm      # 720p30
python3 -m manim -qh --disable_caching llm_film.py LLMFilm      # 1080p60

# iterate on a slice — carries its own narration, correct per-act timing
ACTS=8,9,10 python3 -m manim -ql --disable_caching llm_film.py LLMFilm
```

Rules of thumb if you change an act:

- **Watch the console for `! act NN overran`.** That is the only warning that
  matters. An act that overruns pushes every later act late, permanently.
- **Budget is `duration`, and it is not negotiable.** Adding a beat means
  shortening another, not extending the act.
- **Cue on phrases, never on `wait()`.** `self.on("...")` keeps intent visible
  and re-times itself if the audio is regenerated.
- **Keep content inside x ∈ [−6.6, 6.6], y ∈ [−3.5, 3.5]** (frame is
  14.222 × 8). `_place` calls `fit_to_frame`, which will silently rescale *and
  recentre* anything wider than ~13.6 — which is usually worse than the overflow
  it prevents. Hand-positioned groups set `metadata["no_fit"] = True` to opt out.
- **Don't `morph` into something you still need handles on.** See §9.
- **Avoid `stagger`** unless you have accounted for `LaggedStart`'s real
  duration. `stagger=0` still animates children individually but plays them
  together, and stays honest about its run time.

### If the narration changes

Regenerate `transcript.json` and the section `.wav`s. Everything else follows
automatically — act windows, per-act audio placement, and every phrase cue are
all derived from that file. The only manual step is fixing any `self.on(...)`
fragment whose wording changed; those raise `ValueError` naming the section
rather than failing quietly.
