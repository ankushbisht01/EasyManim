"""The diagram vocabulary: panel, layers, units, meter, terminal, comparison.

These are the shapes explainer videos reach for over and over — a labelled box,
a stack, countable resources, capacity, a terminal, and a two-sided comparison.
Each returns a group whose pieces stay addressable, so a later beat can
recolour one layer or highlight one line of output.

    easy render examples/diagram_primitives.py DiagramPrimitives --quality low
"""

from easymanim import Scene, Theme


class DiagramPrimitives(Scene):
    # `pace` stretches every hold at once — raise it when narrating over.
    theme = Theme.dark().with_(timing={"pace": 1.0})

    def build(self):
        self.panels_and_anchors()
        self.a_stack_and_a_journey()
        self.countable_things()
        self.machine_speech()
        self.two_sided_comparison()

    # ------------------------------------------------------------------
    def panels_and_anchors(self):
        title = self.title("panel")
        self.write(title)

        source = self.panel(
            3.0, 1.3, at=(-3.6, 0.5), text="source", sub="a labelled box", stroke="accent"
        )
        sink = self.panel(3.0, 1.3, at=(3.6, 0.5), text="sink", stroke="success")
        self.show(source, sink)

        # Anchors mean no hand-computed half-widths.
        link = self.arrow(source.at("right"), sink.at("left"), color="warning")
        self.show(link)

        note = self.label(
            'box.at("right") -> box.at("left")', at=(0, -0.6), color="muted", size="note", mono=True
        )
        self.show(note)

        # Parts stay addressable: recolour the frame, not the text.
        self.emphasize(source["box"], color="warning")
        self.wait(1.2)
        self.clear_stage()

    # ------------------------------------------------------------------
    def a_stack_and_a_journey(self):
        title = self.title("layers + travel")
        self.write(title)

        stack = self.layers(
            [
                ("hardware", "muted"),
                ("kernel", "accent"),
                ("runtime", "accent"),
                ("your code", "success"),
            ],
            at=(-3.4, -1.8),
            width=4.0,
            height=0.7,
        )
        self.show(stack)

        # Children come back bottom-up, so this walks the way data travels.
        pulse = self.dot(stack[0].at("center"), color="danger", radius=0.12)
        self.show(pulse)
        self.travel(pulse, [layer.at("center") for layer in stack.children[1:]], run_time=0.5)

        note = self.label(
            "children are bottom-up, so a walk reads as a journey",
            at=(2.6, 0.0),
            color="muted",
            size="note",
        )
        self.show(note)
        self.wait(1.0)
        self.clear_stage()

    # ------------------------------------------------------------------
    def countable_things(self):
        title = self.title("units + meter")
        self.write(title)

        cores = self.units(16, cols=8, at=(-3.6, 1.0), cell=0.34)
        cores_l = self.label("16 cores", at=(-3.6, 1.9), color="muted", size="note")
        self.show(cores, cores_l)

        # Slice the children to say "these are the ones this workload took".
        self.emphasize(*cores.children[:5], color="success")
        self.wait(0.8)

        cap = self.meter(10, filled=10, at=(3.4, 1.0), width=4.0)
        cap_l = self.label("capacity", at=(3.4, 1.9), color="muted", size="note")
        self.show(cap, cap_l)
        self.emphasize(cap["9"], color="danger")

        note = self.label(
            "a number nobody feels; a row of things they can count",
            at=(0, -1.2),
            color="muted",
            size="note",
        )
        self.show(note)
        self.wait(1.2)
        self.clear_stage()

    # ------------------------------------------------------------------
    def machine_speech(self):
        title = self.title("terminal")
        self.write(title)

        term = self.terminal(
            [
                ("$ uname -a", "text"),
                ("Darwin  arm64", "warning"),
                ("$ echo $SHELL", "text"),
                ("/bin/bash", "success"),
            ],
            at=(0, 0.2),
            width=7.0,
            title="shell",
        )
        self.show(term)
        self.wait(0.8)

        # Lines are addressable by index.
        self.highlight(term["1"], color="warning")
        self.wait(1.2)
        self.clear_stage()

    # ------------------------------------------------------------------
    def two_sided_comparison(self):
        title = self.title("comparison")
        self.write(title)

        chart = self.comparison(
            [
                ("instruction set", 0.45, 0.85),
                ("memory use", 0.40, 0.92),
                ("power draw", 0.50, 0.82),
            ],
            at=(0, 0.7),
            gutter=1.4,
        )
        self.show(chart)

        left = self.label("theirs", at=(-4.0, 1.5), color="accent", size="body")
        right = self.label("ours", at=(4.0, 1.5), color="warning", size="body")
        self.show(left, right)

        note = self.label(
            "bars grow from a shared spine, not a shared baseline",
            at=(0, -1.6),
            color="muted",
            size="note",
        )
        self.show(note)
        self.wait(1.5)
        self.clear_stage()
