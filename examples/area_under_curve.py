"""Area Under a Curve -- an intuitive ~1 minute intro to the integral.

Uses the new calculus domain: axes / plot / area / riemann. The story is the
classic one: approximate the area with rectangles, then let the number of
slices grow until the rectangles *become* the exact area -- the integral.

Render:  manim -ql examples/area_under_curve.py AreaUnderCurve
"""

from easymanim import Scene, Theme


def f(x):
    return 4 - 0.3 * (x - 2.5) ** 2  # a smooth positive hump on [0, 5]


class AreaUnderCurve(Scene):
    theme = Theme.dark().with_(
        canvas={"background": "#0E1116"},
        colors={
            "text": "#F5F7FA",
            "muted": "#94A3B8",
            "accent": "#5B8CFF",
            "success": "#4ADE80",
            "warning": "#FBBF24",
            "danger": "#F87171",
        },
        timing={"show": 0.5, "write": 0.7, "morph": 0.9, "hide": 0.4},
    )

    A, B = 1, 4

    def build(self):
        self.intro()
        self.the_curve()
        self.approximate()
        self.the_limit()

    def intro(self):
        title = self.show(self.rich(r"Area Under a Curve", font_size=54), at="center")
        self.wait("pause")
        self.show(
            self.rich(r"the idea behind the \emph{integral}", color="muted", font_size=30),
            below=title,
            buff="md",
        )
        self.wait("read")
        self.clear_stage()

    def the_curve(self):
        self.ax = self.axes(x_range=(0, 5, 1), y_range=(0, 5, 1))
        self.show(self.ax, transition="create", run_time=1.2)
        self.curve = self.ax.plot(f, color="accent")
        self.show(self.curve, transition="create")
        self.caption(r"take any curve $y = f(x)$", font_size=30)
        self.wait("read")

        # the target: the area between x = a and x = b
        target = self.ax.area(f, (self.A, self.B), color="success", opacity=0.35)
        self.show(target)
        self.caption(r"how much area sits under it, from $a$ to $b$?", font_size=30)
        self.wait("read")
        self.wait(0.8)
        self.hide(target)

    def approximate(self):
        self.rects = self.ax.riemann(f, (self.A, self.B), n=4, color="warning")
        self.show(self.rects)
        self.caption(r"slice it into rectangles we \emph{can} measure", font_size=28)
        self.wait("read")

        for n in (10, 30):
            self.morph(self.rects, self.ax.riemann(f, (self.A, self.B), n=n, color="warning"))
            self.wait(0.6)
        self.caption(r"more slices $\Rightarrow$ a better approximation", font_size=28)
        self.wait("read")
        self.wait(0.8)

    def the_limit(self):
        # in the limit the rectangles become the exact area
        exact = self.ax.area(f, (self.A, self.B), color="success", opacity=0.5)
        self.morph(self.rects, exact)
        self.caption(r"in the limit, the rectangles \emph{are} the area", font_size=28)
        self.wait("read")

        integral = self.math(
            r"\text{Area} = \int_{a}^{b} f(x)\,dx", color=self.theme.colors.warning, font_size=44
        )
        self.show(integral, at=(0, 3.1), transition="write")
        self.emphasize(integral, color="success")
        self.wait("read")
        self.wait(1.8)
