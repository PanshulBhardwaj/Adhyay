"""Stage F — validation of teaching content (questions are validated in questions/generator.py)."""
from __future__ import annotations

from typing import Any

from app.modules.personalization.schemas import ChapterStructure, TeachingContent
from app.modules.validation.grounding import normalize
from app.modules.validation.math_validator import check_worked_example, latex_issues


def _all_text(tc: TeachingContent) -> list[tuple[str, str]]:
    items = [("overview", tc.overview)]
    for e in tc.explanations:
        items += [(f"explanation:{e.topic}", e.body), (f"analogy:{e.topic}", e.analogy or "")]
    for w in tc.worked_examples:
        items += [(f"example:{w.title}", w.problem)] + [(f"example:{w.title}", s) for s in w.steps]
    for m in tc.common_mistakes:
        items += [("mistake", m.mistake), ("mistake", m.why_wrong), ("mistake", m.fix)]
    for f in tc.flashcards:
        items += [("flashcard", f.front), ("flashcard", f.back)]
    for r in tc.revision_sheet:
        items += [(f"revision:{r.heading}", p) for p in r.points]
    return items


def validate_teaching_content(tc: TeachingContent, structure: ChapterStructure,
                              source_pages: set[int]) -> tuple[TeachingContent, dict[str, Any]]:
    report: dict[str, Any] = {"latex_issues": [], "worked_examples_removed": [], "coverage_missing": [],
                              "source_claims_corrected": 0}
    for where, text in _all_text(tc):
        for issue in latex_issues(text):
            report["latex_issues"].append({"where": where[:80], "issue": issue})

    kept = []
    for w in tc.worked_examples:
        problems = check_worked_example(w.final_value, w.check_expression)
        if problems:
            report["worked_examples_removed"].append({"title": w.title, "problems": problems})
            continue
        # A worked example can only claim to be from the source if it cites a real page.
        if w.is_from_source and (w.based_on_source_page not in source_pages):
            w.is_from_source = False
            report["source_claims_corrected"] += 1
        kept.append(w)
    tc.worked_examples = kept

    covered = normalize(" ".join(t for _, t in _all_text(tc)))
    for topic in structure.topics:
        words = [w for w in normalize(topic.title).split() if len(w) > 3]
        if words and not any(w in covered for w in words):
            report["coverage_missing"].append(topic.title)
    report["passed"] = not report["latex_issues"] and not report["coverage_missing"]
    return tc, report
