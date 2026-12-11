"""Stage C — convert extracted pages into structured chapter data, with grounding checks."""
from __future__ import annotations

import logging
from typing import Any

from app.llm.provider import get_llm
from app.llm.untrusted import untrusted_preamble, wrap_untrusted
from app.modules.personalization.schemas import ChapterStructure
from app.modules.validation.grounding import SourceIndex

log = logging.getLogger("adhyay.structuring")
CHUNK_CHARS = 90_000

SYSTEM = """You are an expert JEE {subject} teacher building a faithful map of a chapter from a student's study material.
Extract — do not invent — the chapter's topics, definitions, formulas (as LaTeX), derivations, worked examples and exercises.
For every definition, formula, derivation, example and exercise:
- `source_excerpt` must be copied VERBATIM from the document (up to ~300 characters), so it can be verified.
- `page` is the page number shown in the [page N] markers.
Preserve the document's notation, units and assumptions. If the document omits something standard, do not add it here.
{preamble}"""


def _chunks(pages: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    out, cur, size = [], [], 0
    for p in pages:
        if cur and size + len(p["text"]) > CHUNK_CHARS:
            out.append(cur)
            cur, size = [], 0
        cur.append(p)
        size += len(p["text"])
    if cur:
        out.append(cur)
    return out


def _merge(parts: list[ChapterStructure]) -> ChapterStructure:
    base = parts[0].model_copy(deep=True)
    for p in parts[1:]:
        for field in ("topics", "definitions", "formulas", "derivations", "examples", "exercises", "concept_links", "units_notation"):
            getattr(base, field).extend(getattr(p, field))
    return base


def structure_chapter(pages: list[dict[str, Any]], subject: str, chapter: str) -> tuple[ChapterStructure, dict[str, Any]]:
    llm = get_llm()
    parts: list[ChapterStructure] = []
    suspicious: list[str] = []
    for chunk in _chunks(pages):
        text = "\n".join(f"[page {p['page']}]\n{p['text']}" for p in chunk)
        wrapped = wrap_untrusted(text)
        suspicious.extend(wrapped.suspicious_phrases)
        parts.append(llm.generate_json(
            system=SYSTEM.format(subject=subject, preamble=untrusted_preamble(wrapped.boundary)),
            user=f"Chapter as named by the student: {chapter!r}\n\n{wrapped.text}",
            schema=ChapterStructure, tier="reasoning"))
    structure = _merge(parts) if parts else ChapterStructure(chapter_title=chapter)

    # Grounding: drop "source" items whose excerpt is not actually in the PDF; fix page numbers.
    index = SourceIndex(pages)
    dropped: dict[str, int] = {}
    for field in ("definitions", "formulas", "derivations", "examples", "exercises"):
        kept = []
        for item in getattr(structure, field):
            if index.grounded(item.source_excerpt):
                located = index.locate_page(item.source_excerpt)
                if located:
                    item.page = located
                kept.append(item)
            else:
                dropped[field] = dropped.get(field, 0) + 1
        setattr(structure, field, kept)
    report = {"ungrounded_dropped": dropped, "suspicious_phrase_count": len(suspicious),
              "chunks": len(parts)}
    if suspicious:
        log.warning("security.prompt_injection_suspected", extra={"count": len(suspicious)})
    return structure, report
