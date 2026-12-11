"""Deterministic, transparent diagnostic scoring (spec 4.1).

No LLM is involved. Given the question bank and a set of raw responses, this module:

1. Grades each response and classifies the error (conceptual / calculation / unit / ...).
2. Turns each response into weighted *evidence items* for one or more dimensions.
   - The question's own dimension weights.
   - Error routing: a calculation/unit/misread error is evidence about Accuracy (D6), and only
     partially counts against the question's own dimension (the method may have been right).
     A recall error on a non-memory item is weak evidence about D2, a strategy error about D4,
     a conceptual error on an application/reasoning item about D1.
   - Correct answers on computational items are weak positive evidence for D6.
3. Applies confidence and timing modifiers that never reward raw speed.
4. Scores each dimension with shrinkage toward 50 so a single answer cannot dominate.
5. Picks focus areas only where there is enough *deficit evidence* (≥ 1.5 wrong-answer
   equivalents) — one incorrect answer can never produce a diagnosis.

Every number that influences the profile is recorded in `evidence` so it can be shown to the student.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from typing import Any

from app.modules.diagnostic.question_bank import DIMENSIONS, QUESTIONS_BY_ID

SCORING_VERSION = "s1.0"

PRIOR_WEIGHT = 1.0           # pseudo-evidence at 50%
FOCUS_THRESHOLD = 60.0       # below this a dimension may be a focus area
MIN_DEFICIT_FOR_FOCUS = 1.5  # Σ w·(1−credit) needed before a dimension can be called a focus
STRENGTH_THRESHOLD = 75.0
EXECUTION_ERRORS = {"calculation", "unit", "misread"}


@dataclass
class RawResponse:
    question_id: str
    answer: dict[str, Any]          # {"selected": [...]} | {"value": float} | {"acknowledged": true}
    time_taken_ms: int
    confidence: int | None = None   # 1..5
    attempts: int = 1


@dataclass
class GradedResponse:
    question_id: str
    correctness: float | None       # 0..1, None for study cards / unanswered
    error_category: str | None
    notes: list[str] = field(default_factory=list)


@dataclass
class EvidenceItem:
    question_id: str
    dimension: str
    weight: float
    credit: float
    reason: str


@dataclass
class DimensionResult:
    dimension: str
    name: str
    score: float
    evidence_weight: float
    deficit: float
    confidence: str
    items: list[EvidenceItem]


@dataclass
class ProfileResult:
    scoring_version: str
    dimension_scores: dict[str, float]
    dimensions: dict[str, DimensionResult]
    primary_focus: str | None
    secondary_focus: str | None
    strengths: list[str]
    assessment_confidence: str
    graded: list[GradedResponse]
    observations: list[str]

    def evidence_json(self) -> dict[str, Any]:
        return {
            "dimensions": {
                d: {"score": r.score, "evidence_weight": round(r.evidence_weight, 2), "deficit": round(r.deficit, 2),
                    "confidence": r.confidence, "items": [asdict(i) for i in r.items]}
                for d, r in self.dimensions.items()
            },
            "observations": self.observations,
            "graded": [asdict(g) for g in self.graded],
            "parameters": {"prior_weight": PRIOR_WEIGHT, "focus_threshold": FOCUS_THRESHOLD,
                           "min_deficit_for_focus": MIN_DEFICIT_FOR_FOCUS, "strength_threshold": STRENGTH_THRESHOLD},
        }


# ---------------------------------------------------------------- grading

def _match_numeric(value: float, target: float, tol: float) -> bool:
    return math.isfinite(value) and abs(value - target) <= tol


def grade(raw: RawResponse) -> GradedResponse:
    q = QUESTIONS_BY_ID.get(raw.question_id)
    if q is None:
        raise ValueError(f"Unknown question {raw.question_id}")
    qtype, key = q["type"], q["answer"]

    if qtype == "study":
        return GradedResponse(raw.question_id, None, None)

    if qtype in ("single", "multi"):
        valid = {o["id"] for o in q["options"]}
        selected = [s for s in raw.answer.get("selected", []) if s in valid]
        if not selected:
            return GradedResponse(raw.question_id, None, None, ["unanswered"])
        correct = set(key["correct"])
        chosen = set(selected)
        if qtype == "single":
            pick = selected[0]
            if pick in correct:
                return GradedResponse(raw.question_id, 1.0, None)
            return GradedResponse(raw.question_id, 0.0, key["errors"].get(pick, "unclassified"))
        # multi-correct: JEE-style partial credit, any wrong option → 0
        wrong = chosen - correct
        if wrong:
            cat = next((key["errors"][w] for w in sorted(wrong) if w in key["errors"]), "unclassified")
            return GradedResponse(raw.question_id, 0.0, cat)
        if chosen == correct:
            return GradedResponse(raw.question_id, 1.0, None)
        return GradedResponse(raw.question_id, round(len(chosen) / len(correct) * 0.75, 3),
                              key.get("missed_error", "unclassified"), ["partially correct"])

    if qtype == "numeric":
        try:
            value = float(raw.answer.get("value"))
        except (TypeError, ValueError):
            return GradedResponse(raw.question_id, None, None, ["unanswered"])
        if not math.isfinite(value):
            return GradedResponse(raw.question_id, None, None, ["invalid number"])
        if _match_numeric(value, key["value"], key["tolerance"]):
            return GradedResponse(raw.question_id, 1.0, None)
        for e in key.get("errors", []):
            if _match_numeric(value, e["value"], e["tolerance"]):
                return GradedResponse(raw.question_id, 0.0, e["category"])
        return GradedResponse(raw.question_id, 0.0, "unclassified")

    raise ValueError(f"Unsupported question type {qtype}")


# ---------------------------------------------------------------- evidence

def _modifiers(q: dict[str, Any], raw: RawResponse, g: GradedResponse) -> tuple[float, list[str]]:
    """Confidence/timing adjustments to a *correct* answer's credit. Speed is never rewarded."""
    factor, notes = 1.0, []
    expected = q["meta"]["expected_time_s"]
    secs = raw.time_taken_ms / 1000
    if g.correctness and g.correctness >= 1.0:
        if raw.confidence is not None and raw.confidence <= 2:
            factor *= 0.85
            notes.append("correct but low confidence (fragile)")
        if q["type"] in ("single", "multi") and secs < min(4.0, 0.15 * expected):
            factor *= 0.85
            notes.append("answered very quickly — possible guess")
    return factor, notes


def build_evidence(raws: list[RawResponse]) -> tuple[list[GradedResponse], list[EvidenceItem], list[str]]:
    graded: list[GradedResponse] = []
    items: list[EvidenceItem] = []
    observations: list[str] = []

    for raw in raws:
        q = QUESTIONS_BY_ID[raw.question_id]
        g = grade(raw)
        graded.append(g)
        if g.correctness is None:
            continue
        factor, notes = _modifiers(q, raw, g)
        g.notes.extend(notes)
        secs = raw.time_taken_ms / 1000
        expected = q["meta"]["expected_time_s"]

        own_credit = g.correctness * factor
        # Execution errors: the method may have been right — partial credit on the item's own dimension.
        if g.error_category in EXECUTION_ERRORS:
            own_credit = 0.5
        for dim, w in q["weights"].items():
            credit = own_credit
            reason = "correct" if g.correctness >= 1 else f"{g.error_category or 'incorrect'}"
            if dim == "D6" and secs > 2.5 * expected:
                credit *= 0.9
                reason += "; well over suggested time"
            items.append(EvidenceItem(raw.question_id, dim, w, round(credit, 3), reason))

        # Routing across dimensions.
        own = set(q["weights"])
        if g.error_category in EXECUTION_ERRORS and "D6" not in own:
            items.append(EvidenceItem(raw.question_id, "D6", 0.7, 0.0, f"{g.error_category} error on {q['id']}"))
        if g.error_category == "recall" and "D2" not in own:
            items.append(EvidenceItem(raw.question_id, "D2", 0.5, 0.0, "formula recalled incorrectly"))
        if g.error_category == "strategy" and "D4" not in own:
            items.append(EvidenceItem(raw.question_id, "D4", 0.5, 0.0, "wrong approach chosen"))
        if g.error_category == "conceptual" and own & {"D3", "D5"} and "D1" not in own:
            items.append(EvidenceItem(raw.question_id, "D1", 0.4, 0.0, "conceptual error inside a multi-step problem"))
        if g.correctness >= 1 and q["meta"].get("has_computation") and "D6" not in own:
            items.append(EvidenceItem(raw.question_id, "D6", 0.3, 1.0, "computation carried out accurately"))

        if g.correctness == 0 and raw.confidence is not None and raw.confidence >= 4:
            g.notes.append("confident but incorrect — possible misconception")

    # Memory probe: immediate vs delayed.
    by_id = {g.question_id: g for g in graded}
    imm = [by_id[q].correctness for q in ("m1",) if q in by_id and by_id[q].correctness is not None]
    dly = [by_id[q].correctness for q in ("m3", "m4") if q in by_id and by_id[q].correctness is not None]
    if imm and dly:
        i, d = sum(imm) / len(imm), sum(dly) / len(dly)
        if i - d >= 0.5:
            observations.append("Recall dropped noticeably between the immediate and delayed memory questions.")
        elif d >= i:
            observations.append("Delayed recall held up as well as immediate recall.")
    confident_errors = [g.question_id for g in graded if "confident but incorrect — possible misconception" in g.notes]
    if len(confident_errors) >= 2:
        observations.append(f"{len(confident_errors)} answers were given with high confidence but were incorrect — "
                            "worth reviewing those concepts rather than only practising more questions.")
    return graded, items, observations


# ---------------------------------------------------------------- scoring

def _confidence_label(weight: float) -> str:
    if weight < 1.5:
        return "low"
    if weight < 3.0:
        return "moderate"
    return "high"


def score(raws: list[RawResponse]) -> ProfileResult:
    graded, items, observations = build_evidence(raws)
    dims: dict[str, DimensionResult] = {}
    for d, name in DIMENSIONS.items():
        mine = [i for i in items if i.dimension == d]
        w = sum(i.weight for i in mine)
        earned = sum(i.weight * i.credit for i in mine)
        deficit = w - earned
        s = 100.0 * (earned + PRIOR_WEIGHT * 0.5) / (w + PRIOR_WEIGHT)
        dims[d] = DimensionResult(d, name, round(s, 1), w, deficit, _confidence_label(w), mine)

    candidates = sorted(
        (r for r in dims.values()
         if r.score < FOCUS_THRESHOLD and r.deficit >= MIN_DEFICIT_FOR_FOCUS and r.confidence != "low"),
        key=lambda r: (r.score, -r.deficit),
    )
    primary = candidates[0].dimension if candidates else None
    secondary = candidates[1].dimension if len(candidates) > 1 else None
    strengths = [r.dimension for r in sorted(dims.values(), key=lambda r: -r.score)
                 if r.score >= STRENGTH_THRESHOLD and r.confidence != "low"]

    scored_total = sum(1 for q in QUESTIONS_BY_ID.values() if q["type"] != "study")
    answered = sum(1 for g in graded if g.correctness is not None)
    coverage = answered / scored_total if scored_total else 0
    if coverage < 0.75 or any(r.confidence == "low" for r in dims.values()):
        overall = "low"
    else:
        # A ~16-item first assessment is never reported as "high" confidence.
        overall = "moderate"
    if primary is None:
        observations.append("No dimension showed enough consistent difficulty to be called a focus area yet.")

    return ProfileResult(SCORING_VERSION, {d: r.score for d, r in dims.items()}, dims,
                         primary, secondary, strengths, overall, graded, observations)
