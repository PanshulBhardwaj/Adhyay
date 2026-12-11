"""Plain-language explanation of an already-computed profile.

The LLM receives only the computed numbers and evidence labels — never raw answers — and may only
rephrase. If it is unavailable, a deterministic explanation is returned. Either way, the scores,
focus areas and techniques shown to the student come from the scoring engine, not from this text."""
from __future__ import annotations

import json
import logging
from typing import Any

from pydantic import BaseModel, Field

from app.llm.provider import LLMError, get_llm
from app.models import LearningProfile
from app.modules.diagnostic.question_bank import DIMENSIONS

log = logging.getLogger("adhyay.explainer")


class Explanation(BaseModel):
    summary: str = Field(max_length=1200)
    focus_explanation: str = Field(max_length=1200)
    strengths_explanation: str = Field(max_length=800)


def deterministic_explanation(p: LearningProfile) -> dict[str, Any]:
    scores = p.dimension_scores
    ordered = sorted(scores.items(), key=lambda kv: kv[1])
    lines = ", ".join(f"{DIMENSIONS[d]} {round(v)}" for d, v in ordered)
    if p.primary_focus:
        focus = f"Your main area to work on is {DIMENSIONS[p.primary_focus]}"
        if p.secondary_focus:
            focus += f", followed by {DIMENSIONS[p.secondary_focus]}"
        focus += ". These had both lower scores and repeated evidence across several questions, not just one slip."
    else:
        focus = "No single area showed repeated difficulty, so there is no focus area yet. More practice data will sharpen this."
    strengths = (f"Relative strengths: {', '.join(DIMENSIONS[s] for s in p.strengths)}." if p.strengths
                 else "No dimension stood out as a clear strength in this short assessment.")
    return {"summary": f"Scores from lowest to highest: {lines}. Evidence level: {p.assessment_confidence}.",
            "focus_explanation": focus, "strengths_explanation": strengths, "source": "deterministic"}


def explain_profile(p: LearningProfile) -> dict[str, Any]:
    payload = {
        "dimension_scores": {DIMENSIONS[d]: v for d, v in p.dimension_scores.items()},
        "primary_focus": DIMENSIONS.get(p.primary_focus or "", None),
        "secondary_focus": DIMENSIONS.get(p.secondary_focus or "", None),
        "strengths": [DIMENSIONS[s] for s in p.strengths],
        "assessment_confidence": p.assessment_confidence,
        "observations": p.evidence.get("observations", []),
        "techniques": [r["technique"] for r in p.recommendations],
    }
    try:
        llm = get_llm()
        out = llm.generate_json(
            system=("You explain a JEE student's diagnostic results in warm, plain English (Indian student audience). "
                    "You must not change, add or invent scores, focus areas, techniques or claims of accuracy. "
                    "Say clearly this is a provisional profile from one short assessment, not a label."),
            user=f"Computed results (authoritative):\n{json.dumps(payload)}",
            schema=Explanation, tier="fast", max_tokens=900)
        return {**out.model_dump(), "source": "llm"}
    except LLMError as exc:
        log.info("explainer.fallback", extra={"reason": type(exc).__name__})
        return deterministic_explanation(p)
