"""Rich text colour, and the colour-play verbs.

Everything the coloring toolkit gives you, in one scene:

* **spans** — colour individual words inside a label
* **gradient** — fill text or maths with a preset ramp (rainbow/fire/ocean/…)
  or your own colour list
* **with_colors** — register your own semantic colour names
* **recolor / rainbow / typewriter** — animate colour, and type text on

    easy check   examples/text_color.py TextColor
    easy render  examples/text_color.py TextColor --quality low
"""

from easymanim import Scene, Theme


class TextColor(Scene):
    # Register custom names once; use them anywhere a colour is accepted.
    theme = Theme.dark().with_colors(coral="#FF6F61", lavender="#B57EDC")

    def build(self):
        self.per_word_colour()
        self.gradients()
        self.colour_play()

    # -- colour individual words ------------------------------------------
    def per_word_colour(self):
        title = self.title("colour the words that matter")
        self.write(title)

        line = self.label(
            "The Skeptic names a tolerance; the Prover answers.",
            spans={"Skeptic": "danger", "Prover": "success", "tolerance": "coral"},
            size="heading",
            at=(0, 0.6),
        )
        self.typewriter(line)  # type it on, keeping the per-word colours

        note = self.label(
            "one label, three colours — spans={word: colour}",
            at=(0, -0.6),
            color="muted",
            size="note",
        )
        self.show(note)
        self.wait(1.0)
        self.clear_stage()

    # -- gradient fills ----------------------------------------------------
    def gradients(self):
        title = self.title("gradient fills")
        self.write(title)

        # Preset gradients — one word each.
        brand = self.label("EasyManim", gradient="rainbow", size="title", at=(0, 1.4))
        self.show(brand)

        presets = self.column(
            self.label("fire", gradient="fire", size="heading"),
            self.label("ocean", gradient="ocean", size="heading"),
            self.label("sunset", gradient="sunset", size="heading"),
            self.label("candy", gradient="candy", size="heading"),
            at=(0, -0.9),
            gap="sm",
        )
        self.show(presets)  # cascades in

        # Maths gets a gradient too (across its glyphs).
        eq = self.math(r"e^{i\pi} + 1 = 0", gradient=["accent", "lavender"])
        self.show(eq, at=(0, -3.0))
        self.wait(1.0)
        self.clear_stage()

    # -- animate colour ----------------------------------------------------
    def colour_play(self):
        title = self.title("colour, in motion")
        self.write(title)

        a = self.label("recolor →", at=(-2.6, 0.6), size="heading")
        self.show(a)
        self.recolor(a, gradient="fire")  # sweep a fire gradient across it

        b = self.label("rainbow!", at=(2.6, 0.6), size="heading")
        self.show(b)
        self.rainbow(b)

        pop = self.label("everything is more fun in colour", at=(0, -0.8), size="note")
        self.show(pop)
        self.recolor(pop, color="coral")
        self.wait(1.0)
        self.clear_stage()
