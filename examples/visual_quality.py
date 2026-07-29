"""The visual-quality additions, in one scene.

Everything here is framework-level (see docs/roadmap-visual-quality.md):

* **A** boxes that size to their content, real column/row layout, and an
  overflow check that fails ``easy check --strict`` instead of a reviewer.
* **B** one arrow style — every arrowhead identical, whatever the length.
* **C** typographic spacing (tracking/leading) in the theme.
* **D** livelier entrances: cascade, pop, slide-in, pulse, count-up.
* **E** a beat that carries its spoken line and holds for exactly that long.

    easy check   examples/visual_quality.py VisualQuality --strict
    easy render  examples/visual_quality.py VisualQuality --quality low
"""

from easymanim import Scene, Theme


class VisualQuality(Scene):
    # Tracking opens the letters up a touch; leading gives multi-line prose air.
    theme = Theme.dark().with_(type={"tracking": 0.01, "leading": 1.12})

    def build(self):
        self.boxes_that_fit()
        self.one_arrow_style()
        self.livelier_motion()
        self.narration_drives_timing()

    # -- A: content-aware boxes + auto-layout ------------------------------
    def boxes_that_fit(self):
        title = self.title("boxes that bound their content")
        self.write(title)

        # No width/height: the panel measures its label and grows to fit, so a
        # label can never spill out. Compare the two — same call, different text.
        short = self.panel(text="ls", sub="list", at=(-4.2, 0.8))
        long = self.panel(
            text="the memory hierarchy", sub="registers → cache → RAM → disk", at=(0.2, 0.8)
        )
        self.show(short, long)

        # A column owns its children's positions — no at=(0,-2.3), (0,-2.85)…
        stack = self.column(
            self.label("measured", color="success", size="note"),
            self.label("and spaced", color="success", size="note"),
            self.label("for you", color="success", size="note"),
            at=(4.6, 0.8),
            align="left",
            gap="sm",
        )
        self.show(stack)  # cascades in, one line at a time

        note = self.label(
            "panel() with no size grows to fit — overflow is impossible",
            at=(0, -2.4),
            color="muted",
            size="note",
        )
        self.show(note)
        self.assert_no_overflow()  # the check that would fail CI, run inline
        self.wait(1.0)
        self.clear_stage()

    # -- B: one arrow style ------------------------------------------------
    def one_arrow_style(self):
        title = self.title("one arrow style")
        self.write(title)

        a = self.panel(text="IBM", at=(-4.5, 0.5))
        b = self.panel(text="Intel", at=(0, 0.5))
        c = self.panel(text="ARM", at=(4.5, 0.5))
        self.show(a, b, c)

        # A short hop and a long hop — identical heads, because the tip size is
        # absolute (theme.arrows.tip_length), not a fraction of arrow length.
        self.show(self.connect(a, b))
        self.show(self.connect(b, c))
        self.wait(1.0)
        self.clear_stage()

    # -- D: livelier motion ------------------------------------------------
    def livelier_motion(self):
        title = self.title("motion beyond the fade")
        self.write(title)

        self.pop(self.panel(text="pop", at=(-4.5, 0.5)))
        self.slide_in(self.panel(text="slide", at=(-1.5, 0.5)), from_="left")
        self.draw_on(self.arrow((1.2, 0.5), (3.2, 0.5)))

        seats = self.counter(0, at=(4.8, 0.5), size="title", color="accent")
        cap = self.label("cores", at=(4.8, -0.2), color="muted", size="note")
        self.show(seats, cap)
        self.count_to(seats, 128, run_time=1.4)  # a number that ticks up

        target = self.panel(text="look here", at=(0, -2.0), stroke="warning")
        self.show(target)
        self.pulse(target, color="warning")
        self.wait(0.8)
        self.clear_stage()

    # -- E: narration drives the hold --------------------------------------
    def narration_drives_timing(self):
        title = self.title("the voice owns the clock")
        self.write(title)

        band = self.panel(text="a visual on screen", at=(0, 0.6), stroke="accent")
        # The beat holds for exactly as long as this line takes to speak — no
        # hand-tuned wait, and the cue lands on scene.narration for an audio pass.
        with self.beat(
            say="This panel stays up for exactly as long as this "
            "sentence takes to say — the narration sizes the hold."
        ):
            self.show(band)

        self.narrate("And a managed caption is one line at a time, with a voice behind it.")
        self.wait(0.4)
        self.clear_stage()
