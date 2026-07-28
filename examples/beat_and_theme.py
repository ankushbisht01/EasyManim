from easymanim import Scene, Theme


class BeatAndTheme(Scene):
    theme = Theme.light().with_(
        colors={"accent": "#005F73", "success": "#1A7F37"},
        timing={"write": 0.55, "morph": 0.75},
    )

    def build(self):
        title = self.title("Beats group intent")
        eq = self.math(r"a^2 + b^2 = c^2", isolate=[r"c^2"])

        with self.beat("setup"):
            self.write(title)
            self.write(eq, below=title)

        with self.beat("emphasize result"):
            self.highlight(eq.part(r"c^2"), color="success")
            self.focus(eq)

