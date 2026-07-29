"""An intuitive ~1 minute explainer on Linear Transformations.

The idea, 3Blue1Brown style: a linear transformation is just a way of *moving
space* so grid lines stay straight, parallel and evenly spaced -- and it is
completely determined by where the two basis vectors i-hat and j-hat land.

This version uses first-class EasyManim verbs end to end:
    self.plane()               -> a coordinate grid
    self.basis()               -> the i-hat / j-hat vectors
    self.vector([-1, 2])       -> any vector
    self.transform_space(M, …) -> warp the grid + vectors under a matrix

Render:  manim -ql examples/linear_transformation.py LinearTransformation
"""

from easymanim import Scene, Theme


class LinearTransformation(Scene):
    theme = Theme.dark().with_(
        canvas={"background": "#0E1116"},
        colors={
            "text": "#F5F7FA",
            "muted": "#5B6472",
            "accent": "#5B8CFF",
            "success": "#4ADE80",  # i-hat
            "danger": "#F87171",  # j-hat
            "warning": "#FBBF24",  # the sample vector v
        },
        timing={"show": 0.5, "write": 0.7, "morph": 0.9, "hide": 0.4},
    )

    MATRIX = [[1, -1], [1, 1]]  # i-hat -> (1, 1),  j-hat -> (-1, 1)

    def build(self):
        self.intro()
        self.setup_space()
        self.transform()
        self.payoff()

    def intro(self):
        title = self.show(self.rich(r"Linear Transformations", font_size=58), at="center")
        self.wait("pause")
        self.show(
            self.rich(r"what does a matrix \emph{actually} do?", color="muted", font_size=30),
            below=title,
            buff="md",
        )
        self.wait("read")
        self.wait(0.8)
        self.clear_stage()

    def setup_space(self):
        self.grid = self.plane()
        self.show(self.grid, transition="create", run_time=1.4)
        self.caption(r"space begins as a flat, even grid", font_size=30)
        self.wait("read")

        self.i_hat, self.j_hat = self.basis()
        self.show(self.i_hat, self.j_hat)
        self.caption(
            r"every grid is built from two basis vectors, $\hat{\imath}$ and $\hat{\jmath}$",
            font_size=28,
        )
        self.wait("read")
        self.wait(0.8)

        self.v = self.vector([-1, 2], color="warning")
        self.show(self.v)
        self.caption(
            r"any vector is a recipe: $\ \vec{v} = -\,\hat{\imath} + 2\,\hat{\jmath}$", font_size=30
        )
        self.wait("read")
        self.wait(1.0)

    def transform(self):
        # the matrix, with columns colored like the basis vectors
        mat = self.matrix([[1, -1], [1, 1]])
        self.show(mat, at=(4.9, 2.9))
        self.emphasize(mat["[0][0]"], mat["[1][0]"], color="success")  # column 1 -> i-hat
        self.emphasize(mat["[0][1]"], mat["[1][1]"], color="danger")  # column 2 -> j-hat
        self.caption(
            r"a transformation only says: where do $\hat{\imath}$ and $\hat{\jmath}$ go?",
            font_size=28,
        )
        self.wait("read")
        self.wait(0.8)

        # THE moment: one verb warps the grid and rides every vector along
        self.caption(
            r"now move space so $\hat{\imath}$ and $\hat{\jmath}$ land on those columns",
            font_size=28,
        )
        self.transform_space(self.MATRIX, self.grid, self.i_hat, self.j_hat, self.v, run_time=3.0)
        self.wait("pause")
        self.caption(
            r"grid lines stay straight, parallel and evenly spaced --- that is \emph{linear}",
            font_size=26,
        )
        self.wait("read")
        self.wait(1.2)

    def payoff(self):
        self.caption(
            r"and $\vec v$ is \emph{still} "
            r"$-\,\hat{\imath} + 2\,\hat{\jmath}$ --- with the new basis",
            font_size=27,
        )
        self.wait("read")
        self.wait(1.2)

        self.clear_stage()
        punch = self.show(
            self.rich(r"A matrix is an instruction for where space goes.", font_size=40),
            at="center",
        )
        self.show(
            self.rich(
                r"its columns tell you where $\hat{\imath}$ and $\hat{\jmath}$ land",
                color="muted",
                font_size=28,
            ),
            below=punch,
            buff="md",
        )
        self.wait("read")
        self.wait(2.0)
