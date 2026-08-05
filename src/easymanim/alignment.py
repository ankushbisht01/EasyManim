"""Word-level narration alignment: real audio timings for ``beat(say=...)``.

Without alignment, EasyManim *estimates* how long a spoken line takes from its
word count. With alignment — word timestamps from Whisper, a forced aligner,
or any TTS engine that reports them — the same beats stretch to the actual
audio, so lip-sync is structural rather than hand-tuned.

The matcher is deliberately forgiving: ``say=`` lines are matched against the
transcript by normalized tokens with a sliding window, scanning forward from
the previous match so repeated phrases resolve in scene order.
"""

from __future__ import annotations

import difflib
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import EasyManimError

_WORD = re.compile(r"[a-z0-9']+")

#: Minimum token-sequence similarity for a window to count as the spoken line.
_MATCH_THRESHOLD = 0.8


def _tokens(text: str) -> list[str]:
    return _WORD.findall(text.lower())


@dataclass(frozen=True)
class AlignedSpan:
    """Where one spoken line sits on the audio clock, in seconds."""

    start: float
    end: float

    @property
    def duration(self) -> float:
        return self.end - self.start


@dataclass(frozen=True)
class _Word:
    token: str
    start: float
    end: float


class NarrationAlignment:
    """A transcript with per-word timestamps, queryable by spoken line."""

    def __init__(self, words: Sequence[tuple[str, float, float]]) -> None:
        self._words = [
            _Word(token, float(start), float(end))
            for text, start, end in words
            for token in _tokens(text)
        ]
        if not self._words:
            raise EasyManimError(
                "Narration alignment contains no words.",
                hint="Expected word timestamps, e.g. "
                '[{"word": "Binary", "start": 0.0, "end": 0.28}, ...].',
            )
        self._cursor = 0

    # -- loading --------------------------------------------------------------
    @classmethod
    def load(cls, source: str | Path | Sequence[Any] | Mapping[str, Any]) -> NarrationAlignment:
        """Build an alignment from a file path or already-parsed data.

        Accepts the two shapes narration tools actually produce:

        - a flat list of ``{"word"|"text": ..., "start": ..., "end": ...}``
        - Whisper's verbose JSON: ``{"segments": [{"words": [...]}, ...]}``
          (segments without ``words`` fall back to segment-level timing)
        """
        data: Any = source
        if isinstance(source, (str, Path)):
            path = Path(source)
            if not path.exists():
                raise EasyManimError(
                    f"Narration alignment file not found: {path}",
                    hint="Generate one with e.g. `whisper audio.mp3 --word_timestamps True "
                    "--output_format json`.",
                )
            data = json.loads(path.read_text())

        entries: list[Any]
        if isinstance(data, Mapping) and "segments" in data:
            entries = []
            for segment in data["segments"]:
                entries.extend(segment.get("words") or [segment])
        elif isinstance(data, Mapping) and "words" in data:
            entries = list(data["words"])
        elif isinstance(data, Sequence):
            entries = list(data)
        else:
            raise EasyManimError(
                "Unrecognised narration alignment format.",
                hint='Pass a list of {"word", "start", "end"} entries or Whisper '
                "verbose-JSON with segments.",
            )

        words = []
        for entry in entries:
            text = entry.get("word") or entry.get("text") or ""
            if "start" not in entry or "end" not in entry:
                raise EasyManimError(
                    f"Alignment entry missing start/end: {entry!r}",
                    hint="Every word or segment needs numeric start and end seconds.",
                )
            words.append((text, entry["start"], entry["end"]))
        return cls(words)

    # -- matching -------------------------------------------------------------
    def span_for(self, text: str) -> AlignedSpan | None:
        """The audio span of one spoken line, or ``None`` if it isn't found.

        Scans forward from the previous match first (narration is spoken in
        scene order), then falls back to the whole transcript, so an
        out-of-order lookup still resolves rather than silently failing.
        """
        target = _tokens(text)
        if not target:
            return None
        found = self._search(target, self._cursor) or self._search(target, 0)
        if found is None:
            return None
        lo, hi = found
        self._cursor = hi
        return AlignedSpan(start=self._words[lo].start, end=self._words[hi - 1].end)

    def _search(self, target: list[str], from_index: int) -> tuple[int, int] | None:
        n = len(target)
        words = self._words
        best: tuple[float, int, int] | None = None
        # Allow the window to flex a little: transcription may merge or split
        # tokens relative to the script line.
        for size in range(max(1, n - 2), n + 3):
            for lo in range(from_index, len(words) - size + 1):
                window = [w.token for w in words[lo : lo + size]]
                ratio = difflib.SequenceMatcher(None, target, window).ratio()
                if ratio >= _MATCH_THRESHOLD and (best is None or ratio > best[0]):
                    best = (ratio, lo, lo + size)
        if best is None:
            return None
        return best[1], best[2]
