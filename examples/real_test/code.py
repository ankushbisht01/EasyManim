"""A narration-synced visual film for the LLM script, written with EasyManim.

The narration is already recorded and timestamped: ``tts_output/transcript.json``
gives, for each of the 26 sections, its ``start``, ``duration`` and ``.wav``.
This module turns that into a video where every visual beat is pinned to the
words being spoken.

Two ideas do the work:

* **The clock is Manim's, not ours.** ``now()`` reads ``renderer.time``, so
  frame quantisation and lagged animations can never let the picture drift
  from the voice. Each act pads itself to land exactly on the next boundary.
* **Cues are phrases, not numbers.** ``self.on("Meet the token")`` waits until
  the narration is estimated to reach that phrase, so the code reads like the
  script and survives re-timing.

Every act uses a *different* visual device — a shredder, a spotlight, a
feedback loop, a plane, a radial burst — so nothing repeats its predecessor,
and on-screen prose stays down to short labels.

Render::

    python3 -m manim -qm --disable_caching llm_film.py LLMFilm

Render a slice while iterating (acts are 0-25)::

    ACTS=8,9,10 python3 -m manim -ql --disable_caching llm_film.py LLMFilm
"""

from __future__ import annotations

import json
import os
import random
from pathlib import Path

from easymanim import Scene, Theme
from easymanim.adapters.manim_ce import ManimCE020Adapter
from easymanim.stage import Stage

ROOT = Path(__file__).resolve().parent
TTS = ROOT / "tts_output"
TRANSCRIPT = TTS / "transcript.json"

#: The recorded narration is not committed (it is ~26 audio files), so the
#: module stays importable without it — tooling that merely imports this file
#: should not crash. Building the scene without the transcript raises instead,
#: with a message that says what is missing.
SECTIONS = json.loads(TRANSCRIPT.read_text()) if TRANSCRIPT.exists() else []


class Adapter(ManimCE020Adapter):
    """EasyManim's adapter pins Manim 0.20.x; 0.19.1 renders every verb used here.

    The package's own metadata asks only for ``manim>=0.19.0``, so the pin in
    ``assert_supported`` is stricter than the dependency it ships with. Relaxing
    it here keeps the film buildable on the installed Manim instead of forcing
    an upgrade of the environment.
    """

    def assert_supported(self) -> None:
        return None


THEME = Theme.dark().with_(
    canvas={"background": "#0B0E14"},
    colors={
        "text": "#ECEFF4",
        "muted": "#66707F",
        "accent": "#5AA9FF",
        "success": "#4ADE80",
        "warning": "#FBBF24",
        "danger": "#F87171",
        "surface": "#161B24",
    },
    font="Avenir Next",
    mono_font="Menlo",
    timing={"show": 0.5, "write": 0.8, "morph": 0.9, "hide": 0.4, "emphasize": 0.55},
    type={"title": 44, "heading": 30, "body": 22, "note": 17, "small": 13},
    arrows={"tip_length": 0.2, "stroke_width": 3.0, "buff": 0.12},
)


class LLMFilm(Scene):
    """26 acts, each locked to its own slice of the recorded narration."""

    theme = THEME
    adapter_factory = Adapter

    # ------------------------------------------------------------------ clock
    def build(self) -> None:
        if not SECTIONS:
            raise FileNotFoundError(
                f"Narration transcript not found at {TRANSCRIPT}. "
                "This film is driven by a recorded voice track; see reasoning.md "
                "for how the transcript and its .wav files are produced."
            )
        wanted = os.environ.get("ACTS")
        self.acts = (
            [int(a) for a in wanted.split(",")] if wanted else list(range(len(SECTIONS)))
        )
        # Rendering a slice still uses absolute script times; this offset maps
        # them onto a render that starts at zero.
        self._t0 = SECTIONS[self.acts[0]]["start"]

        for index in self.acts:
            self._open_act(index)
            getattr(self, f"act_{index:02d}")()
            self._close_act(index)

    def now(self) -> float:
        """Script time, in seconds — Manim's own clock, offset to the script."""
        return self._t0 + float(getattr(self.renderer, "time", 0.0))

    def hold_until(self, when: float) -> None:
        """Wait until script time ``when``. Never rewinds if a beat overran."""
        remaining = when - self.now()
        if remaining > 1e-3:
            self.wait(remaining)

    def cue(self, fragment: str) -> float:
        """Script time the narration is estimated to reach ``fragment``.

        The voice is one speaker at a near-constant rate, so position within
        the section's text is a good proxy for position within its audio.
        """
        text = self.act["text"]
        found = text.lower().find(fragment.lower())
        if found < 0:
            raise ValueError(
                f"Cue {fragment!r} is not in section {self.act['section']!r}."
            )
        return self.act["start"] + self.act["duration"] * (found / len(text))

    def on(self, fragment: str) -> None:
        """Hold until the narration reaches ``fragment``."""
        self.hold_until(self.cue(fragment))

    def at_frac(self, fraction: float) -> None:
        """Hold until ``fraction`` of the way through the current act."""
        self.hold_until(self.act["start"] + self.act["duration"] * fraction)

    def _open_act(self, index: int) -> None:
        self.act = SECTIONS[index]
        self.hold_until(self.act["start"])
        self.add_sound(str(TTS / self.act["file"]))

    def _close_act(self, index: int) -> None:
        end = self.act["start"] + self.act["duration"]
        overrun = self.now() - end
        if overrun > 0.05:
            print(f"  ! act {index:02d} overran its narration by {overrun:.2f}s")
        self.hold_until(end - 0.42)
        # The wipe has to fit inside the act's own budget: overspending here
        # would push the next act's narration late, and drift never recovers.
        room = end - self.now()
        if room > 0.12:
            self.clear_stage(run_time=min(0.4, room))
        leftovers = list(self.mobjects)
        if leftovers:  # a hard cut when there was no room to fade
            self.remove(*leftovers)
        self._stage = Stage()
        self.hold_until(end)

    # ------------------------------------------------- shared shape vocabulary
    def chip(
        self,
        text: str,
        at: tuple[float, float],
        *,
        w: float | None = None,
        h: float = 0.62,
        size: str = "note",
        color: str = "text",
        stroke: str = "muted",
        fill: str | None = "surface",
        opacity: float = 0.55,
    ):
        """A labelled pill — the film's atom for a word, a token, a component."""
        piece = self.panel(
            w,
            h,
            at=at,
            text=text,
            size=size,
            fill=fill,
            stroke=stroke,
            opacity=opacity,
            text_color=color,
            pad="sm",
        )
        piece.metadata["no_fit"] = True
        return piece

    def chip_row(self, words, at, *, gap=0.16, fit=12.8, **style):
        """Chips laid out left-to-right, centred on ``at`` and kept on screen."""
        chips = [self.chip(word, (0.0, 0.0), **style) for word in words]
        widths = [c.metadata["box_size"][0] for c in chips]
        total = sum(widths) + gap * (len(chips) - 1)
        x = at[0] - total / 2
        for chip, width in zip(chips, widths, strict=False):
            self.adapter.place(chip.raw, at=(x + width / 2, at[1]))
            x += width + gap
        if fit and total > fit:
            # A long sentence shrinks to stay in frame rather than running off it.
            row = self.adapter.make_group([c.raw for c in chips])
            row.scale(fit / total, about_point=[at[0], at[1], 0.0])
        for chip in chips:
            chip.metadata["center"] = self.centre(chip)
        return chips

    def centre(self, element) -> tuple[float, float]:
        point = element.raw.get_center()
        return (float(point[0]), float(point[1]))

    def arc(self, start, end, *, angle=-0.85, color="accent", width=3.0, opacity=1.0):
        """A curved connection — used wherever a straight arrow would read flat."""
        manim = self.adapter.m
        raw = manim.ArcBetweenPoints(
            [start[0], start[1], 0.0],
            [end[0], end[1], 0.0],
            angle=angle,
            color=self.theme.colors.resolve(color),
            stroke_width=width,
        )
        raw.set_stroke(opacity=opacity)
        return self._wrap(raw, kind="arc")

    def squiggle(self, at, *, w=1.7, h=0.75, n=10, color="muted", seed=0):
        """A jagged polyline: the film's picture of messy, unstructured input."""
        rng = random.Random(seed)
        points = [
            (at[0] - w / 2 + w * i / (n - 1), at[1] + rng.uniform(-h / 2, h / 2))
            for i in range(n)
        ]
        segments = [
            self.line(points[i], points[i + 1], color=color, width=3.0)
            for i in range(n - 1)
        ]
        group = self.group(*segments)
        group.metadata["no_fit"] = True
        return group

    def strip(self, at, values, *, bar_w=0.17, gap=0.055, unit=0.85, color="accent"):
        """A row of signed bars around a baseline — the film's picture of a vector."""
        total = len(values) * bar_w + (len(values) - 1) * gap
        x = at[0] - total / 2 + bar_w / 2
        bars = []
        for value in values:
            height = max(0.05, abs(value) * unit)
            tone = color if value >= 0 else "warning"
            bars.append(
                self.rect(
                    bar_w,
                    height,
                    at=(x, at[1] + (height / 2 if value >= 0 else -height / 2)),
                    fill=tone,
                    stroke=tone,
                    opacity=0.9,
                    stroke_width=0.0,
                )
            )
            x += bar_w + gap
        base = self.line(
            (at[0] - total / 2 - 0.1, at[1]), (at[0] + total / 2 + 0.1, at[1]),
            color="muted", width=1.4,
        )
        group = self.group(base, *bars)
        group.children = bars
        group.metadata["no_fit"] = True
        group.metadata["center"] = at
        return group

    def bars_h(self, rows, at, *, unit=3.2, step=0.62, color="accent"):
        """Horizontal magnitude bars with left-hand labels: [(name, 0..1), ...]."""
        built = []
        for i, (name, value) in enumerate(rows):
            y = at[1] - i * step
            label = self.label(name, at=(at[0] - 0.25, y), size="note", align="right")
            width = max(0.06, value * unit)
            bar = self.rect(
                width,
                0.3,
                at=(at[0] + 0.15 + width / 2, y),
                fill=color,
                stroke=color,
                opacity=0.9,
                stroke_width=0.0,
            )
            built.append((label, bar))
        return built

    def sweep_line(self, x, *, top=1.2, bottom=-1.2, color="warning"):
        return self.line((x, top), (x, bottom), color=color, width=3.0)

    # =====================================================================
    # ACT 00 — a prompt, three answers, and a rewind
    # =====================================================================
    def act_00(self) -> None:
        bar = self.chip(
            "how do these things actually work?",
            (0.0, 2.5),
            w=8.4,
            h=1.0,
            size="body",
            stroke="accent",
        )
        self.show(bar, transition="pop")

        self.on("Two seconds later")
        answers = [
            self.chip(name, (x, 0.6), w=2.8, h=1.6, size="body", stroke=tone)
            for name, x, tone in (
                ("a poem", -3.4, "accent"),
                ("your code, debugged", 0.0, "success"),
                ("quantum physics", 3.4, "warning"),
            )
        ]
        self.show(answers[0], transition="pop")
        self.on("Or debugged your code")
        self.show(answers[1], transition="pop")
        self.on("Or explained quantum")
        self.show(answers[2], transition="pop")

        self.on("Here's the strange part")
        machine = self.chip("the machine", (0.0, -1.9), w=4.0, h=0.9, stroke="danger")
        self.show(machine, transition="pop")

        self.on("doesn't know what a poem is")
        self.cross_out(answers[0], run_time=0.5)
        self.on("never seen quantum physics")
        self.cross_out(answers[2], run_time=0.5)
        self.on("doesn't even know what a word is")
        self.cross_out(answers[1], run_time=0.5)

        self.on("So how does it work?")
        self.hide(*answers, bar)
        question = self.label("?", at=(0.0, 0.9), size=100, color="accent")
        self.show(question, transition="pop")

        # Rewind: a timeline the marker walks backwards along.
        self.on("we're going to dig")
        self.hide(question, machine)
        track = self.line((-6.0, 0.0), (6.0, 0.0), color="muted", width=2.0)
        stops = [(5.2, "2022"), (1.6, "2017"), (-2.4, "1950s"), (-5.6, "?")]
        marks = [self.dot((x, 0.0), color="muted", radius=0.09) for x, _ in stops]
        years = [
            self.label(name, at=(x, -0.75), size="note", color="muted")
            for x, name in stops
        ]
        self.show(track, *marks, *years, run_time=0.6)

        marker = self.dot((5.2, 0.0), color="accent", radius=0.16)
        self.show(marker, transition="pop", run_time=0.4)
        self.on("Not back to 2022")
        self.emphasize(years[0], color="text", run_time=0.4)
        self.on("Not to 2017")
        self.slide(marker, (1.6, 0.0), run_time=0.7)
        self.emphasize(years[1], color="text", run_time=0.4)
        self.on("all the way back")
        self.travel(marker, [(-2.4, 0.0), (-5.6, 0.0)], run_time=0.8)

        self.on("What does it even mean")
        older = self.label("what is intelligence?", at=(0.0, 1.7), size="heading")
        self.write(older)
        self.pulse(older, scale=1.08)

    # =====================================================================
    # ACT 01 — three messy inputs, one shared shape
    # =====================================================================
    def act_01(self) -> None:
        rows = [
            ("a math problem", "Solving a math problem"),
            ("a joke", "Understanding a joke"),
            ("a voice on a bad line", "Recognizing your friend's voice"),
        ]
        ys = [1.9, 0.3, -1.3]
        messes, labels, outs = [], [], []

        for i, ((name, phrase), y) in enumerate(zip(rows, ys, strict=False)):
            self.on(phrase)
            mess = self.squiggle((-4.4, y), seed=i * 7, color="danger")
            tag = self.label(name, at=(-4.4, y - 0.95), size="small", color="muted")
            out = self.dot((4.4, y), color="success", radius=0.13)
            link = self.arrow((-3.2, y), (4.0, y), color="muted")
            self.show(mess, tag, run_time=0.45)
            self.draw_on(link, run_time=0.4)
            self.show(out, transition="pop", run_time=0.35)
            messes.append(mess)
            labels.append(tag)
            outs.append(link)

        self.on("What connects them?")
        hub = self.chip("process", (0.4, 0.3), w=2.4, h=0.85, stroke="accent")
        self.show(hub, transition="pop")
        self.pulse(hub, color="accent")

        self.on("You do this without thinking")
        self.dim(*labels, amount=0.6, run_time=0.5)
        self.pulse(hub, scale=1.2, color="success")

        self.on("For seventy years")
        machine = self.chip("a machine", (0.4, -2.7), w=3.2, h=0.8, stroke="danger")
        self.show(machine, transition="pop")
        self.cross_out(machine, run_time=0.6)

    # =====================================================================
    # ACT 02 — a rulebook that cannot keep up
    # =====================================================================
    def act_02(self) -> None:
        era = self.label("1950s", at=(-5.2, 3.0), size="heading", color="muted")
        self.write(era)

        self.on("Build a machine that thinks")
        dream = self.chip("a machine that thinks", (0.0, 2.9), w=5.6, h=0.8, stroke="accent")
        self.show(dream, transition="pop")

        # How long they thought it would take, against how long it took.
        self.on("take a decade")
        guess = self.meter(1, at=(-3.4, 1.6), width=1.0, height=0.34, color="success")
        guess_tag = self.label("a decade", at=(-3.4, 1.1), size="small", color="muted")
        self.show(guess, guess_tag, run_time=0.5)
        self.on("off by about seventy years")
        actual = self.meter(7, at=(1.6, 1.6), width=6.0, height=0.34, color="danger")
        actual_tag = self.label("seventy years", at=(1.6, 1.1), size="small", color="muted")
        self.show(actual, actual_tag, run_time=0.6)

        self.on("The first attempts were rule-based")
        book = self.terminal(
            [
                ('if input == "hello"      -> "hi there"', "success"),
                ('if input == "bye"        -> "goodbye"', "success"),
                ('if input == "thanks"     -> "you\'re welcome"', "success"),
            ],
            at=(0.0, -1.2),
            width=8.2,
            title="the rulebook",
        )
        self.show(book, run_time=0.7)

        self.on("Completely useless")
        self.on("It has sarcasm")
        attacks = ["sarcasm", "metaphor", "slang", "a brand-new sentence"]
        cues = ["It has sarcasm", "Metaphors", "Slang that changes", "no human has ever said"]
        flying = []
        for i, (word, phrase) in enumerate(zip(attacks, cues, strict=False)):
            self.on(phrase)
            chip = self.chip(word, (-5.0 + i * 3.3, -3.3), stroke="danger", color="danger")
            self.show(chip, transition="pop", run_time=0.35)
            flying.append(chip)

        self.on("You can't write a rule")
        self.cross_out(book, color="danger", run_time=0.8)

    # =====================================================================
    # ACT 03 — stop writing rules, start pouring in examples
    # =====================================================================
    def act_03(self) -> None:
        rules = self.chip("rules", (-4.6, 2.2), w=2.4, h=0.8, stroke="danger")
        self.show(rules, transition="pop", run_time=0.4)
        self.on("we don't teach the machine any rules")
        self.cross_out(rules, run_time=0.45)

        self.on("billions of examples")
        rng = random.Random(3)
        drops = [
            self.dot((rng.uniform(-5.5, 5.5), rng.uniform(1.4, 3.4)),
                     color="accent", radius=0.055)
            for _ in range(70)
        ]
        box = self.chip("", (0.0, -1.9), w=7.0, h=1.5, stroke="accent")
        self.show(box, run_time=0.3)
        self.show(*drops, run_time=0.4)
        self.play_raw(
            *[d.raw.animate.move_to([rng.uniform(-3.2, 3.2), -1.9, 0]) for d in drops],
            run_time=1.1,
        )
        self.play_raw(*[d.raw.animate.set_opacity(0.18) for d in drops], run_time=0.35)

        self.on("That idea has a name")
        name = self.label("Large  Language  Model", at=(0.0, -1.9), size="heading")
        self.show(name, transition="pop", run_time=0.5)
        self.on("LLM for short")
        self.morph(name, self.label("LLM", size=64, color="accent"), run_time=0.7)

    # =====================================================================
    # ACT 04 — a model is a bet on the next word
    # =====================================================================
    def act_04(self) -> None:
        prompt = self.chip_row(
            ["The", "sky", "is"], (-2.2, 2.4), w=1.35, h=0.72, size="body"
        )
        blank = self.chip("", (0.4, 2.4), w=1.35, h=0.72, stroke="accent", fill=None)
        self.show(*prompt, blank, run_time=0.6)

        self.on("What the model really does is predict")
        verb = self.label("predict", at=(4.2, 2.4), size="heading", color="accent")
        self.write(verb)

        self.on("read millions of sentences")
        rows = [("blue", 0.71), ("falling", 0.09), ("clear", 0.07), ("the limit", 0.05)]
        built = self.bars_h(rows, (-1.4, 0.6), unit=3.4, step=0.72)
        for label, bar in built:
            self.show(label, bar, run_time=0.35)

        self.on("So it bets on blue")
        winner_label, winner_bar = built[0]
        self.emphasize(winner_bar, winner_label, color="success", run_time=0.3)
        self.dim(*[part for pair in built[1:] for part in pair], amount=0.65, run_time=0.25)
        filled = self.chip(
            "blue",
            (0.4, 2.4),
            w=1.35,
            h=0.72,
            stroke="success",
            color="success",
            size="body",
        )
        self.morph(blank, filled, run_time=0.4)

    # =====================================================================
    # ACT 05 — the two things "large" means
    # =====================================================================
    def act_05(self) -> None:
        self.on("GPT-3 was trained on roughly")
        counter = self.counter(0, at=(-3.2, 2.0), size=64, color="accent")
        unit = self.label("TB of text", at=(-3.2, 1.1), size="note", color="muted")
        self.show(counter, unit, run_time=0.4)
        self.count_to(counter, 45, run_time=2.0)

        self.on("Every book, article, and web page")
        library = self.units(96, cols=24, at=(2.6, 1.7), cell=0.16, gap=0.05,
                             fill="accent", stroke="accent", opacity=0.55)
        self.show(library, run_time=0.8)
        self.on("a thousand lifetimes")
        self.pulse(library, scale=1.06, color="accent")

        self.on("hundreds of billions of internal knobs")
        knobs = self.units(160, cols=40, at=(0.0, -1.4), cell=0.14, gap=0.045,
                           fill="surface", stroke="muted", opacity=0.7)
        tag = self.label("parameters", at=(0.0, -2.6), size="note", color="muted")
        self.show(knobs, tag, run_time=0.8)

        self.on("Each one gets nudged")
        rng = random.Random(11)
        picks = rng.sample(list(knobs.children), 46)
        self.emphasize(*picks, color="warning", run_time=0.6)
        self.emphasize(*rng.sample(list(knobs.children), 46), color="success", run_time=0.6)
        self.pulse(knobs, scale=1.03, color="success")

    # =====================================================================
    # ACT 06 — no database, just one token after another
    # =====================================================================
    def act_06(self) -> None:
        question = self.chip(
            "What's the capital of France?",
            (0.0, 2.7),
            w=7.2,
            h=0.85,
            size="body",
        )
        self.show(question, transition="pop")

        self.on("it doesn't fetch")
        manim = self.adapter.m
        colour = self.theme.colors.danger
        cylinder = self.group(
            self._wrap(
                manim.Ellipse(width=2.2, height=0.6, color=colour).move_to([-4.2, 0.9, 0]),
                kind="disc",
            ),
            self._wrap(
                manim.Rectangle(
                    width=2.2, height=1.1, color=colour, stroke_width=2
                ).move_to([-4.2, 0.35, 0]),
                kind="body",
            ),
            self._wrap(
                manim.Ellipse(width=2.2, height=0.6, color=colour).move_to([-4.2, -0.2, 0]),
                kind="disc",
            ),
        )
        cylinder.metadata["no_fit"] = True
        store_tag = self.label("a database", at=(-4.2, -1.1), size="note", color="muted")
        self.draw_on(cylinder, run_time=0.6)
        self.show(store_tag, run_time=0.3)
        self.on("It has no database")
        self.cross_out(cylinder, run_time=0.6)

        self.on("It writes the answer, word by word")
        words = ["The", "capital", "of", "France", "is", "Paris"]
        slots = self.chip_row(words, (0.9, -1.9), w=1.5, h=0.7, size="note")
        cues = [
            "First it predicts",
            'come after "The"',
            "Then it keeps going",
            "Each step is just prediction",
            "Very fancy prediction",
            "But prediction",
        ]
        for slot, phrase in zip(slots, cues, strict=False):
            self.on(phrase)
            self.show(slot, transition="pop", run_time=0.28)
        self.emphasize(slots[-1], color="success", run_time=0.4)

    # =====================================================================
    # ACT 07 — the model does not see what you see
    # =====================================================================
    def act_07(self) -> None:
        sentence = self.chip_row(
            ["how", "does", "it", "stay", "on", "topic", "?"],
            (0.0, 1.6),
            w=1.35,
            h=0.7,
        )
        self.show(*sentence, run_time=0.6)

        self.on("how does it write a whole essay")
        essay = self.units(40, cols=20, at=(0.0, 0.2), cell=0.2, gap=0.06,
                           fill="accent", stroke="accent", opacity=0.5)
        self.show(essay, run_time=0.6)
        self.on("How does it stay on topic")
        self.pulse(essay, scale=1.05, color="accent")

        self.on("here's a secret")
        self.hide(essay)
        lens = self.circle(1.15, stroke="warning")
        self.show(lens, at=(-4.6, 1.6), transition="pop", run_time=0.4)
        self.on("The model doesn't see words the way you do")
        self.slide(lens, (4.6, 1.6), run_time=1.2)
        # Behind the lens, words were never words.
        blocks = [
            self.chip(str(2043 + i * 517), self.centre(chip), w=1.35, h=0.7,
                      size="small", stroke="warning", color="warning")
            for i, chip in enumerate(sentence)
        ]
        self.morph(self.group(*sentence), self.group(*blocks), run_time=0.6)

    # =====================================================================
    # ACT 08 — the shredder
    # =====================================================================
    def act_08(self) -> None:
        title = self.label("token", at=(0.0, 3.1), size="heading", color="accent")
        self.write(title)

        rows = [
            ("hello", ["hello"], 1.7, "The word \"hello\" is one token"),
            ("tokenization", ["token", "ization"], 0.1, "gets split into"),
            ("unbelievable", ["un", "believ", "able"], -1.5, "might become three"),
        ]
        for word, pieces, y, phrase in rows:
            self.on(phrase)
            whole = self.chip(word, (-4.2, y), w=3.6, h=0.8, size="body")
            self.show(whole, transition="pop", run_time=0.3)

            # The blade passes through the word; what survives is on the right.
            cut = self.sweep_line(-6.2, top=y + 0.65, bottom=y - 0.65)
            self.show(cut, run_time=0.12)
            self.slide(cut, (6.2, y), run_time=0.5)
            self.hide(cut, run_time=0.12)

            shreds = self.chip_row(
                pieces, (2.6, y), h=0.8, size="body", stroke="accent", color="accent",
            )
            self.show(*shreds, transition="pop", run_time=0.3)
            self.dim(whole, amount=0.55, run_time=0.2)

        self.on("gets shredded into these little pieces")
        self.pulse(title, scale=1.15, color="accent")

    # =====================================================================
    # ACT 09 — why not just use words? (two reasons, two devices)
    # =====================================================================
    def act_09(self) -> None:
        self.on("English alone has over")
        counter = self.counter(0, at=(0.0, 2.4), size=58, color="accent")
        tag = self.label("words to know", at=(0.0, 1.6), size="note", color="muted")
        self.show(counter, tag, run_time=0.4)
        self.count_to(counter, 170000, run_time=1.6)

        self.on("Add every language on Earth")
        self.count_to(counter, 50000000, run_time=2.0)
        self.emphasize(counter, color="danger", run_time=0.4)

        self.on("impossible to build")
        wall = self.units(240, cols=60, at=(0.0, 0.3), cell=0.105, gap=0.03,
                          fill="danger", stroke="danger", opacity=0.55)
        self.show(wall, run_time=0.7)
        self.pulse(wall, scale=1.04, color="danger")

        self.on("Tokens fix that")
        self.hide(wall, counter, tag)
        small = self.units(60, cols=20, at=(0.0, 1.9), cell=0.16, gap=0.05,
                           fill="success", stroke="success", opacity=0.6)
        small_tag = self.label("reusable pieces", at=(0.0, 1.1), size="note", color="muted")
        self.show(small, small_tag, run_time=0.6)

        self.on("even one it has never seen")
        self.pulse(small, scale=1.06, color="success")

        # Second reason: one chunk, learned once, paying off everywhere.
        self.on('The chunk "ing"')
        suffix = self.chip("ing", (0.0, -0.4), w=1.3, h=0.75, size="body",
                           stroke="warning", color="warning")
        self.show(suffix, transition="pop", run_time=0.4)

        self.on("Teach the model once")
        stems = ["runn", "jump", "dream"]
        xs = [-3.9, -0.2, 3.5]
        stem_chips = [
            self.chip(stem, (x, -2.3), w=2.0, h=0.75, size="body")
            for stem, x in zip(stems, xs, strict=False)
        ]
        self.show(*stem_chips, run_time=0.5)

        self.on("running, jumping, dreaming")
        for stem, x in zip(stem_chips, xs, strict=False):
            copy = self.chip("ing", (0.0, -0.4), w=1.3, h=0.75, size="body",
                             stroke="warning", color="warning")
            self.show(copy, run_time=0.15)
            self.slide(copy, (x + 1.55, -2.3), run_time=0.4)
            self.emphasize(stem, color="warning", run_time=0.2)

    # =====================================================================
    # ACT 10 — the vocabulary is a fixed, closed list
    # =====================================================================
    def act_10(self) -> None:
        self.on("The full list of tokens")
        shelf = self.units(120, cols=20, at=(0.0, 1.2), cell=0.3, gap=0.08,
                           fill="surface", stroke="muted", opacity=0.8)
        tag = self.label("the vocabulary", at=(0.0, -0.4), size="note", color="muted")
        self.show(shelf, tag, run_time=0.8)

        self.on("50,000 to 100,000 tokens")
        self.pulse(shelf, scale=1.03, color="accent")

        self.on("And this list is fixed")
        border = self.rect(6.6, 2.3, at=(0.0, 1.2), fill=None, stroke="warning",
                           opacity=0.0, stroke_width=3.0)
        self.draw_on(border, run_time=0.5)

        # A word that is not on the shelf gets broken until every piece is.
        self.on("If a word doesn't fit")
        word = self.chip("hyperparameterization", (0.0, -1.9), w=6.4, h=0.8, size="body",
                         stroke="danger", color="danger")
        self.show(word, transition="pop", run_time=0.4)
        self.slide(word, (0.0, -1.2), run_time=0.25)
        self.slide(word, (0.0, -1.9), run_time=0.25)

        self.on("it gets broken into smaller tokens")
        pieces = self.chip_row(
            ["hyper", "parameter", "ization"], (0.0, -1.9), w=None, h=0.8, size="body",
            stroke="accent", color="accent",
        )
        self.morph(word, self.group(*pieces), run_time=0.6)

        self.on("There is no such thing as a word")
        rng = random.Random(5)
        slots = rng.sample(list(shelf.children), 3)
        for _piece, slot in zip(pieces, slots, strict=False):
            self.emphasize(slot, color="success", run_time=0.22)
        self.pulse(shelf, scale=1.02, color="success")

    # =====================================================================
    # ACT 11 — meaning, written as numbers
    # =====================================================================
    def act_11(self) -> None:
        token = self.chip("cat", (-5.4, 2.3), w=1.7, h=0.8, size="body", stroke="accent")
        self.show(token, transition="pop")

        self.on("computers can't do math with text")
        cross = self.cross_out(token, color="danger", run_time=0.4)
        self.hide(cross, run_time=0.25)

        self.on("Every token gets turned into a list of numbers")
        link = self.arrow((-4.4, 2.3), (-3.3, 2.3), color="muted")
        self.draw_on(link, run_time=0.3)
        numbers = self.label(
            "0.41   -1.20   0.07   0.88   -0.33", at=(0.6, 2.3), size="note",
            color="accent", mono=True,
        )
        self.show(numbers, run_time=0.5)

        # The bars are the same list, drawn — so their handles stay addressable
        # for the feature pointers below (a morph would strand them off-stage).
        self.on("a few hundred numbers long")
        rng = random.Random(21)
        vector = self.strip((0.0, 0.6), [rng.uniform(-1, 1) for _ in range(32)], unit=0.9)
        self.show(vector, run_time=0.6)

        self.on("An embedding")
        name = self.label("embedding", at=(0.0, 3.3), size="heading", color="accent")
        self.write(name)

        self.on("Each number captures some feature")
        # Left tag points at a left bar, and so on, so the pointers never cross.
        features = [("is it a noun?", -4.2, 4), ("is it food?", 0.0, 15), ("is it alive?", 4.2, 27)]
        for text, x, bar_index in features:
            tag = self.label(text, at=(x, -2.6), size="note", color="muted")
            picked = vector.children[bar_index]
            pointer = self.arrow((x, -2.25), self.centre(picked), color="warning")
            self.show(tag, run_time=0.2)
            self.draw_on(pointer, run_time=0.3)
            self.emphasize(picked, color="warning", run_time=0.2)

        self.on("The model discovers them")
        self.pulse(vector, scale=1.05, color="success")

    # =====================================================================
    # ACT 12 — one word, one vector, two meanings — a collision
    # =====================================================================
    def act_12(self) -> None:
        left = self.chip_row(["I", "sat", "by", "the", "river", "bank"], (-3.6, 2.6),
                             w=1.15, h=0.62, size="small")
        right = self.chip_row(["I", "put", "money", "in", "the", "bank"], (3.6, 2.6),
                              w=1.15, h=0.62, size="small")
        self.on("Look at the word")
        self.show(*left, run_time=0.5)
        self.show(*right, run_time=0.5)
        self.emphasize(left[-1], right[-1], color="accent", run_time=0.4)

        self.on("it means something completely different")
        self.emphasize(left[4], color="success", run_time=0.3)
        self.emphasize(right[2], color="warning", run_time=0.3)

        self.on("Old models used static embeddings")
        rng = random.Random(4)
        values = [rng.uniform(-1, 1) for _ in range(36)]
        shared = self.strip((0.0, -1.4), values, unit=0.9)
        self.show(shared, run_time=0.5)
        a = self.arc(self.centre(left[-1]), (-1.4, -0.7), angle=-0.6, color="success")
        b = self.arc(self.centre(right[-1]), (1.4, -0.7), angle=0.6, color="warning")
        self.draw_on(a, b, run_time=0.6)

        self.on("had identical embeddings")
        self.pulse(shared, scale=1.12, color="danger")
        self.on("could not tell them apart")
        self.cross_out(shared, color="danger", run_time=0.6)

        self.on("no memory of what came before")
        self.dim(*left[:-1], *right[:-1], amount=0.7, run_time=0.5)

    # =====================================================================
    # ACT 13 — the same word, moved by its neighbours
    # =====================================================================
    def act_13(self) -> None:
        grid = self.plane(x_range=(-7, 7, 1), y_range=(-4, 4, 1))
        self.show(grid, run_time=0.7)

        self.on("Modern models fixed this")
        rng = random.Random(9)
        water = [
            self.dot((-4.0 + rng.uniform(-0.8, 0.8), 1.6 + rng.uniform(-0.7, 0.7)),
                     color="success", radius=0.07)
            for _ in range(9)
        ]
        cash = [
            self.dot((4.0 + rng.uniform(-0.8, 0.8), -1.6 + rng.uniform(-0.7, 0.7)),
                     color="warning", radius=0.07)
            for _ in range(9)
        ]
        water_tag = self.label("river, water, shore", at=(-4.0, 2.9), size="note", color="success")
        cash_tag = self.label("money, loan, account", at=(4.0, -2.9), size="note", color="warning")
        self.show(*water, water_tag, run_time=0.5)
        self.show(*cash, cash_tag, run_time=0.5)

        bank = self.chip("bank", (0.0, 0.0), w=1.7, h=0.72, size="body", stroke="accent")
        self.show(bank, transition="pop", run_time=0.4)

        self.on('"Bank" next to "river"')
        self.slide(bank, (-4.0, 1.6), run_time=0.9)
        self.emphasize(bank, color="success", run_time=0.3)

        self.on('"Bank" next to "money"')
        self.slide(bank, (0.0, 0.0), run_time=0.5)
        self.slide(bank, (4.0, -1.6), run_time=0.9)
        self.emphasize(bank, color="warning", run_time=0.3)

        self.on("look at the neighboring words")
        self.pulse(bank, scale=1.15, color="accent")

    # =====================================================================
    # ACT 14 — the word that changed everything
    # =====================================================================
    def act_14(self) -> None:
        manim = self.adapter.m
        beam = self._wrap(
            manim.Polygon(
                [-0.5, 3.4, 0], [0.5, 3.4, 0], [3.0, -1.4, 0], [-3.0, -1.4, 0],
                color=self.theme.colors.warning, fill_opacity=0.1, stroke_width=1.5,
            ),
            kind="beam",
        )
        beam.metadata["no_fit"] = True
        self.show(beam, at=(-4.0, 1.0), run_time=0.6)

        self.on("attention — is the key")
        word = self.label("attention", at=(0.0, -2.3), size=54, color="warning")
        self.slide(beam, (0.0, 1.0), run_time=0.8)
        self.write(word)
        self.pulse(word, scale=1.12, color="warning")

        self.on("everything after 2017")
        year = self.label("2017", at=(4.6, 2.6), size="heading", color="muted")
        self.write(year)

        self.on("why they were stuck")
        chain = self.chip_row(["", "", "", ""], (0.0, 0.6), w=1.0, h=0.7, stroke="danger")
        self.show(*chain, run_time=0.4)
        self.dim(*chain, amount=0.55, run_time=0.4)

    # =====================================================================
    # ACT 15 — a memory that fades before the sentence ends
    # =====================================================================
    def act_15(self) -> None:
        name = self.label("recurrent neural network", at=(0.0, 3.2), size="heading", color="muted")
        self.write(name)

        self.on("These models read text one word at a time")
        cells = self.chip_row(["", "", "", "", ""], (0.0, 1.9), w=1.1, h=0.9, stroke="accent")
        links = [
            self.arrow(
                (self.centre(cells[i])[0] + 0.6, 1.9),
                (self.centre(cells[i + 1])[0] - 0.6, 1.9),
                color="muted",
            )
            for i in range(len(cells) - 1)
        ]
        self.show(*cells, run_time=0.5)
        self.draw_on(*links, run_time=0.5)

        self.on("running memory of everything")
        memory = self.meter(5, at=(0.0, 0.85), width=4.0, height=0.28, color="success")
        memory_tag = self.label("memory", at=(-3.1, 0.85), size="note", color="muted")
        self.show(memory, memory_tag, run_time=0.5)

        self.on("That memory faded fast")
        for i, cell in enumerate(memory.children):
            self.dim(cell, amount=0.18 * (len(memory.children) - i), run_time=0.16)

        self.on("Take a sentence like")
        words = ["The", "cat", "which", "was", "sitting", "on", "the", "mat",
                 "that", "grandmother", "knitted", "last", "winter", "is", "orange"]
        chips = self.chip_row(words, (0.0, -0.9), w=None, h=0.6, size="small", gap=0.1)
        self.show(*chips, run_time=0.8)

        self.on("By the time the model hit")
        head = self.dot((self.centre(chips[0])[0], -1.55), color="warning", radius=0.13)
        self.show(head, transition="pop", run_time=0.3)
        self.travel(head, [(self.centre(c)[0], -1.55) for c in chips[1::3]], run_time=0.32)
        # Everything already read has faded to almost nothing.
        self.dim(*chips[:8], amount=0.78, run_time=0.6)
        self.slide(head, (self.centre(chips[-1])[0], -1.55), run_time=0.5)
        self.emphasize(chips[-2], chips[-1], color="warning", run_time=0.35)

        self.on("it had lost track")
        reach = self.arc(self.centre(chips[-1]), self.centre(chips[1]), angle=0.75, color="danger")
        self.draw_on(reach, run_time=0.6)
        self.cross_out(chips[1], color="danger", run_time=0.4)

        self.on("what if we let it look back")
        self.hide(reach, run_time=0.3)
        good = self.arc(
            self.centre(chips[-1]),
            self.centre(chips[1]),
            angle=0.75,
            color="success",
            width=4.0,
        )
        self.draw_on(good, run_time=0.7)
        self.emphasize(chips[1], color="success", run_time=0.3)

    # =====================================================================
    # ACT 16 — scores, then a spotlight you can aim
    # =====================================================================
    def act_16(self) -> None:
        name = self.label("attention", at=(0.0, 3.2), size="heading", color="warning")
        self.write(name)
        self.on("Dzmitry Bahdanau")
        credit = self.label("Bahdanau, 2014", at=(0.0, 2.5), size="note", color="muted")
        self.show(credit, run_time=0.3)

        self.on("the model computes a score")
        words = ["the", "cat", "sat", "on", "the", "mat"]
        chips = self.chip_row(words, (0.0, -2.2), w=1.5, h=0.7, size="note")
        self.show(*chips, run_time=0.5)

        scores = [0.08, 0.62, 0.15, 0.05, 0.04, 0.31]
        bars = []
        for chip, score in zip(chips, scores, strict=False):
            x = self.centre(chip)[0]
            height = 0.25 + score * 3.2
            bar = self.rect(0.85, height, at=(x, -1.7 + height / 2),
                            fill="accent", stroke="accent", opacity=0.85, stroke_width=0.0)
            bars.append(bar)
        self.show(*bars, run_time=0.7)

        self.on("this word matters more")
        self.emphasize(bars[1], color="success", run_time=0.4)
        self.on("mostly ignores the rest")
        self.dim(bars[0], bars[3], bars[4], amount=0.7, run_time=0.4)

        self.on("a spotlight it can aim")
        beam = self.arc(self.centre(chips[1]), (0.0, 2.0), angle=0.5, color="warning", width=4.0)
        self.draw_on(beam, run_time=0.5)
        self.hide(beam, run_time=0.25)
        beam2 = self.arc(self.centre(chips[5]), (0.0, 2.0), angle=-0.5, color="warning", width=4.0)
        self.draw_on(beam2, run_time=0.5)
        self.emphasize(bars[5], color="success", run_time=0.3)

    # =====================================================================
    # ACT 17 — every word looks at every other word
    # =====================================================================
    def act_17(self) -> None:
        words = ["The", "cat", "sat", "on", "the", "mat", "because", "it", "was", "tired"]
        chips = self.chip_row(words, (0.0, 2.7), h=0.75, size="note", gap=0.14)
        self.show(*chips, run_time=0.7)

        self.on("It pays attention to itself")
        self.emphasize(chips[7], color="warning", run_time=0.4)

        # "it" steps out of the sentence and interrogates every word above it.
        self.on('The word "it" needs to figure out')
        query = self.chip("it", (0.0, -2.2), w=1.5, h=0.8, size="body",
                          stroke="warning", color="warning")
        self.show(query, transition="pop", run_time=0.4)

        weights = [0.10, 0.74, 0.16, 0.05, 0.06, 0.22, 0.08, 0.30, 0.06, 0.18]
        arcs = []
        for chip, weight in zip(chips, weights, strict=False):
            top = self.centre(chip)
            arcs.append(
                self.arc((top[0], top[1] - 0.42), (0.0, -1.78),
                         angle=0.55 if top[0] < 0 else -0.55,
                         color="accent", width=1.0 + weight * 7.0,
                         opacity=0.22 + weight)
            )
        self.draw_on(*arcs, run_time=1.1)

        self.on("who is")
        self.on("pays the most attention")
        self.hide(*[a for i, a in enumerate(arcs) if i != 1], run_time=0.5)
        self.emphasize(chips[1], arcs[1], color="success", run_time=0.4)

        self.on("Not the mat")
        self.dim(chips[5], amount=0.7, run_time=0.3)
        self.on("That's how self-attention resolves meaning")
        self.emphasize(query, color="success", run_time=0.3)
        self.pulse(chips[1], scale=1.15, color="success")

    # =====================================================================
    # ACT 18 — two students, same article
    # =====================================================================
    def act_18(self) -> None:
        article_a = self.units(24, cols=6, at=(-4.4, 2.1), cell=0.26, gap=0.07,
                               fill="muted", stroke="muted", opacity=0.5)
        article_b = self.units(24, cols=6, at=(4.4, 2.1), cell=0.26, gap=0.07,
                               fill="muted", stroke="muted", opacity=0.5)
        self.on("picture two students")
        self.show(article_a, article_b, run_time=0.5)

        self.on("writes a summary from memory alone")
        blob = self.circle(0.5, fill="danger", stroke="danger")
        self.show(blob, at=(-4.4, 0.4), transition="pop", run_time=0.4)
        summary_a = self.chip(
            "summary",
            (-4.4, -1.2),
            w=2.6,
            h=0.7,
            stroke="danger",
            color="danger",
        )
        self.show(summary_a, run_time=0.4)
        self.on("That's a model without attention")
        self.dim(article_a, amount=0.7, run_time=0.4)

        self.on("they flip back to the paragraphs")
        summary_b = self.chip(
            "summary",
            (4.4, -1.2),
            w=2.6,
            h=0.7,
            stroke="success",
            color="success",
        )
        self.show(summary_b, run_time=0.4)
        lookups = [
            self.arc(
                (4.4, -0.85),
                self.centre(article_b.children[i]),
                angle=a,
                color="success",
                width=2.0,
            )
            for i, a in ((3, -0.9), (11, 0.0), (19, 0.9))
        ]
        self.draw_on(*lookups, run_time=0.7)

        self.on("Radically different summary")
        table = self.comparison(
            [("detail", 0.25, 0.9), ("long inputs", 0.15, 0.85), ("focus", 0.2, 0.95)],
            at=(0.0, -2.2),
            gutter=1.4,
            max_width=2.2,
            left_color="danger",
            right_color="success",
        )
        self.show(table, run_time=0.7)

        self.on("focus on what already matters")
        self.pulse(summary_b, color="success")

    # =====================================================================
    # ACT 19 — one at a time, versus all at once
    # =====================================================================
    def act_19(self) -> None:
        self.on("eight researchers at Google")
        paper = self.chip("Attention Is All You Need", (0.0, 3.1), w=7.0, h=0.85,
                          size="body", stroke="warning", color="warning")
        self.show(paper, transition="pop")

        self.on("is called the Transformer")
        # Top track: the old way, stepping.
        old = self.chip_row(["", "", "", "", "", ""], (0.0, 1.6), w=1.0, h=0.7, stroke="danger")
        old_tag = self.label("one at a time", at=(-5.2, 1.6), size="note", color="danger")
        self.show(*old, old_tag, run_time=0.5)
        step = self.dot((self.centre(old[0])[0], 0.95), color="danger", radius=0.11)
        self.show(step, transition="pop", run_time=0.25)
        self.travel(step, [(self.centre(c)[0], 0.95) for c in old[1:]], run_time=0.22)

        self.on("it looked at every word in a sentence at once")
        new = self.chip_row(["", "", "", "", "", ""], (0.0, -0.4), w=1.0, h=0.7, stroke="success")
        new_tag = self.label("all at once", at=(-5.2, -0.4), size="note", color="success")
        self.show(*new, new_tag, run_time=0.5)
        self.emphasize(*new, color="success", run_time=0.4)
        self.pulse(*new, scale=1.12, color="success")

        self.on("trained in parallel")
        gpus = self.units(120, cols=30, at=(0.0, -1.9), cell=0.16, gap=0.05,
                          fill="surface", stroke="accent", opacity=0.6)
        gpu_tag = self.label("thousands of GPUs", at=(0.0, -2.7), size="note", color="muted")
        self.show(gpus, gpu_tag, run_time=0.6)
        self.on("at the same time")
        self.emphasize(gpus, color="success", run_time=0.5)

        self.on("Every model you've heard of")
        self.hide(gpus, gpu_tag, run_time=0.35)
        names = ["GPT", "ChatGPT", "Claude", "Gemini", "LLaMA"]
        chips = self.chip_row(names, (0.0, -2.2), w=None, h=0.75, size="note", stroke="accent")
        for chip in chips:
            self.show(chip, transition="pop", run_time=0.22)
        self.on("built on this architecture")
        self.pulse(paper, scale=1.08, color="warning")

    # =====================================================================
    # ACT 20 — the loop that writes your essay
    # =====================================================================
    def act_20(self) -> None:
        self.on("The first is called auto-regressive")
        model = self.chip("model", (-4.2, 1.4), w=2.6, h=1.2, size="body", stroke="accent")
        self.show(model, transition="pop")

        self.on("Predict the next token")
        out = []
        tokens = ["Once", "upon", "a", "time"]
        for i, token in enumerate(tokens):
            chip = self.chip(token, (-1.2 + i * 1.7, 1.4), w=1.5, h=0.7, size="note",
                             stroke="success", color="success")
            self.show(chip, transition="pop", run_time=0.3)
            out.append(chip)
            if i == 0:
                self.on("Then feed that new token back")
            # The tail of the loop: the token just written becomes input.
            loop = self.arc(self.centre(chip), (-4.2, 0.75), angle=1.1, color="warning", width=2.4)
            self.draw_on(loop, run_time=0.35)
            self.pulse(model, scale=1.06, color="warning")
            self.hide(loop, run_time=0.2)

        self.on("like a chef")
        taste = self.label("taste, then decide what to add next", at=(0.0, -0.6),
                           size="note", color="muted")
        self.show(taste, run_time=0.4)

        self.on("This is the GPT family")
        family = self.chip("GPT", (0.0, -2.0), w=2.4, h=0.8, size="body", stroke="accent")
        self.show(family, transition="pop", run_time=0.4)
        self.on("one token at a time, forever forward")
        forward = self.arrow((-4.6, -3.1), (4.6, -3.1), color="success")
        self.draw_on(forward, run_time=0.7)

    # =====================================================================
    # ACT 21 — fill in the blank, from both sides
    # =====================================================================
    def act_21(self) -> None:
        words = ["the", "cat", "sat", "on", "the", "mat"]
        chips = self.chip_row(words, (0.0, 2.2), w=1.5, h=0.75, size="note")
        self.show(*chips, run_time=0.5)

        # `morph` keeps the original handle as the survivor, so chips[1] and
        # chips[4] stay the live references all the way through the reveal.
        self.on("Hide some of the words")
        for i in (1, 4):
            self.morph(
                chips[i],
                self.chip("?", self.centre(chips[i]), w=1.5, h=0.75, size="body",
                          stroke="warning", color="warning"),
                run_time=0.4,
            )

        self.on("Ask the model to guess")
        # Both sides of the sentence feed the guess — that is the whole difference.
        inbound = []
        for masked, sources in ((1, (0, 2)), (4, (3, 5))):
            end = self.centre(chips[masked])
            for source in sources:
                start = self.centre(chips[source])
                inbound.append(
                    self.arc((start[0], start[1] - 0.5), (end[0], end[1] - 0.5),
                             angle=-0.9, color="accent", width=2.4)
                )
        self.draw_on(*inbound, run_time=0.8)

        self.on("This is how BERT works")
        for i, word in ((1, "cat"), (4, "the")):
            self.morph(
                chips[i],
                self.chip(word, self.centre(chips[i]), w=1.5, h=0.75, size="note",
                          stroke="success", color="success"),
                run_time=0.4,
            )

        self.on("the two families do different jobs")
        self.hide(*inbound, run_time=0.3)
        gpt = self.chip("GPT", (-3.6, -0.4), w=2.4, h=0.85, size="body", stroke="accent")
        bert = self.chip("BERT", (3.6, -0.4), w=2.4, h=0.85, size="body", stroke="warning")
        self.show(gpt, bert, run_time=0.5)

        self.on("built to generate")
        gen = self.arrow((-5.4, -1.7), (-1.8, -1.7), color="accent")
        gen_tag = self.label("generate", at=(-3.6, -2.3), size="note", color="accent")
        self.draw_on(gen, run_time=0.35)
        self.show(gen_tag, run_time=0.25)

        self.on("built to understand")
        inward = [
            self.arrow((1.8, -1.7), (3.4, -1.7), color="warning"),
            self.arrow((5.4, -1.7), (3.8, -1.7), color="warning"),
        ]
        und_tag = self.label("understand", at=(3.6, -2.3), size="note", color="warning")
        self.draw_on(*inward, run_time=0.35)
        self.show(und_tag, run_time=0.25)

    # =====================================================================
    # ACT 22 — what the world sounded like before
    # =====================================================================
    def act_22(self) -> None:
        self.on("Google Translate was famously clunky")
        screen = self.terminal(
            [
                ("> it's raining cats and dogs", "muted"),
                ("  il pleut des chats et des chiens", "danger"),
                ("> the spirit is willing", "muted"),
                ("  the vodka is good", "danger"),
            ],
            at=(0.0, 1.5),
            width=9.0,
            title="translate",
        )
        self.show(screen, run_time=0.7)

        self.on("It butchered idioms")
        self.emphasize(screen["1"], color="danger", run_time=0.35)
        self.on("It flipped sentence meanings")
        self.emphasize(screen["3"], color="danger", run_time=0.35)

        self.on("Chatbots were mostly useless")
        bot = self.chip("chatbot", (-3.4, -1.7), w=3.0, h=1.0, size="body", stroke="muted")
        self.show(bot, transition="pop", run_time=0.4)
        odd = self.chip(
            "anything unexpected",
            (2.8, -1.7),
            w=4.4,
            h=0.8,
            stroke="danger",
            color="danger",
        )
        self.show(odd, transition="pop", run_time=0.35)
        self.slide(odd, (-2.0, -1.7), run_time=0.5)
        self.cross_out(bot, color="danger", run_time=0.5)

        self.on("was mostly a marketing joke")
        badge = self.chip(
            "AI-powered",
            (0.0, -3.2),
            w=3.4,
            h=0.75,
            size="body",
            stroke="warning",
            color="warning",
        )
        self.show(badge, transition="pop", run_time=0.35)
        self.cross_out(badge, color="danger", run_time=0.4)

    # =====================================================================
    # ACT 23 — the blast radius
    # =====================================================================
    def act_23(self) -> None:
        self.on("Then 2017 hit")
        core = self.chip(
            "2017",
            (0.0, 0.2),
            w=2.2,
            h=0.9,
            size="body",
            stroke="warning",
            color="warning",
        )
        self.show(core, transition="pop")

        # A shockwave, then the fields it reached.
        for radius, run in ((1.2, 0.5), (1.2, 0.5)):
            wave = self.circle(radius, stroke="warning")
            self.show(wave, at=(0.0, 0.2), run_time=0.1)
            self.play_raw(wave.raw.animate.scale(4.0).set_opacity(0.0), run_time=run)

        self.on("everything changed")
        fields = [
            ("search", -5.4, 2.4), ("coding", -2.0, 3.0), ("medicine", 1.8, 3.0),
            ("education", 5.2, 2.4), ("art", -5.4, -1.8), ("support", -1.8, -2.6),
            ("legal", 1.8, -2.6), ("science", 5.2, -1.8),
        ]
        cues = [
            "Search.", "Coding.", "Medicine.", "Education.",
            "Art.", "Customer support.", "Legal work.", "biggest shift",
        ]
        for (name, x, y), phrase in zip(fields, cues, strict=False):
            self.on(phrase)
            chip = self.chip(name, (x, y), w=2.4, h=0.7, size="note", stroke="accent")
            spoke = self.line((0.0, 0.2), (x * 0.62, y * 0.62), color="muted", width=1.2)
            self.show(spoke, run_time=0.12)
            self.show(chip, transition="pop", run_time=0.2)

        self.on("since the smartphone")
        self.pulse(core, scale=1.2, color="warning")

    # =====================================================================
    # ACT 24 — the whole recipe, in one pass
    # =====================================================================
    def act_24(self) -> None:
        stages = [
            ("text", -5.6, "accent"),
            ("tokens", -3.4, "accent"),
            ("vocab", -1.2, "success"),
            ("embeddings", 1.2, "success"),
            ("attention", 3.6, "warning"),
            ("next token", 5.9, "warning"),
        ]
        self.on("you're running the exact same recipe")
        chips = [
            self.chip(name, (x, 1.2), w=2.1, h=0.85, size="note", stroke=tone)
            for name, x, tone in stages
        ]
        links = [
            self.arrow((stages[i][1] + 1.08, 1.2), (stages[i + 1][1] - 1.08, 1.2), color="muted")
            for i in range(len(stages) - 1)
        ]
        self.show(*chips, run_time=0.6)
        self.draw_on(*links, run_time=0.5)

        self.on("Take your text")
        payload = self.dot((-5.6, 0.35), color="text", radius=0.15)
        self.show(payload, transition="pop", run_time=0.3)

        cues = [
            "Cut it into tokens", "Look them up in the vocab", "Convert to embeddings",
            "Apply self-attention", "Predict the next token",
        ]
        for chip, (_name, x, tone), phrase in zip(chips[1:], stages[1:], cues, strict=False):
            self.on(phrase)
            self.slide(payload, (x, 0.35), run_time=0.3)
            # Recolour the frame, not the word inside it.
            self.emphasize(chip["box"], color=tone, run_time=0.2)

        self.on("Repeat until done")
        loop = self.arc((5.9, 0.0), (-5.6, 0.0), angle=-0.85, color="warning", width=3.0)
        self.draw_on(loop, run_time=0.8)
        self.slide(payload, (-5.6, 0.35), run_time=0.4)

        self.on("Not magic")
        verdict = self.label("just math, at an absurd scale", at=(0.0, 3.0),
                             size="heading", color="text")
        self.write(verdict)

    # =====================================================================
    # ACT 25 — bigger than a language model
    # =====================================================================
    def act_25(self) -> None:
        self.on("It's the middle")
        blob = self.circle(0.7, stroke="accent")
        self.show(blob, at=(0.0, 0.3), transition="pop")

        self.on("as these models got bigger")
        for scale, run in ((1.7, 0.7), (1.6, 0.7)):
            self.play_raw(blob.raw.animate.scale(scale), run_time=run)

        self.on("things nobody predicted")
        rng = random.Random(17)
        sparks = []
        for _ in range(14):
            angle = rng.uniform(0, 6.28)
            radius = rng.uniform(2.4, 3.4)
            sparks.append(
                self.dot((radius * __import__("math").cos(angle),
                          0.3 + radius * 0.62 * __import__("math").sin(angle)),
                         color="warning", radius=0.09)
            )
        self.show(*sparks, transition="pop", run_time=0.7)

        self.on("Some researchers call it")
        name = self.label("emergent behavior", at=(0.0, 0.3), size="heading", color="warning")
        self.write(name)

        self.on("Others call it something scarier")
        self.emphasize(blob, color="danger", run_time=0.5)
        self.emphasize(*sparks, color="danger", run_time=0.4)

        self.on("starts behaving like something else")
        self.hide(*sparks, name, run_time=0.4)
        self.morph(blob, self.label("?", size=110, color="danger"), run_time=0.8)
