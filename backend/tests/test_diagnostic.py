import math

import sympy as sp

from app.modules.diagnostic.question_bank import QUESTIONS, QUESTIONS_BY_ID, public_view
from app.modules.diagnostic.scoring import RawResponse, grade, score
from app.modules.personalization.plan import build_plan


# ---------------------------------------------------------------- question bank integrity

def test_bank_shape():
    scored = [q for q in QUESTIONS if q["type"] != "study"]
    assert 14 <= len(scored) <= 17
    dims = {d for q in scored for d in q["weights"]}
    assert dims == {"D1", "D2", "D3", "D4", "D5", "D6"}
    positions = [q["position"] for q in QUESTIONS]
    assert sorted(positions) == list(range(1, len(QUESTIONS) + 1))
    # Memory probe ordering: study → immediate → ≥8 intervening items → delayed.
    pos = {q["id"]: q["position"] for q in QUESTIONS}
    assert pos["s1"] < pos["m1"] < pos["m3"] and pos["m3"] - pos["m1"] >= 8


def test_every_wrong_option_is_classified():
    for q in QUESTIONS:
        if q["type"] in ("single", "multi"):
            ids = {o["id"] for o in q["options"]}
            assert set(q["answer"]["correct"]) <= ids
            wrong = ids - set(q["answer"]["correct"])
            assert wrong <= set(q["answer"]["errors"]), q["id"]


def test_public_view_hides_answers():
    for q in QUESTIONS:
        pv = public_view(q)
        assert "answer" not in pv and "weights" not in pv and "worked" not in pv


def test_numeric_keys_recomputed():
    x = sp.Symbol("x")
    assert math.isclose(10 * math.sin(math.pi / 6) / 2, QUESTIONS_BY_ID["a1"]["answer"]["value"])
    assert math.isclose(0.2 * 0.250 * 40, QUESTIONS_BY_ID["x1"]["answer"]["value"])
    assert math.isclose(0.5 * 2 * 0.1 ** 2, QUESTIONS_BY_ID["x2"]["answer"]["value"])
    assert sp.simplify(sp.integrate(x * sp.exp(2 * x), (x, 0, 1)) - (sp.E ** 2 + 1) / 4) == 0          # a2
    import mpmath  # v3: SymPy has no closed form here, so check numerically to 30 digits
    mpmath.mp.dps = 30
    assert abs(mpmath.quad(lambda t: t * mpmath.sin(t) / (1 + mpmath.cos(t) ** 2), [0, mpmath.pi]) - mpmath.pi ** 2 / 4) < 1e-20
    assert sp.simplify(sp.diff(sp.log(sp.sec(x) + sp.tan(x)), x) - sp.sec(x)) == 0                   # m2
    v0, v = sp.symbols("v0 v", positive=True)                                                          # v2 option c
    assert sp.solve(sp.Eq(v0, v + sp.Rational(2, 5) * v), v)[0] == sp.Rational(5, 7) * v0


# ---------------------------------------------------------------- scoring

def _correct(qid, secs=None, conf=4):
    q = QUESTIONS_BY_ID[qid]
    secs = secs or q["meta"]["expected_time_s"] * 0.6
    if q["type"] == "study":
        ans = {"acknowledged": True}
    elif q["type"] == "numeric":
        ans = {"value": q["answer"]["value"]}
    else:
        ans = {"selected": list(q["answer"]["correct"])}
    return RawResponse(qid, ans, int(secs * 1000), None if q["type"] == "study" else conf)


def _wrong(qid, category=None, conf=3):
    q = QUESTIONS_BY_ID[qid]
    secs = q["meta"]["expected_time_s"] * 0.6
    if q["type"] == "numeric":
        errs = q["answer"]["errors"]
        e = next(e for e in errs if category is None or e["category"] == category)
        return RawResponse(qid, {"value": e["value"]}, int(secs * 1000), conf)
    errs = q["answer"]["errors"]
    pick = next(o for o, c in errs.items() if category is None or c == category)
    return RawResponse(qid, {"selected": [pick]}, int(secs * 1000), conf)


ALL = [q["id"] for q in QUESTIONS]


def test_perfect_run_has_no_focus_and_strengths():
    r = score([_correct(q) for q in ALL])
    assert r.primary_focus is None
    assert len(r.strengths) >= 4
    assert all(v > 70 for v in r.dimension_scores.values())
    assert r.assessment_confidence == "moderate"  # a short first assessment is never "high"


def test_single_wrong_answer_never_produces_a_diagnosis():
    for qid in [q for q in ALL if q != "s1"]:
        raws = [_wrong(q) if q == qid else _correct(q) for q in ALL]
        r = score(raws)
        assert r.primary_focus is None, f"one wrong answer on {qid} produced focus {r.primary_focus}"


def test_memory_difficulty_detected():
    raws = [_wrong(q, "recall") if q in ("m2", "m3", "m4") else _correct(q) for q in ALL]
    r = score(raws)
    assert r.primary_focus == "D2"
    assert any("dropped" in o for o in r.observations)


def test_calculation_errors_route_to_accuracy_not_application():
    raws = []
    for q in ALL:
        if q == "a1":
            raws.append(_wrong(q, "calculation"))
        elif q == "a2":
            raws.append(_wrong(q, "calculation"))
        elif q in ("x1", "x2"):
            raws.append(_wrong(q, "unit"))
        elif q == "v3":
            raws.append(_wrong(q, "calculation"))
        else:
            raws.append(_correct(q))
    r = score(raws)
    assert r.primary_focus == "D6"
    assert r.dimension_scores["D3"] > r.dimension_scores["D6"]


def test_mixed_profile_keeps_all_six_scores():
    raws = [_wrong(q) if q in ("a1", "a2", "p1", "p2", "x1", "x2") else _correct(q) for q in ALL]
    r = score(raws)
    assert set(r.dimension_scores) == {"D1", "D2", "D3", "D4", "D5", "D6"}
    assert r.primary_focus and r.secondary_focus and r.primary_focus != r.secondary_focus


def test_speed_is_not_rewarded():
    normal = score([_correct(q) for q in ALL])
    slow = score([_correct(q, secs=QUESTIONS_BY_ID[q]["meta"]["expected_time_s"] * 2) for q in ALL])
    for d in ("D1", "D2", "D3", "D4", "D5"):
        assert slow.dimension_scores[d] == normal.dimension_scores[d]


def test_insufficient_evidence_is_low_confidence():
    r = score([_correct(q) for q in ("c1", "c2", "a1", "x1")])
    assert r.assessment_confidence == "low"
    assert r.primary_focus is None


def test_multi_correct_partial_credit():
    g = grade(RawResponse("v2", {"selected": ["a", "c"]}, 60000, 3))
    assert 0 < g.correctness < 1
    g = grade(RawResponse("v2", {"selected": ["a", "d"]}, 60000, 3))
    assert g.correctness == 0 and g.error_category == "conceptual"


def test_unknown_options_are_ignored():
    g = grade(RawResponse("c1", {"selected": ["<script>"]}, 1000, 3))
    assert g.correctness is None


# ---------------------------------------------------------------- personalisation plan

def test_memory_and_concept_students_get_different_documents():
    mem = build_plan({"D1": 80, "D2": 30, "D3": 70, "D4": 70, "D5": 65, "D6": 70}, "D2", None, "both")
    con = build_plan({"D1": 30, "D2": 80, "D3": 70, "D4": 70, "D5": 65, "D6": 70}, "D1", None, "both")
    assert mem["sequence"][1] == "formulas" and con["sequence"][1] == "explanations"
    assert mem["emphasis"]["active_recall"] > 1.5 * con["emphasis"]["active_recall"]
    assert con["emphasis"]["explanations"] > 1.5 * mem["emphasis"]["explanations"]
    assert mem["counts"]["flashcards"] > con["counts"]["flashcards"]
    assert set(mem["style_directives"]).isdisjoint(con["style_directives"])


def test_exam_target_changes_practice_mix():
    scores = {d: 60 for d in ("D1", "D2", "D3", "D4", "D5", "D6")}
    main = build_plan(scores, None, None, "main")["practice_mix"]
    adv = build_plan(scores, None, None, "advanced")["practice_mix"]
    assert adv["advanced_multi_correct"] + adv["advanced_multi_concept"] > main["advanced_multi_correct"] + main["advanced_multi_concept"]
    assert sum(main.values()) == sum(adv.values()) == 16
