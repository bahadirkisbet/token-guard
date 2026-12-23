"""Compare each request with a trusted set of example prompts."""

import math
import re
import unicodedata
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

_BREAK = re.compile(r"[.,;:!?\n]+|\b(?:and|also|then|but|ve|ayrıca|sonra|ama)\b")
_LIMIT = 4096


@dataclass(frozen=True)
class Decision:
    """Scores describe the deciding segment, which is never included in the output."""

    action: Literal["allow", "deny", "review"]
    reason: str
    allow_score: float = 0.0
    deny_score: float = 0.0


def _normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold().replace("i\u0307", "i")


def _words(text: str) -> str:
    return " ".join(re.findall(r"[^\W_]+", text))


def _vector(text: str) -> dict[str, float]:
    padded = f" {text} "
    counts = Counter(padded[i:i+n] for n in (3, 4, 5)
                     for i in range(len(padded) - n + 1))
    norm = math.sqrt(sum(v*v for v in counts.values()))
    return {k: v / norm for k, v in counts.items()}


def _examples(items: Sequence[str]) -> dict[str, dict[str, float]]:
    if isinstance(items, str) or not isinstance(items, Sequence):
        raise TypeError("Examples must be a list or tuple of strings")
    result = {}
    for item in items:
        if not isinstance(item, str):
            raise TypeError("Each example must be a string")
        if len(item) > _LIMIT:
            raise ValueError("Examples cannot exceed 4096 characters")
        text = _words(_normalize(item))
        if not text:
            raise ValueError("Examples must contain letters or numbers")
        result[text] = _vector(text)
    return result


def _best(query: dict[str, float], examples: dict[str, dict[str, float]]) -> float:
    def cosine(ref: dict[str, float]) -> float:
        small, large = (query, ref) if len(query) < len(ref) else (ref, query)
        return min(1.0, sum(v * large.get(k, 0.0) for k, v in small.items()))

    return max(map(cosine, examples.values()), default=0.0)


class TokenGuard:
    """Compile trusted examples once, then call check() for each user message."""

    def __init__(self, *, allowed: Sequence[str], not_allowed: Sequence[str] = (),
                 threshold: float = 0.3, margin: float = 0.1):
        for name, value in (("threshold", threshold), ("margin", margin)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 < value <= 1:
                raise ValueError(f"{name} must be a number in (0, 1]")
        self._yes = _examples(allowed)
        self._no = _examples(not_allowed)
        if not self._yes:
            raise ValueError("Provide at least one allowed example")
        if self._yes.keys() & self._no.keys():
            raise ValueError("An example cannot belong to both lists")
        self.threshold = threshold
        self.margin = margin

    def _score(self, text: str) -> Decision:
        q = _vector(text)
        yes = 1.0 if text in self._yes else _best(q, self._yes)
        no = 1.0 if text in self._no else _best(q, self._no)
        if no == 1.0 or (no >= self.threshold and no - yes >= self.margin):
            return Decision("deny", "negative_match", yes, no)
        if max(yes, no) < self.threshold:
            return Decision("review", "weak_match", yes, no)
        if yes - no < self.margin:
            return Decision("review", "ambiguous", yes, no)
        return Decision("allow", "positive_match", yes, no)

    def check(self, text: str) -> Decision:
        """Evaluate the full message and its clauses. Deny wins over review."""
        if not isinstance(text, str):
            raise TypeError("Expected a string")
        if len(text) > _LIMIT:
            return Decision("review", "too_long")
        normalized = _normalize(text)
        whole = _words(normalized)
        if not whole:
            return Decision("review", "empty")
        result = self._score(whole)
        if result.action == "deny":
            return result
        for clause in dict.fromkeys(map(_words, _BREAK.split(normalized))):
            if not clause or clause == whole:
                continue
            part = self._score(clause)
            if part.action == "deny":
                return part
            if result.action == "allow" and (
                part.action == "review" or part.allow_score < result.allow_score
            ):
                result = part
        return result
