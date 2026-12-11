# 3. Diagnostic engine, personalisation and the AI pipeline

## 3.1 Question bank (`question_bank.py`, version `v1`)

17 items = 16 scored + 1 study card, ordered so the memory probe works:

| Pos | Id | Dimension(s) | What it probes |
|---|---|---|---|
| 1 | c1 | D1 | Rolling race: solid vs hollow sphere (concept, no formula needed) |
| 2 | s1 | (D2 study) | Study card: three moment-of-inertia results |
| 3 | m1 | D2 ×0.6 | **Immediate** recall from the card |
| 4 | c2 | D1 | Skater pulls arms in — what happens to KE? |
| 5 | a1 | D3 | Worked example (cylinder) → modified (ring at 30°), numeric |
| 6 | p1 | D4 (+D1 0.3) | Pick the governing principle (bullet into pivoted rod) before calculating |
| 7 | c3 | D1 | Move –NO₂ para→meta: effect on phenol acidity and *why* |
| 8 | x1 | D6 | NaOH mass for 250 mL 0.2 M (unit/misread traps) |
| 9 | a2 | D3 | Worked by-parts example → ∫₀¹ x e²ˣ dx |
| 10 | v1 | D5 | Falling rod on frictionless floor — CM path |
| 11 | p2 | D4 | Choose the first step for a King's-property integral |
| 12 | m2 | D2 | Long-term recall: ∫ sec x dx |
| 13 | v2 | D5 | Multi-correct: slipping sphere (friction, angular momentum, 5v₀/7, energy) |
| 14 | x2 | D6 | Disc MOI with radius in cm (unit trap) |
| 15 | m3 | D2 | **Delayed** recall (plate) — 12 items after the card |
| 16 | v3 | D5 | ∫₀^π x sin x/(1+cos²x) dx (property + substitution) |
| 17 | m4 | D2 | **Delayed** recall (hollow cylinder) |

Every wrong option / wrong numeric value maps to an error category (`conceptual, strategy, application, recall, calculation, unit, misread`). Keys are recomputed in `tests/test_diagnostic.py` (SymPy; mpmath for v3).

## 3.2 Scoring (`scoring.py`, version `s1.0`) — deterministic, no LLM

1. **Grade** each response server-side; classify the error.
2. **Evidence items** per dimension: item's own weights, plus routing —
   calculation/unit/misread → D6 (and only 0.5 credit lost on the item's own dimension, since the method may be right);
   recall error elsewhere → D2 (0.5); strategy error → D4 (0.5); conceptual error inside D3/D5 → D1 (0.4);
   correct computation → small positive D6 evidence (0.3).
3. **Modifiers** (never reward speed): correct but confidence ≤ 2 → ×0.85; MCQ answered in < min(4 s, 15 % of suggested) → ×0.85 (possible guess); D6 items > 2.5× suggested time → ×0.9. Confident wrong answers are flagged as possible misconceptions.
4. **Score** = 100 × (Σw·credit + 1·0.5)/(Σw + 1) — shrinkage toward 50 so thin evidence can't produce extremes.
5. **Focus areas** require score < 60 **and** deficit Σw(1−credit) ≥ 1.5 **and** non-low evidence. A single wrong answer can never create a focus area (tested exhaustively for every item).
6. **Assessment confidence** is `low` if coverage < 75 % or any dimension has low evidence; otherwise `moderate`. A first ~16-item assessment is never reported as `high`.
7. Output keeps all six scores (mixed difficulties preserved), primary/secondary focus, strengths (≥ 75), observations (immediate-vs-delayed recall drop, repeated confident errors) and the full evidence trail shown on the profile page.

> Not yet validated with real students (spec 4.3). Thresholds are starting points to be calibrated in the pilot.

## 3.3 Recommendations
`recommendations/engine.py` maps focus dimensions to the techniques listed in the spec with a generated "why" built from the actual evidence.

## 3.4 Teaching plan (`personalization/plan.py`) — what makes documents differ

Input: six scores, focus areas, exam target, preferences. Output: section emphasis weights for the 14 required sections, reading **sequence**, **style directives**, **counts** (flashcards, worked examples, recall prompts, comparisons, mistakes), **practice mix** (16 questions across Main MCQ / Main numerical / Advanced multi-correct / Advanced multi-concept), **dimension targeting** and a **difficulty curve**.
Example: Memory-focus → formulas and active recall come second, ~24 flashcards; Concept-focus → explanations and visuals first, comparison tables, depth "deep". `tests/test_diagnostic.py::test_memory_and_concept_students_get_different_documents` asserts the plans differ in sequence, emphasis, counts and style, not only wording.

## 3.5 Pipeline stages (worker: `jobs/pipeline.py`)

| Stage (shown to student) | Implementation |
|---|---|
| Upload received | Validated, stored privately, job created |
| Extracting content | Isolated subprocess: per-page text, math lines, tables, figure crops; OCR fallback (PaddleOCR, optional install) |
| Understanding chapter structure | LLM → `ChapterStructure`; untrusted text in a random boundary; every "source" item must quote the PDF and is grounding-checked; page numbers re-located |
| Applying learning profile | Exact profile version pinned on the document; deterministic plan |
| Generating personalised explanations | LLM → `TeachingContent` following the plan |
| Creating practice questions | LLM → `QuestionSet`; SymPy/Pint/MCQ checks; independent re-solve; failures dropped; one top-up round |
| Validating mathematical content | Worked-example answers recomputed; false "from source" claims corrected; LaTeX hygiene; topic coverage |
| Rendering final PDF | Jinja template (sequence + emphasis), KaTeX, provenance badges, original figures, offline Chromium |
| Ready to download | Stored privately; audit log; history entry |

Failures record `{stage, code, message}` only — no document text or stack traces — and can be retried.

## 3.6 PDF structure and provenance
All 14 sections from spec 6.2 exist; order and emphasis follow the plan. Badges: **From your PDF · p. N** (grounded extraction), **AI explanation**, **AI example**, **AI-generated practice (not a previous-year paper)**. Solutions show whether each key was *verified by calculation* or *independently re-solved*.
