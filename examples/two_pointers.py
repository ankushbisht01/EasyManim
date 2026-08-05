"""A narrated explainer built the way the LLM pipeline builds them.

The whole toolchain in one scene:

- ``sync``: word-level timestamps (inline here; normally Whisper JSON via
  ``self.sync("narration.words.json")``) drive every beat, so visuals track
  the real audio — leading silence included.
- Domain elements (``array``, ``pointer``) instead of hand-built rectangles.
- Moves (``ripple``, ``spotlight``, ``annotate``) and camera verbs
  (``zoom``/``pull_back``) for film, not slides.

Try:
    easy check examples/two_pointers.py TwoPointers --strict
    easy plan  examples/two_pointers.py TwoPointers
    easy storyboard examples/two_pointers.py TwoPointers
"""

from easymanim import Scene

#: What a word-timestamp transcript looks like (Whisper: --word_timestamps
#: True --output_format json). Inline so the example runs with no audio file.
WORDS = [
    {"word": "Two", "start": 0.20, "end": 0.42},
    {"word": "pointers", "start": 0.42, "end": 0.88},
    {"word": "walk", "start": 0.88, "end": 1.16},
    {"word": "toward", "start": 1.16, "end": 1.48},
    {"word": "each", "start": 1.48, "end": 1.66},
    {"word": "other", "start": 1.66, "end": 2.05},
    {"word": "A", "start": 2.80, "end": 2.94},
    {"word": "ripple", "start": 2.94, "end": 3.30},
    {"word": "of", "start": 3.30, "end": 3.42},
    {"word": "comparisons", "start": 3.42, "end": 4.10},
    {"word": "narrows", "start": 4.10, "end": 4.52},
    {"word": "the", "start": 4.52, "end": 4.62},
    {"word": "window", "start": 4.62, "end": 5.05},
    {"word": "Zoom", "start": 5.80, "end": 6.10},
    {"word": "in", "start": 6.10, "end": 6.24},
    {"word": "on", "start": 6.24, "end": 6.38},
    {"word": "the", "start": 6.38, "end": 6.48},
    {"word": "pair", "start": 6.48, "end": 6.80},
    {"word": "that", "start": 6.80, "end": 6.96},
    {"word": "matters", "start": 6.96, "end": 7.45},
    {"word": "And", "start": 8.20, "end": 8.36},
    {"word": "there", "start": 8.36, "end": 8.58},
    {"word": "is", "start": 8.58, "end": 8.70},
    {"word": "the", "start": 8.70, "end": 8.80},
    {"word": "answer", "start": 8.80, "end": 9.30},
]


class TwoPointers(Scene):
    def build(self):
        self.sync(WORDS)

        with self.beat(say="Two pointers walk toward each other."):
            title = self.title("Two pointers")
            self.write(title)
            arr = self.array([2, 4, 7, 11, 15, 21], indices=True)
            self.show(arr, below=title)
            lo = self.pointer(arr[0], label="lo", direction=(0, -1, 0))
            hi = self.pointer(arr[5], label="hi", direction=(0, -1, 0))
            self.show(lo, hi)

        with self.beat(say="A ripple of comparisons narrows the window."):
            self.ripple(arr)
            self.highlight(arr[1], mode="box")

        with self.beat(say="Zoom in on the pair that matters."):
            self.spotlight(arr)
            self.zoom(arr)

        with self.beat(say="And there is the answer."):
            self.pull_back()
            self.annotate(arr[2], "the answer", side="below")
