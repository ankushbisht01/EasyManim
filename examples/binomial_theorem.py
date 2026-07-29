"""A ~1 minute, visualization-first explainer on the Binomial Theorem.

Design goal: minimal text, maximal picture.
    WHY  -> a compact visual timeline (2000 years of rediscovery)
    WHAT -> the AREA MODEL: (a+b)^2 shown as a square cut into a^2, 2ab, b^2
    HOW  -> Pascal's triangle, built visually, with the additive rule and the
            color-matched link back to the expansion's coefficients
    payoff -> the general formula

Everything here uses EasyManim verbs -- shapes (rect/dot/arrow/label), reveals
(show/emphasize/highlight/clear_stage), staggered cascades, rich LaTeX captions,
and color-by-name math. No raw Manim, no escape hatches.

Render:  manim -ql examples/binomial_theorem.py BinomialTheorem
"""

from easymanim import Scene, Theme


class BinomialTheorem(Scene):
    theme = Theme.dark().with_(
        canvas={"background": "#0E1116"},
        colors={
            "text": "#F5F7FA",
            "muted": "#94A3B8",
            "accent": "#5B8CFF",  # a^2
            "success": "#4ADE80",  # ab
            "warning": "#FBBF24",  # b^2
        },
        timing={"show": 0.5, "write": 0.7, "morph": 0.9, "hide": 0.4},
    )

    def cap(self, text, *, color="muted", size=30):
        """A short LaTeX caption at the bottom -- our only running text."""
        return self.show(
            self.rich(text, color=self.theme.colors.resolve(color), font_size=size),
            at="bottom",
            buff="lg",
        )

    # ---------------------------------------------------------------- script
    def build(self):
        self.intro()
        self.why_history()
        self.what_area_model()
        self.how_pascal()
        self.closing()

    # 1. INTRO ----------------------------------------------------------------
    def intro(self):
        title = self.show(self.rich(r"The Binomial Theorem", font_size=60), at="center")
        self.wait("pause")
        self.show(
            self.rich(
                r"$(a+b)^n$ --- one pattern, 2000 years in the making", color="muted", font_size=30
            ),
            below=title,
            buff="md",
        )
        self.wait("read")
        self.wait(1.0)
        self.clear_stage()

    # 2. WHY: a visual timeline ----------------------------------------------
    def why_history(self):
        self.show(self.arrow((-5.6, 0.4), (5.7, 0.4), color="muted", width=2), transition="create")
        self.cap(r"the same pattern, rediscovered again and again", size=28)

        events = [
            ("~200 BCE", "Pingala"),
            ("~1000 CE", "al-Karaji"),
            ("1653", "Pascal"),
            ("1665", "Newton"),
        ]
        xs = [-4.5, -1.5, 1.7, 4.4]
        markers = [
            self.group(
                self.dot((x, 0.4), color="accent"),
                self.label(year, at=(x, 0.9), color="muted", size=22),
                self.label(who, at=(x, -0.1), color="text", size=26),
            )
            for (year, who), x in zip(events, xs, strict=False)
        ]
        self.show(*markers, stagger=0.25)
        self.wait("read")
        self.wait(1.4)
        self.clear_stage()

    # 3. WHAT: the area model -------------------------------------------------
    def what_area_model(self):
        a, b = 2.2, 1.4
        cx, cy = -3.4, -0.3
        x0, y0 = cx - (a + b) / 2, cy - (a + b) / 2  # bottom-left corner

        # the empty square, with its sides labelled a | b
        frame = self.group(
            self.rect(a + b, a + b, at=(cx, cy), fill=None, stroke="text", stroke_width=3),
            self.label("a", at=(x0 + a / 2, y0 - 0.32), color="muted", size=30, math=True),
            self.label("b", at=(x0 + a + b / 2, y0 - 0.32), color="muted", size=30, math=True),
            self.label("a", at=(x0 - 0.32, y0 + a / 2), color="muted", size=30, math=True),
            self.label("b", at=(x0 - 0.32, y0 + a + b / 2), color="muted", size=30, math=True),
        )
        cap1 = self.cap(r"start with a square of side $a+b$")
        self.show(frame, transition="create")
        self.wait("pause")

        # cut it into the four pieces (this IS the expansion)
        a2 = self.rect(a, a, at=(x0 + a / 2, y0 + a / 2), fill="accent", opacity=0.55, label="a^2")
        ab1 = self.rect(
            b, a, at=(x0 + a + b / 2, y0 + a / 2), fill="success", opacity=0.55, label="ab"
        )
        ab2 = self.rect(
            a, b, at=(x0 + a / 2, y0 + a + b / 2), fill="success", opacity=0.55, label="ab"
        )
        b2 = self.rect(
            b, b, at=(x0 + a + b / 2, y0 + a + b / 2), fill="warning", opacity=0.55, label="b^2"
        )

        self.hide(cap1)
        cap2 = self.cap(r"cut it where the two lengths meet")
        self.show(a2, ab1, ab2, b2, stagger=0.3)
        self.wait("read")

        # the color-matched expansion, terms colored by name
        eq = self.math(
            r"(a+b)^2 = a^2 + 2ab + b^2",
            colors={"a^2": "accent", "2ab": "success", "b^2": "warning"},
        )
        self.hide(cap2)
        self.show(eq, at=(3.1, 0.2), transition="write")
        self.wait("read")

        # punchline: there are literally two ab pieces -> coefficient 2
        self.highlight(ab1["surface"], color="text")
        self.highlight(ab2["surface"], color="text")
        self.cap(
            r"two identical $ab$ pieces $\Rightarrow$ the coefficient $2$", color="success", size=28
        )
        self.wait("read")
        self.wait(1.8)
        self.clear_stage()

    # 4. HOW: Pascal's triangle ----------------------------------------------
    def how_pascal(self):
        rows = [[1], [1, 1], [1, 2, 1], [1, 3, 3, 1], [1, 4, 6, 4, 1]]
        dx, dy, top = 0.95, 0.82, 2.1

        def pos(r, i):
            return ((i - r / 2) * dx, top - r * dy)

        tiles = {}
        row_groups = []
        for r, vals in enumerate(rows):
            cells = []
            for i, v in enumerate(vals):
                tiles[(r, i)] = self.label(str(v), at=pos(r, i), size=40, math=True)
                cells.append(tiles[(r, i)])
            row_groups.append(self.group(*cells))

        cap1 = self.cap(r"the coefficients live in Pascal's triangle", size=28)
        self.show(*row_groups, stagger=0.35)
        self.wait("read")

        # additive rule: 1 + 2 = 3
        self.hide(cap1)
        cap2 = self.cap(r"each entry is the sum of the two above it", size=28)
        (lx, ly), (rx, ry), (bx, by) = pos(2, 0), pos(2, 1), pos(3, 1)
        self.emphasize(tiles[(2, 0)], tiles[(2, 1)], color="accent")
        arrows = self.show(
            self.arrow((lx, ly - 0.24), (bx, by + 0.24), color="warning"),
            self.arrow((rx, ry - 0.24), (bx, by + 0.24), color="warning"),
            transition="create",
        )
        self.emphasize(tiles[(3, 1)], color="warning")
        sum_cap = self.cap(r"$1 + 2 = 3$", color="warning", size=36)
        self.wait("read")
        self.wait(1.4)

        # link row [1 2 1] to the (a+b)^2 coefficients, color matched
        self.hide(*arrows, cap2, sum_cap)
        self.emphasize(tiles[(3, 1)], color="text")  # un-highlight the 3
        self.emphasize(tiles[(2, 0)], color="accent")
        self.emphasize(tiles[(2, 1)], color="success")
        self.emphasize(tiles[(2, 2)], color="warning")
        link = self.math(
            r"(a+b)^2 = a^2 + 2ab + b^2",
            colors={"a^2": "accent", "2ab": "success", "b^2": "warning"},
        )
        self.show(link, at=(0, -2.4), transition="write")
        self.wait("read")
        self.wait(1.2)

        # the pattern doesn't stop: the next row down gives the cube
        self.hide(link)
        self.emphasize(tiles[(2, 0)], tiles[(2, 1)], tiles[(2, 2)], color="text")
        self.emphasize(tiles[(3, 0)], color="accent")
        self.emphasize(tiles[(3, 1)], color="success")
        self.emphasize(tiles[(3, 2)], color="warning")
        self.emphasize(tiles[(3, 3)], color="danger")
        cube = self.math(
            r"(a+b)^3 = a^3 + 3a^2b + 3ab^2 + b^3",
            colors={"a^3": "accent", "3a^2b": "success", "3ab^2": "warning", "b^3": "danger"},
        )
        self.show(cube, at=(0, -2.4), transition="write")
        self.cap(r"the next row gives the cube --- the pattern never stops", size=26)
        self.wait("read")
        self.wait(1.8)
        self.clear_stage()

    # 5. PAYOFF ---------------------------------------------------------------
    def closing(self):
        formula = self.math(
            r"(a+b)^{n} \;=\; \sum_{k=0}^{n} \binom{n}{k}\, a^{\,n-k} b^{\,k}",
            font_size=52,
            color=self.theme.colors.accent,
        )
        self.write(formula, at="center")
        self.wait("pause")
        self.emphasize(formula, color="warning")
        self.cap(r"one formula --- from a square to all of calculus", size=30)
        self.wait("read")
        self.wait(2.2)
