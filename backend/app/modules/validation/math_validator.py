"""Deterministic mathematical validation (spec 6.5). An LLM-generated answer is never assumed correct.

Checks
* Safe SymPy evaluation of `answer_expression` / `option_expressions` (whitelisted names only,
  no attribute access, bounded length) — compared with the stated answer.
* MCQ logic: exactly one key for single-correct; ≥1 key for multi-correct; keys exist; no duplicate options;
  when options are quantitative, the key options and only the key options equal the computed answer.
* Units: stated unit parses (pint) and matches the declared physical quantity.
* Question/solution contradiction: the final-answer statement must contain the keyed answer.
* LaTeX hygiene: balanced $ and braces, no dangerous/unsupported commands, no replacement characters.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

import sympy
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application

from app.modules.personalization.schemas import GenQuestion

_ALLOWED_NAMES = {
    "pi": sympy.pi, "E": sympy.E, "e": sympy.E, "sqrt": sympy.sqrt, "sin": sympy.sin, "cos": sympy.cos,
    "tan": sympy.tan, "asin": sympy.asin, "acos": sympy.acos, "atan": sympy.atan, "log": sympy.log,
    "ln": sympy.log, "exp": sympy.exp, "Rational": sympy.Rational, "Abs": sympy.Abs, "abs": sympy.Abs,
    "integrate": sympy.integrate, "diff": sympy.diff, "Symbol": sympy.Symbol, "oo": sympy.oo,
    "x": sympy.Symbol("x"), "t": sympy.Symbol("t"), "factorial": sympy.factorial, "binomial": sympy.binomial,
    "sec": sympy.sec, "csc": sympy.csc, "cot": sympy.cot, "deg": sympy.pi / 180,
}
_SAFE_EXPR = re.compile(r"^[\w\s+\-*/^().,]+$")
_BAD_TOKENS = re.compile(r"__|\b(import|lambda|eval|exec|open|os|sys|subprocess|globals|locals|getattr)\b")

KIND_DIMENSIONS = {
    "length": "[length]", "displacement": "[length]", "time": "[time]", "mass": "[mass]",
    "velocity": "[length]/[time]", "speed": "[length]/[time]", "acceleration": "[length]/[time]**2",
    "force": "[mass]*[length]/[time]**2", "energy": "[mass]*[length]**2/[time]**2", "work": "[mass]*[length]**2/[time]**2",
    "power": "[mass]*[length]**2/[time]**3", "momentum": "[mass]*[length]/[time]",
    "angular_momentum": "[mass]*[length]**2/[time]", "torque": "[mass]*[length]**2/[time]**2",
    "moment_of_inertia": "[mass]*[length]**2", "angular_velocity": "1/[time]", "angular_acceleration": "1/[time]**2",
    "frequency": "1/[time]", "pressure": "[mass]/[length]/[time]**2", "angle": "", "amount": "[substance]",
    "concentration": "[substance]/[length]**3", "temperature": "[temperature]", "charge": "[current]*[time]",
}

_LATEX_FORBIDDEN = re.compile(r"\\(href|url|includegraphics|input|include|write|immediate|def|newcommand|renewcommand|catcode|html\w*)\b")


class UnsafeExpression(ValueError):
    pass


def safe_eval(expr: str) -> float:
    if not expr or len(expr) > 400 or not _SAFE_EXPR.match(expr) or _BAD_TOKENS.search(expr):
        raise UnsafeExpression(f"Rejected expression: {expr[:60]!r}")
    expr = expr.replace("^", "**")
    try:
        val = parse_expr(expr, local_dict=dict(_ALLOWED_NAMES), global_dict={"__builtins__": {}, **{
            k: getattr(sympy, k) for k in ("Integer", "Float", "Symbol", "Rational", "Mul", "Add", "Pow")}},
            transformations=standard_transformations + (implicit_multiplication_application,), evaluate=True)
        num = complex(sympy.N(val, 30))
    except Exception as exc:
        raise UnsafeExpression(f"Could not evaluate {expr[:60]!r}") from exc
    if abs(num.imag) > 1e-12 or not math.isfinite(num.real):
        raise UnsafeExpression("Expression is not a finite real number")
    return num.real


def close(a: float, b: float, rel: float = 2e-3, abs_tol: float = 1e-6) -> bool:
    return math.isclose(a, b, rel_tol=rel, abs_tol=abs_tol)


def latex_issues(text: str) -> list[str]:
    issues = []
    if "\ufffd" in text:
        issues.append("contains an unreadable character")
    stripped = text.replace(r"\$", "")
    if stripped.count("$") % 2:
        issues.append("unbalanced $ math delimiters")
    depth = 0
    for ch in re.sub(r"\\[{}]", "", text):
        depth += (ch == "{") - (ch == "}")
        if depth < 0:
            break
    if depth != 0:
        issues.append("unbalanced braces")
    if _LATEX_FORBIDDEN.search(text):
        issues.append("forbidden LaTeX command")
    return issues


def unit_ok(unit: str, kind: str) -> tuple[bool, str | None]:
    if not unit or not kind:
        return True, None
    expected = KIND_DIMENSIONS.get(kind.lower().replace(" ", "_"))
    if expected is None:
        return True, f"unknown quantity kind '{kind}' (unit not checked)"
    try:
        import pint

        ureg = _ureg()
        u = unit.replace("²", "**2").replace("³", "**3").replace("·", "*").replace("−", "-").replace("^", "**")
        dim = ureg.parse_expression(u).dimensionality
        if expected == "":
            ok = dim == ureg.parse_expression("radian").dimensionality
        else:
            ok = dim == ureg.get_dimensionality(expected)
        return ok, None if ok else f"unit '{unit}' does not match {kind}"
    except Exception:
        return False, f"unit '{unit}' could not be parsed"


def _ureg():
    import pint

    if not hasattr(_ureg, "r"):
        _ureg.r = pint.UnitRegistry()
    return _ureg.r


_NUM = re.compile(r"-?\d+(?:\.\d+)?(?:[eE]-?\d+)?")


@dataclass
class QuestionCheck:
    status: str  # verified_symbolic | needs_crosscheck | failed
    notes: list[str] = field(default_factory=list)


def check_question(q: GenQuestion) -> QuestionCheck:
    notes: list[str] = []
    fatal = False

    for txt in [q.question, q.final_answer_statement, *q.solution_steps, *(o.text for o in q.options)]:
        for issue in latex_issues(txt):
            notes.append(issue)
            fatal = True

    texts = [o.text.strip().lower() for o in q.options]
    if len(set(texts)) != len(texts):
        notes.append("duplicate options")
        fatal = True

    computed: float | None = None
    if q.answer_expression:
        try:
            computed = safe_eval(q.answer_expression)
        except UnsafeExpression as exc:
            notes.append(str(exc))
            fatal = True

    if q.question_type in ("mcq_single", "multi_correct") or (q.question_type == "multi_concept" and q.options):
        ids = {o.id for o in q.options}
        if len(q.options) != 4:
            notes.append("needs exactly four options")
            fatal = True
        if not q.correct_options or not set(q.correct_options) <= ids:
            notes.append("answer key refers to missing options")
            fatal = True
        if q.question_type == "mcq_single" and len(q.correct_options) != 1:
            notes.append("single-correct question must have exactly one key")
            fatal = True
        if q.option_expressions and computed is not None and len(q.option_expressions) == len(q.options):
            matches = set()
            for opt, ex in zip(q.options, q.option_expressions):
                if ex is None:
                    continue
                try:
                    if close(safe_eval(ex), computed):
                        matches.add(opt.id)
                except UnsafeExpression:
                    notes.append(f"option {opt.id} value could not be evaluated")
            if q.question_type == "mcq_single":
                if matches != set(q.correct_options):
                    notes.append(f"computed answer matches options {sorted(matches) or 'none'}, key says {q.correct_options}")
                    fatal = True
            elif not set(q.correct_options) & matches and matches:
                notes.append("computed value does not match any keyed option")
                fatal = True
        verified = (computed is not None and q.option_expressions and not fatal
                    and q.question_type == "mcq_single")
    else:
        # numerical value (or numeric multi-concept)
        if q.numeric_answer is None or not math.isfinite(q.numeric_answer):
            notes.append("numerical question has no numeric answer")
            fatal = True
        elif computed is None:
            notes.append("no expression to verify the numeric answer")
        elif not close(computed, q.numeric_answer):
            notes.append(f"stated answer {q.numeric_answer} ≠ computed {computed:.6g}")
            fatal = True
        if q.numeric_answer is not None and q.final_answer_statement:
            nums = [float(n) for n in _NUM.findall(q.final_answer_statement.replace(",", ""))]
            if nums and not any(close(n, q.numeric_answer, rel=5e-3, abs_tol=1e-3) for n in nums):
                notes.append("final answer statement contradicts the keyed answer")
                fatal = True
        verified = computed is not None and not fatal

    ok, unit_note = unit_ok(q.answer_unit, q.quantity_kind)
    if unit_note:
        notes.append(unit_note)
    if not ok:
        fatal = True

    if fatal:
        return QuestionCheck("failed", notes)
    return QuestionCheck("verified_symbolic" if verified else "needs_crosscheck", notes)


def check_worked_example(final_value: float | None, check_expression: str | None) -> list[str]:
    if final_value is None or not check_expression:
        return []
    try:
        v = safe_eval(check_expression)
    except UnsafeExpression as exc:
        return [str(exc)]
    return [] if close(v, final_value) else [f"worked example answer {final_value} ≠ computed {v:.6g}"]
