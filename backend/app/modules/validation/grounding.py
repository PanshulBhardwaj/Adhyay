"""Source-grounding: anything labelled as coming from the student's PDF must actually be in it."""
from __future__ import annotations

import re

_WS = re.compile(r"\s+")
_NONWORD = re.compile(r"[^\w$=+\-*/^().]+", re.UNICODE)


def normalize(text: str) -> str:
    return _WS.sub(" ", _NONWORD.sub(" ", text.lower())).strip()


def shingles(text: str, n: int = 4) -> set[tuple[str, ...]]:
    words = normalize(text).split()
    if len(words) < n:
        return {tuple(words)} if words else set()
    return {tuple(words[i : i + n]) for i in range(len(words) - n + 1)}


class SourceIndex:
    def __init__(self, pages: list[dict]) -> None:
        self.page_text = {p["page"]: normalize(p.get("text", "")) for p in pages}
        self.all_text = " ".join(self.page_text.values())
        self.all_shingles = shingles(self.all_text)

    def grounded(self, excerpt: str, threshold: float = 0.6) -> bool:
        ex = normalize(excerpt)
        if len(ex) < 12:
            return False
        if ex in self.all_text:
            return True
        sh = shingles(ex)
        if not sh:
            return False
        return len(sh & self.all_shingles) / len(sh) >= threshold

    def locate_page(self, excerpt: str) -> int | None:
        ex = normalize(excerpt)
        for page, text in self.page_text.items():
            if ex[:60] and ex[:60] in text:
                return page
        sh = shingles(ex)
        best, best_score = None, 0.0
        for page, text in self.page_text.items():
            score = len(sh & shingles(text)) / max(1, len(sh))
            if score > best_score:
                best, best_score = page, score
        return best if best_score >= 0.5 else None
