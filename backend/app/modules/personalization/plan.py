"""Deterministic teaching plan: learning profile → how this chapter will be taught.

The plan, not the LLM, decides emphasis, order and practice mix. The LLM fills the plan with content.
This is what makes two students' documents differ in *learning experience*, not just wording (Part 5)."""
from __future__ import annotations

from typing import Any

SECTIONS = [
    "overview", "source_concepts", "explanations", "formulas", "visuals", "worked_examples",
    "common_mistakes", "source_examples", "practice_main", "practice_advanced", "solutions",
    "active_recall", "revision_sheet", "self_assessment",
]

# How much each weak dimension pulls each section's emphasis up (added to a base of 1.0).
_PULL: dict[str, dict[str, float]] = {
    "D1": {"explanations": 1.5, "visuals": 1.2, "common_mistakes": 0.6, "self_assessment": 0.3},
    "D2": {"formulas": 1.2, "active_recall": 1.6, "revision_sheet": 1.0, "common_mistakes": 0.4},
    "D3": {"worked_examples": 1.6, "practice_main": 0.8, "source_examples": 0.6},
    "D4": {"worked_examples": 0.8, "common_mistakes": 0.6, "practice_main": 0.6, "practice_advanced": 0.4},
    "D5": {"practice_advanced": 1.6, "worked_examples": 0.6, "solutions": 0.5},
    "D6": {"common_mistakes": 1.2, "solutions": 1.0, "practice_main": 0.6},
}

_STYLE: dict[str, list[str]] = {
    "D1": ["Build physical/mathematical intuition before any formula.",
           "Use one everyday analogy per core idea and say where the analogy breaks.",
           "Decompose each concept into small steps; ask a 'what changes if…' check question after each.",
           "Prefer comparison tables (e.g. linear vs rotational) and step flows."],
    "D2": ["Lead each topic with the formulas to remember, each with its conditions of validity.",
           "Group commonly confused formulas side by side and state the distinguishing feature.",
           "Produce many short flashcards and recall prompts; suggest a spaced revision schedule.",
           "Give memory associations that are accurate (never a mnemonic that encodes a wrong value)."],
    "D3": ["Every concept is followed immediately by a worked example, then a 'now you try' variant.",
           "Show explicitly which concept unlocks which step (concept-to-question mapping).",
           "Increase difficulty in small steps."],
    "D4": ["Before each worked solution, state how to recognise which principle applies and why alternatives fail.",
           "Teach decomposition: knowns → unknowns → linking principle → equations.",
           "Include 'identify the approach' prompts before calculation."],
    "D5": ["Connect this chapter with prerequisite and neighbouring chapters.",
           "Show alternative solution methods for at least two problems.",
           "Include multi-concept, unfamiliar-setup problems in JEE Advanced style."],
    "D6": ["In every solution, show unit checks and an order-of-magnitude sanity check.",
           "List common substitution, sign and unit errors for this chapter.",
           "Add a final 'verify' step to each worked example."],
}

_SEQUENCE: dict[str, list[str]] = {
    "D1": ["overview", "explanations", "visuals", "source_concepts", "formulas", "worked_examples", "common_mistakes",
           "source_examples", "practice_main", "practice_advanced", "solutions", "active_recall", "revision_sheet", "self_assessment"],
    "D2": ["overview", "formulas", "source_concepts", "active_recall", "explanations", "visuals", "worked_examples",
           "common_mistakes", "source_examples", "practice_main", "practice_advanced", "solutions", "revision_sheet", "self_assessment"],
    "D3": ["overview", "source_concepts", "formulas", "worked_examples", "explanations", "source_examples", "common_mistakes",
           "practice_main", "practice_advanced", "solutions", "visuals", "active_recall", "revision_sheet", "self_assessment"],
}


def build_plan(profile_scores: dict[str, float], primary: str | None, secondary: str | None,
               exam_target: str, preferences: dict[str, str] | None = None) -> dict[str, Any]:
    preferences = preferences or {}
    weights = {s: 1.0 for s in SECTIONS}
    for dim in filter(None, (primary, secondary)):
        factor = 1.0 if dim == primary else 0.55
        for section, pull in _PULL[dim].items():
            weights[section] += pull * factor
    # Mild continuous adjustment from all six scores (lower score → slightly more emphasis).
    for dim, sc in profile_scores.items():
        deficit = max(0.0, 70.0 - float(sc)) / 70.0
        for section, pull in _PULL.get(dim, {}).items():
            weights[section] += 0.25 * pull * deficit

    if exam_target == "main":
        weights["practice_advanced"] *= 0.5
    elif exam_target == "advanced":
        weights["practice_main"] *= 0.7
        weights["practice_advanced"] *= 1.3

    total = sum(weights.values())
    emphasis = {s: round(w / total, 4) for s, w in weights.items()}

    # Practice mix: 16 questions total, split by emphasis and exam target.
    n_total = 16
    adv_share = weights["practice_advanced"] / (weights["practice_advanced"] + weights["practice_main"])
    n_adv = max(3, round(n_total * adv_share)) if exam_target != "main" else max(2, round(n_total * adv_share))
    n_main = n_total - n_adv
    mix = {
        "main_mcq_single": max(2, round(n_main * 0.6)),
        "main_numerical_value": 0,
        "advanced_multi_correct": max(1, round(n_adv * 0.5)),
        "advanced_multi_concept": 0,
    }
    mix["main_numerical_value"] = max(1, n_main - mix["main_mcq_single"])
    mix["advanced_multi_concept"] = max(1, n_adv - mix["advanced_multi_correct"])

    weak = [d for d in (primary, secondary) if d]
    targeting = {d: (0.5 if d == primary else 0.25) for d in weak}
    difficulty_curve = ["easy", "easy", "medium", "medium", "medium", "hard"]
    if primary == "D5" or exam_target == "advanced":
        difficulty_curve = ["easy", "medium", "medium", "hard", "hard", "hard"]
    elif primary in ("D1", "D3"):
        difficulty_curve = ["easy", "easy", "easy", "medium", "medium", "hard"]

    style: list[str] = []
    for d in weak:
        style.extend(_STYLE[d])
    if not weak:
        style = ["Balanced treatment: intuition, formulas and practice in equal measure.",
                 "Stretch with multi-concept problems since no specific weakness was identified."]

    detail = preferences.get("solution_detail", "standard")
    counts = {
        "explanations_depth": "deep" if primary == "D1" else ("standard" if primary != "D2" else "concise"),
        "worked_examples": 6 if primary in ("D3", "D4") else (4 if primary in ("D1", "D5", "D6") else 3),
        "flashcards": 24 if primary == "D2" else (12 if secondary == "D2" else 6),
        "recall_prompts": 15 if primary == "D2" else 6,
        "common_mistakes": 10 if primary == "D6" else 6,
        "comparisons": 3 if primary == "D1" else 1,
        "solution_detail": "detailed" if primary in ("D3", "D4", "D6") else detail,
    }
    sequence = _SEQUENCE.get(primary or "", SECTIONS)
    return {"plan_version": "p1", "primary": primary, "secondary": secondary, "exam_target": exam_target,
            "emphasis": emphasis, "sequence": sequence, "style_directives": style, "counts": counts,
            "practice_mix": mix, "dimension_targeting": targeting, "difficulty_curve": difficulty_curve}
