import pytest

from app.modules.personalization.schemas import GenQuestion
from app.modules.rendering.renderer import md
from app.modules.validation.grounding import SourceIndex
from app.modules.validation.math_validator import UnsafeExpression, check_question, latex_issues, safe_eval, unit_ok


def q(**kw):
    base = dict(question_type="numerical_value", exam_category="main", difficulty="easy", concept_tested="x",
                targets_dimension="D3", question="Find it.", solution_steps=["s"], final_answer_statement="")
    base.update(kw)
    return GenQuestion.model_validate(base)


def test_safe_eval_values():
    assert safe_eval("10*sin(pi/6)/2") == pytest.approx(2.5)
    assert safe_eval("(exp(2)+1)/4") == pytest.approx(2.0972640247326626)
    assert safe_eval("sqrt(4*10*3/3)") == pytest.approx(6.3245553)


@pytest.mark.parametrize("bad", ["__import__('os').system('ls')", "open('x')", "().__class__", "lambda: 1", "a" * 500,
                                 "exec('1')", "1;2", "x.y"])
def test_safe_eval_rejects_code(bad):
    with pytest.raises(UnsafeExpression):
        safe_eval(bad)


def test_numeric_verified_and_contradiction_caught():
    assert check_question(q(numeric_answer=2.5, answer_expression="10*sin(pi/6)/2", final_answer_statement="a = 2.5 m/s^2",
                            answer_unit="m/s^2", quantity_kind="acceleration")).status == "verified_symbolic"
    assert check_question(q(numeric_answer=3.0, answer_expression="10*sin(pi/6)/2")).status == "failed"
    assert check_question(q(numeric_answer=2.5, answer_expression="5/2", final_answer_statement="answer is 4")).status == "failed"


def test_unit_mismatch_fails():
    assert unit_ok("m/s^2", "acceleration")[0]
    assert not unit_ok("m/s", "acceleration")[0]
    assert unit_ok("kg*m^2", "moment_of_inertia")[0]
    assert check_question(q(numeric_answer=2.5, answer_expression="5/2", answer_unit="J", quantity_kind="velocity")).status == "failed"


def test_mcq_logic():
    opts = [{"id": i, "text": t} for i, t in zip("ABCD", ["1", "2", "3", "4"])]
    ok = q(question_type="mcq_single", options=opts, correct_options=["B"], answer_expression="1+1", option_expressions=["1", "2", "3", "4"])
    assert check_question(ok).status == "verified_symbolic"
    wrong_key = ok.model_copy(update={"correct_options": ["C"]})
    assert check_question(wrong_key).status == "failed"
    two_keys = ok.model_copy(update={"correct_options": ["B", "C"]})
    assert check_question(two_keys).status == "failed"
    dup = ok.model_copy(update={"options": [*ok.options[:3], ok.options[0].model_copy(update={"id": "D"})]})
    assert check_question(dup).status == "failed"
    conceptual = q(question_type="multi_correct", exam_category="advanced", options=opts, correct_options=["A", "C"])
    assert check_question(conceptual).status == "needs_crosscheck"


def test_latex_hygiene():
    assert latex_issues("Fine $x^2$ and $$\\frac{a}{b}$$") == []
    assert "unbalanced $ math delimiters" in latex_issues("bad $x^2")
    assert "unbalanced braces" in latex_issues("$\\frac{a}{b$")
    assert "forbidden LaTeX command" in latex_issues("$\\href{http://x}{y}$")
    assert "contains an unreadable character" in latex_issues("missing � symbol")


def test_markdown_renderer_escapes_html():
    out = str(md("Hello <script>alert(1)</script> <img src=x onerror=alert(1)> $a<b$ [link](javascript:alert(1))"))
    assert "<script" not in out and "<img" not in out and "javascript:" not in out.replace("[link](javascript:alert(1))", "")
    assert "<a " not in out
    assert "$a&lt;b$" in out


def test_grounding():
    idx = SourceIndex([{"page": 3, "text": "Angular momentum L = I omega is conserved when the net external torque is zero."}])
    assert idx.grounded("L = I omega is conserved when the net external torque is zero")
    assert not idx.grounded("Angular momentum is never conserved in any rotating frame whatsoever")
    assert idx.locate_page("conserved when the net external torque is zero") == 3
