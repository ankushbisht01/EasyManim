"""Three domains EasyManim was never designed for — and zero new code.

Nothing in this library knows about immunology, monetary policy, or compiler
passes. It does not need to: each is *labelled things plus relationships*,
which is what ``diagram`` renders. The verb grammar (show, highlight, ripple,
annotate, zoom) then applies unchanged, because the verbs describe film, not
subject matter.

This is the answer to "what if my domain isn't covered?" — describe it as
data, keep the same handful of verbs.

    easy check examples/unseen_domain.py ImmuneResponse --strict
    easy plan  examples/unseen_domain.py CompilerPipeline
"""

from easymanim import Scene


class ImmuneResponse(Scene):
    """Immunology: a signalling cascade."""

    def build(self):
        with self.beat(say="A pathogen arrives, and the cascade begins."):
            title = self.title("Immune response")
            self.write(title)
            # A cascade is a chain, so `auto` flows it in reading order.
            cascade = self.diagram(
                {
                    "pathogen": "Pathogen",
                    "apc": "Antigen-presenting cell",
                    "helper": "Helper T cell",
                    "b": "B cell",
                    "ab": "Antibodies",
                },
                [
                    ("pathogen", "apc", "engulfed"),
                    ("apc", "helper", "presents"),
                    ("helper", "b", "activates"),
                    ("b", "ab", "secretes"),
                ],
            )
            self.show(cascade, at="center")

        with self.beat(say="Each step amplifies the last."):
            self.ripple(cascade)

        with self.beat(say="Antibodies are the payload."):
            self.spotlight(cascade["ab"])
            self.annotate(cascade["ab"], "the payload", side="below")


class MonetaryPolicy(Scene):
    """Economics: a transmission mechanism."""

    def build(self):
        with self.beat(say="A rate change ripples through the economy."):
            title = self.title("Monetary transmission")
            self.write(title)
            economy = self.diagram(
                {
                    "rate": "Policy rate",
                    "credit": "Bank lending",
                    "spend": "Consumption",
                    "jobs": "Employment",
                    "cpi": "Inflation",
                },
                [
                    ("rate", "credit"),
                    ("credit", "spend"),
                    ("spend", "jobs"),
                    ("spend", "cpi"),
                ],
                layout="tree",  # a branching mechanism, not a chain
            )
            self.show(economy, at="center")

        with self.beat(say="Inflation is the target that closes the loop."):
            self.zoom(economy["cpi"])
            self.highlight(economy["cpi"], mode="box")
            self.pull_back()


class CompilerPipeline(Scene):
    """Compilers: a pass pipeline."""

    def build(self):
        with self.beat(say="Source becomes machine code in stages."):
            title = self.title("Compiler pipeline")
            self.write(title)
            # Six stages are wider than the frame, so `auto` snakes them onto
            # a second row — consecutive stages stay neighbours either way.
            passes = self.diagram(
                ["source", "tokens", "AST", "IR", "optimized", "machine code"],
                [
                    ("source", "tokens"),
                    ("tokens", "AST"),
                    ("AST", "IR"),
                    ("IR", "optimized"),
                    ("optimized", "machine code"),
                ],
            )
            self.show(passes, at="center")

        with self.beat(say="Optimization is where the interesting work happens."):
            self.spotlight(passes["optimized"], zoom=True)
            self.pull_back()
