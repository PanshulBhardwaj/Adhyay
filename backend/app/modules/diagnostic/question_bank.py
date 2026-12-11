"""Diagnostic question bank v1.

Design notes
------------
* 17 items: 16 scored + 1 study card (the memory probe's "present information" step).
* Every item maps to one or more of six dimensions with explicit weights.
* Wrong options / wrong numeric values are mapped to an *error category*, so the scorer can tell a
  conceptual mistake from a calculation, unit or misreading mistake (spec 4.1).
* Memory probe: study card at position 2, immediate recall at 3, delayed recall at 15 and 17 with
  12+ intervening tasks in between (spec D2).
* Answer data never leaves the server; `public_view()` strips it.

Every answer below was worked by hand; see the `worked` field. Content reviewers should re-check
any edit with `pytest tests/test_question_bank.py`, which recomputes the numeric/symbolic keys.

This bank has NOT been validated with real students yet (spec 4.3). Do not describe its output
as a validated diagnosis.
"""
from __future__ import annotations

from typing import Any

BANK_VERSION = "v1"

DIMENSIONS: dict[str, str] = {
    "D1": "Conceptual Understanding",
    "D2": "Memory and Retention",
    "D3": "Application",
    "D4": "Problem-Solving and Approach Selection",
    "D5": "Advanced Reasoning",
    "D6": "Accuracy and Execution",
}

ERROR_CATEGORIES = ("conceptual", "strategy", "application", "recall", "calculation", "unit", "misread", "unclassified")

STUDY_CARD = r"""
**Remember these three results. You will be asked about them later in the assessment.**

1. Uniform **solid cone** (mass $M$, base radius $R$) about its own axis: $I = \tfrac{3}{10}MR^2$
2. Thin **rectangular plate** (sides $a$, $b$) about the axis through its centre, perpendicular to the plate: $I = \tfrac{M(a^2+b^2)}{12}$
3. Thick **hollow cylinder** (inner radius $R_1$, outer radius $R_2$) about its own axis: $I = \tfrac{M(R_1^2+R_2^2)}{2}$
""".strip()


def _opt(oid: str, text: str) -> dict[str, str]:
    return {"id": oid, "text": text}


QUESTIONS: list[dict[str, Any]] = [
    {
        "id": "c1", "position": 1, "type": "single", "difficulty": "medium", "subject": "physics",
        "weights": {"D1": 1.0},
        "prompt": "A solid sphere and a hollow sphere have the same mass and radius. Both are released from rest "
                  "at the same height on the same incline and roll without slipping. Which reaches the bottom first?",
        "options": [_opt("a", "The solid sphere"), _opt("b", "The hollow sphere"),
                    _opt("c", "Both reach together"), _opt("d", "It depends on the mass")],
        "answer": {"correct": ["a"], "errors": {"b": "conceptual", "c": "conceptual", "d": "conceptual"}},
        "meta": {"expected_time_s": 45, "ask_confidence": True, "has_computation": False},
        "worked": "a = g sinθ/(1 + I/MR²). Solid: I/MR² = 2/5 → larger a. Hollow: 2/3. Mass cancels.",
    },
    {
        "id": "s1", "position": 2, "type": "study", "difficulty": "easy", "subject": "physics",
        "weights": {}, "prompt": STUDY_CARD, "options": [],
        "answer": {}, "meta": {"expected_time_s": 60, "ask_confidence": False, "recall_phase": "study"},
        "worked": "Study card — not scored.",
    },
    {
        "id": "m1", "position": 3, "type": "single", "difficulty": "easy", "subject": "physics",
        "weights": {"D2": 0.6},
        "prompt": "Without scrolling back: what is the moment of inertia of a uniform solid cone (mass $M$, base radius $R$) about its axis?",
        "options": [_opt("a", r"$\tfrac{3}{10}MR^2$"), _opt("b", r"$\tfrac{3}{5}MR^2$"),
                    _opt("c", r"$\tfrac{1}{2}MR^2$"), _opt("d", r"$\tfrac{2}{5}MR^2$")],
        "answer": {"correct": ["a"], "errors": {"b": "recall", "c": "recall", "d": "recall"}},
        "meta": {"expected_time_s": 20, "ask_confidence": True, "recall_phase": "immediate"},
        "worked": "From the study card.",
    },
    {
        "id": "c2", "position": 4, "type": "single", "difficulty": "medium", "subject": "physics",
        "weights": {"D1": 1.0},
        "prompt": "A figure skater spinning on frictionless ice pulls her arms in. No external torque acts. "
                  "What happens to her rotational kinetic energy?",
        "options": [_opt("a", "It increases"), _opt("b", "It decreases"),
                    _opt("c", "It stays the same, because angular momentum is conserved"), _opt("d", "It becomes zero")],
        "answer": {"correct": ["a"], "errors": {"b": "conceptual", "c": "conceptual", "d": "conceptual"}},
        "meta": {"expected_time_s": 45, "ask_confidence": True, "has_computation": False},
        "worked": "L = Iω constant, KE = L²/2I; I decreases so KE increases (she does work pulling in).",
    },
    {
        "id": "a1", "position": 5, "type": "numeric", "difficulty": "medium", "subject": "physics",
        "weights": {"D3": 1.0},
        "prompt": "**Worked example.** A solid cylinder ($I = \\tfrac12 MR^2$) rolls without slipping down an incline of angle "
                  "$\\theta$. Using $a = \\dfrac{g\\sin\\theta}{1 + I/(MR^2)}$ gives $a = \\tfrac23 g\\sin\\theta$.\n\n"
                  "**Your turn.** A thin ring ($I = MR^2$) rolls without slipping down an incline of $30^\\circ$. "
                  "Take $g = 10\\ \\text{m s}^{-2}$. Find its acceleration in $\\text{m s}^{-2}$.",
        "options": [], "unit": "m/s²",
        "answer": {"value": 2.5, "tolerance": 0.02,
                   "errors": [{"value": 3.333, "tolerance": 0.02, "category": "application"},
                              {"value": 5.0, "tolerance": 0.02, "category": "conceptual"},
                              {"value": 1.25, "tolerance": 0.02, "category": "calculation"},
                              {"value": 4.33, "tolerance": 0.02, "category": "calculation"}]},
        "meta": {"expected_time_s": 90, "ask_confidence": True, "has_computation": True},
        "worked": "I/MR² = 1 → a = g sin30°/2 = 10 × 0.5 / 2 = 2.5. (3.33 = cylinder result reused; 5 = rotation ignored; 4.33 = cos used.)",
    },
    {
        "id": "p1", "position": 6, "type": "single", "difficulty": "medium", "subject": "physics",
        "weights": {"D4": 1.0, "D1": 0.3},
        "prompt": "A bullet is fired horizontally into the lower end of a uniform rod that hangs vertically from a frictionless "
                  "pivot at its upper end, and stays embedded. **Before calculating anything:** which principle gives the "
                  "angular velocity of the rod just after impact?",
        "options": [_opt("a", "Conservation of linear momentum of bullet + rod"),
                    _opt("b", "Conservation of angular momentum about the pivot"),
                    _opt("c", "Conservation of mechanical energy"),
                    _opt("d", "Work–energy theorem applied to the bullet alone")],
        "answer": {"correct": ["b"], "errors": {"a": "strategy", "c": "strategy", "d": "strategy"}},
        "meta": {"expected_time_s": 45, "ask_confidence": True, "has_computation": False},
        "worked": "The pivot exerts an impulsive force (linear momentum not conserved) but no torque about itself; "
                  "the collision is perfectly inelastic (energy not conserved).",
    },
    {
        "id": "c3", "position": 7, "type": "single", "difficulty": "medium", "subject": "chemistry",
        "weights": {"D1": 1.0},
        "prompt": "In 4-nitrophenol the –NO$_2$ group is *para* to –OH. If it is moved to the *meta* position (3-nitrophenol), "
                  "what happens to the acidity, and why?",
        "options": [_opt("a", "Acidity increases, because the –I effect is stronger at the meta position"),
                    _opt("b", "Acidity decreases, because from meta the –NO$_2$ group cannot delocalise the phenoxide charge by resonance"),
                    _opt("c", "Acidity is unchanged, because the same group is present"),
                    _opt("d", "The compound becomes basic")],
        "answer": {"correct": ["b"], "errors": {"a": "conceptual", "c": "conceptual", "d": "conceptual"}},
        "meta": {"expected_time_s": 60, "ask_confidence": True, "has_computation": False},
        "worked": "pKa ≈ 7.2 (para) vs ≈ 8.4 (meta). Para allows –R delocalisation onto NO₂; meta has only –I.",
    },
    {
        "id": "x1", "position": 8, "type": "numeric", "difficulty": "easy", "subject": "chemistry",
        "weights": {"D6": 1.0},
        "prompt": "What mass of NaOH (molar mass $40\\ \\text{g mol}^{-1}$) is needed to prepare $250\\ \\text{mL}$ of a "
                  "$0.2\\ \\text{M}$ solution? Give the answer in grams.",
        "options": [], "unit": "g",
        "answer": {"value": 2.0, "tolerance": 0.01,
                   "errors": [{"value": 2000.0, "tolerance": 1.0, "category": "unit"},
                              {"value": 0.05, "tolerance": 0.001, "category": "misread"},
                              {"value": 8.0, "tolerance": 0.01, "category": "misread"},
                              {"value": 20.0, "tolerance": 0.01, "category": "calculation"}]},
        "meta": {"expected_time_s": 45, "ask_confidence": True, "has_computation": True},
        "worked": "n = 0.2 × 0.250 = 0.05 mol; m = 0.05 × 40 = 2.0 g.",
    },
    {
        "id": "a2", "position": 9, "type": "single", "difficulty": "medium", "subject": "mathematics",
        "weights": {"D3": 1.0},
        "prompt": "**Worked example.** By parts, $\\int x e^{x}\\,dx = (x-1)e^{x} + C$.\n\n"
                  "**Your turn.** Evaluate $\\displaystyle\\int_0^1 x e^{2x}\\,dx$.",
        "options": [_opt("a", r"$\dfrac{e^2+1}{4}$"), _opt("b", r"$\dfrac{e^2-1}{4}$"),
                    _opt("c", r"$\dfrac{e^2}{2}$"), _opt("d", r"$\dfrac{e^2+1}{2}$")],
        "answer": {"correct": ["a"], "errors": {"b": "calculation", "c": "application", "d": "calculation"}},
        "meta": {"expected_time_s": 90, "ask_confidence": True, "has_computation": True},
        "worked": "[x e^{2x}/2]₀¹ − ∫₀¹ e^{2x}/2 dx = e²/2 − (e²−1)/4 = (e²+1)/4.",
    },
    {
        "id": "v1", "position": 10, "type": "single", "difficulty": "hard", "subject": "physics",
        "weights": {"D5": 1.0},
        "prompt": "A uniform rod stands vertically on a perfectly frictionless horizontal floor and is given a tiny push so "
                  "that it falls. What path does its centre of mass follow while the lower end stays on the floor?",
        "options": [_opt("a", "A vertical straight line"), _opt("b", "A parabola"),
                    _opt("c", "An arc of a circle centred on the lower end"), _opt("d", "A horizontal straight line")],
        "answer": {"correct": ["a"], "errors": {"b": "conceptual", "c": "conceptual", "d": "conceptual"}},
        "meta": {"expected_time_s": 75, "ask_confidence": True, "has_computation": False},
        "worked": "Only vertical forces (gravity, normal) act → no horizontal acceleration of the CM.",
    },
    {
        "id": "p2", "position": 11, "type": "single", "difficulty": "medium", "subject": "mathematics",
        "weights": {"D4": 1.0},
        "prompt": "You need $\\displaystyle\\int_0^{\\pi/2} \\frac{\\sin^n x}{\\sin^n x + \\cos^n x}\\,dx$. "
                  "**Which first step makes this tractable?**",
        "options": [_opt("a", r"Substitute $t = \tan x$"),
                    _opt("b", r"Use $\int_0^a f(x)\,dx = \int_0^a f(a-x)\,dx$ and add the two forms"),
                    _opt("c", "Integrate by parts"), _opt("d", "Expand using the binomial theorem")],
        "answer": {"correct": ["b"], "errors": {"a": "strategy", "c": "strategy", "d": "strategy"}},
        "meta": {"expected_time_s": 45, "ask_confidence": True, "has_computation": False},
        "worked": "2I = ∫₀^{π/2} 1 dx → I = π/4.",
    },
    {
        "id": "m2", "position": 12, "type": "single", "difficulty": "easy", "subject": "mathematics",
        "weights": {"D2": 1.0},
        "prompt": r"Recall the standard result: $\int \sec x\,dx = \;?$",
        "options": [_opt("a", r"$\ln|\cos x| + C$"), _opt("b", r"$\tan x + C$"),
                    _opt("c", r"$\sec x\tan x + C$"), _opt("d", r"$\ln|\sec x + \tan x| + C$")],
        "answer": {"correct": ["d"], "errors": {"a": "recall", "b": "recall", "c": "recall"}},
        "meta": {"expected_time_s": 20, "ask_confidence": True, "recall_phase": "long_term"},
        "worked": "Standard integral.",
    },
    {
        "id": "v2", "position": 13, "type": "multi", "difficulty": "hard", "subject": "physics",
        "weights": {"D5": 1.0},
        "prompt": "A solid sphere (mass $m$, radius $R$) is placed on a rough horizontal floor with velocity $v_0$ and **no** "
                  "initial rotation. **Select all correct statements.**",
        "options": [_opt("a", "Kinetic friction acts opposite to the velocity until pure rolling begins"),
                    _opt("b", "Angular momentum about any fixed point on the floor (in the plane of motion) is conserved"),
                    _opt("c", r"The final speed is $\tfrac{5}{7}v_0$"),
                    _opt("d", "Total kinetic energy is conserved")],
        "answer": {"correct": ["a", "b", "c"], "errors": {"d": "conceptual"}, "missed_error": "strategy"},
        "meta": {"expected_time_s": 120, "ask_confidence": True, "has_computation": True},
        "worked": "Friction and N pass through the floor line; mg·d = N·d → zero net torque. "
                  "m v₀ R = m v R + (2/5) m R² (v/R) → v = 5v₀/7. KE is lost to friction while slipping.",
    },
    {
        "id": "x2", "position": 14, "type": "numeric", "difficulty": "easy", "subject": "physics",
        "weights": {"D6": 1.0},
        "prompt": "A uniform disc has mass $2\\ \\text{kg}$ and radius $10\\ \\text{cm}$. Find its moment of inertia about its "
                  "own axis in $\\text{kg m}^2$.",
        "options": [], "unit": "kg·m²",
        "answer": {"value": 0.01, "tolerance": 0.0002,
                   "errors": [{"value": 100.0, "tolerance": 0.5, "category": "unit"},
                              {"value": 0.02, "tolerance": 0.0002, "category": "recall"},
                              {"value": 0.1, "tolerance": 0.001, "category": "calculation"},
                              {"value": 10.0, "tolerance": 0.05, "category": "calculation"}]},
        "meta": {"expected_time_s": 40, "ask_confidence": True, "has_computation": True},
        "worked": "I = ½ × 2 × (0.10)² = 0.01. (100 = radius left in cm; 0.02 = MR² used.)",
    },
    {
        "id": "m3", "position": 15, "type": "single", "difficulty": "easy", "subject": "physics",
        "weights": {"D2": 1.0},
        "prompt": "From the study card earlier: the moment of inertia of a thin rectangular plate (sides $a$, $b$) about the "
                  "axis through its centre perpendicular to the plate is…",
        "options": [_opt("a", r"$\tfrac{M(a^2+b^2)}{3}$"), _opt("b", r"$\tfrac{Ma^2}{12}$"),
                    _opt("c", r"$\tfrac{M(a^2+b^2)}{12}$"), _opt("d", r"$\tfrac{M(a^2+b^2)}{6}$")],
        "answer": {"correct": ["c"], "errors": {"a": "recall", "b": "recall", "d": "recall"}},
        "meta": {"expected_time_s": 20, "ask_confidence": True, "recall_phase": "delayed"},
        "worked": "From the study card (perpendicular-axis theorem on Ma²/12 + Mb²/12).",
    },
    {
        "id": "v3", "position": 16, "type": "single", "difficulty": "hard", "subject": "mathematics",
        "weights": {"D5": 1.0},
        "prompt": r"Evaluate $\displaystyle\int_0^{\pi} \frac{x\sin x}{1+\cos^2 x}\,dx$.",
        "options": [_opt("a", r"$\dfrac{\pi^2}{4}$"), _opt("b", r"$\dfrac{\pi^2}{2}$"),
                    _opt("c", r"$\dfrac{\pi}{2}$"), _opt("d", r"$\dfrac{\pi^2}{8}$")],
        "answer": {"correct": ["a"], "errors": {"b": "calculation", "c": "strategy", "d": "calculation"}},
        "meta": {"expected_time_s": 150, "ask_confidence": True, "has_computation": True},
        "worked": "x→π−x gives I = (π/2)∫₀^π sin x/(1+cos²x) dx = (π/2)[−arctan(cos x)]₀^π = (π/2)(π/2) = π²/4.",
    },
    {
        "id": "m4", "position": 17, "type": "single", "difficulty": "easy", "subject": "physics",
        "weights": {"D2": 1.0},
        "prompt": "From the study card earlier: the moment of inertia of a thick hollow cylinder (radii $R_1 < R_2$) about its own axis is…",
        "options": [_opt("a", r"$\tfrac{M(R_2^2-R_1^2)}{2}$"), _opt("b", r"$\tfrac{M(R_1^2+R_2^2)}{2}$"),
                    _opt("c", r"$\tfrac{M(R_1^2+R_2^2)}{4}$"), _opt("d", r"$MR_2^2$")],
        "answer": {"correct": ["b"], "errors": {"a": "recall", "c": "recall", "d": "recall"}},
        "meta": {"expected_time_s": 20, "ask_confidence": True, "recall_phase": "delayed"},
        "worked": "From the study card.",
    },
]

QUESTIONS_BY_ID = {q["id"]: q for q in QUESTIONS}


def primary_dimension(q: dict[str, Any]) -> str:
    if not q["weights"]:
        return "D2"  # study card belongs to the memory probe
    return max(q["weights"].items(), key=lambda kv: kv[1])[0]


def public_view(q: dict[str, Any]) -> dict[str, Any]:
    """What the client is allowed to see. No answers, no error maps, no dimension weights
    (showing dimensions would let students game the profile)."""
    return {
        "id": q["id"], "position": q["position"], "type": q["type"], "prompt": q["prompt"],
        "options": q["options"], "unit": q.get("unit"), "subject": q["subject"],
        "ask_confidence": q["meta"].get("ask_confidence", False),
        "suggested_time_s": q["meta"]["expected_time_s"],
    }
