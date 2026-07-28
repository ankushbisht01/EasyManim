from easymanim import Scene


class QuadraticFormula(Scene):
    def build(self):
        title = self.title("Quadratic formula")
        self.write(title)

        eq = self.math(
            r"ax^2 + bx + c = 0",
            isolate=[r"ax^2", r"bx", r"c"],
        )
        self.write(eq, below=title)

        self.morph(eq, r"x^2 + {b \over a}x = -{c \over a}", match="tex")
        self.morph(
            eq,
            r"x^2 + {b \over a}x + {b^2 \over 4a^2}"
            r"= {b^2 \over 4a^2} - {c \over a}",
            match="tex",
        )
        self.highlight(eq, mode="box")
        self.morph(eq, r"x = {-b \pm \sqrt{b^2 - 4ac} \over 2a}", match="tex")
        self.highlight(eq, color="success")

