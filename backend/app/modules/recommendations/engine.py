"""Deterministic recommendation engine: computed profile → study techniques with reasons.

The LLM never chooses techniques. It may only rephrase (see profiles/explainer.py)."""
from __future__ import annotations

from typing import Any

from app.modules.diagnostic.question_bank import DIMENSIONS

TECHNIQUES: dict[str, list[dict[str, str]]] = {
    "D1": [
        {"technique": "Stepwise concept decomposition", "how": "Break each idea into the smallest statements and check you can justify each one."},
        {"technique": "Feynman technique", "how": "Explain the concept in plain words as if teaching a classmate; wherever you stall, go back to the source."},
        {"technique": "Visual explanations and analogies", "how": "Draw the situation (forces, energy diagrams, orbitals) before writing any equation."},
        {"technique": "What-changes questions", "how": "Ask what happens to every quantity when one variable is changed, and answer before calculating."},
    ],
    "D2": [
        {"technique": "Active recall", "how": "Close the book and write formulas and definitions from memory, then check."},
        {"technique": "Spaced repetition", "how": "Revisit each formula sheet after 1, 3, 7 and 14 days instead of rereading daily."},
        {"technique": "Flashcards for formulas", "how": "One formula per card, with its conditions of validity on the back."},
        {"technique": "Memory associations", "how": "Link look-alike formulas by what differs (e.g. 2/5 vs 2/3 for solid vs hollow sphere)."},
    ],
    "D3": [
        {"technique": "Worked example → modified problem", "how": "After each worked example, change one condition and solve again without looking."},
        {"technique": "Concept-to-question mapping", "how": "For each solved question, write which concept unlocked it."},
        {"technique": "Progressive difficulty", "how": "Move from direct substitution to two-step to unfamiliar setups only after 80% accuracy."},
    ],
    "D4": [
        {"technique": "Approach-first practice", "how": "Before solving, write the governing principle and why the others don't apply."},
        {"technique": "Question pattern recognition", "how": "Classify questions by the cue that signals the method (pivot → angular momentum, symmetric limits → King's property)."},
        {"technique": "Problem decomposition", "how": "Split a problem into knowns, unknowns and the link between them before choosing equations."},
    ],
    "D5": [
        {"technique": "Multi-concept exercises", "how": "Practise questions that require two chapters at once (e.g. rotation + collisions)."},
        {"technique": "Alternative solution methods", "how": "Re-solve a problem a second way (energy vs forces, substitution vs property) and compare."},
        {"technique": "JEE Advanced-style progressive challenges", "how": "Start from a standard problem and add one twist at a time."},
    ],
    "D6": [
        {"technique": "Error log", "how": "Record every mistake with its type (unit, sign, substitution, misread) and review weekly."},
        {"technique": "Step verification", "how": "Check units and order of magnitude after every line, not only at the end."},
        {"technique": "Estimation", "how": "Estimate the answer before calculating so a wrong result stands out."},
        {"technique": "Timed accuracy drills", "how": "Short sets of familiar problems under a realistic time limit, scored for accuracy first."},
    ],
}


def _why(dim: str, evidence: dict[str, Any]) -> str:
    d = evidence.get("dimensions", {}).get(dim, {})
    items = d.get("items", [])
    wrong = [i for i in items if i.get("credit", 1) < 1]
    reasons = sorted({i["reason"] for i in wrong if i.get("reason") and i["reason"] != "correct"})
    base = f"{DIMENSIONS[dim]} scored {d.get('score', '—')} with {d.get('confidence', 'limited')} evidence"
    if reasons:
        base += f"; the pattern included: {', '.join(reasons[:3])}"
    return base + "."


def recommend(primary: str | None, secondary: str | None, strengths: list[str], evidence: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if primary:
        for t in TECHNIQUES[primary][:3]:
            out.append({"dimension": primary, "priority": "primary", **t, "why": _why(primary, evidence)})
    if secondary:
        for t in TECHNIQUES[secondary][:2]:
            out.append({"dimension": secondary, "priority": "secondary", **t, "why": _why(secondary, evidence)})
    if not primary:
        # No clear weakness: keep momentum with retrieval + challenge, the two broadly useful habits.
        out.append({"dimension": "D2", "priority": "general", **TECHNIQUES["D2"][0],
                    "why": "No dimension showed consistent difficulty yet, so regular retrieval practice keeps what you know."})
        out.append({"dimension": "D5", "priority": "general", **TECHNIQUES["D5"][0],
                    "why": "With no clear weakness, multi-concept problems are the most useful next stretch."})
    for s in strengths[:2]:
        out.append({"dimension": s, "priority": "strength", "technique": f"Use your {DIMENSIONS[s].lower()}",
                    "how": "Lean on this when learning new chapters — it is a relative strength in this assessment.",
                    "why": _why(s, evidence)})
    return out
