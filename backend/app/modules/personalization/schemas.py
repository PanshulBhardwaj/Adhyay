"""Pydantic schemas for every LLM boundary. The model's output is only ever accepted through these."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

Short = Field(max_length=300)
Long = Field(max_length=4000)


# ---------- Stage C: structuring ----------

class Topic(BaseModel):
    title: str = Short
    pages: list[int] = Field(default_factory=list, max_length=60)
    subtopics: list[str] = Field(default_factory=list, max_length=30)


class SourceDefinition(BaseModel):
    term: str = Short
    statement: str = Long
    page: int | None = None
    source_excerpt: str = Field(max_length=600, description="Verbatim span copied from the document")


class SourceFormula(BaseModel):
    name: str = Short
    latex: str = Field(max_length=600, description="LaTeX without surrounding $ delimiters")
    meaning: str = Long
    conditions: str = Field(default="", max_length=600)
    units: str = Field(default="", max_length=200)
    page: int | None = None
    source_excerpt: str = Field(max_length=600)


class SourceDerivation(BaseModel):
    title: str = Short
    page: int | None = None
    outline: list[str] = Field(default_factory=list, max_length=20)
    source_excerpt: str = Field(max_length=600)


class SourceExample(BaseModel):
    title: str = Short
    page: int | None = None
    problem: str = Long
    solution_outline: str | None = Field(default=None, max_length=4000)
    source_excerpt: str = Field(max_length=600)


class SourceExercise(BaseModel):
    page: int | None = None
    text: str = Long
    source_excerpt: str = Field(max_length=600)


class ConceptLink(BaseModel):
    from_concept: str = Short
    to_concept: str = Short
    relation: str = Short


class ChapterStructure(BaseModel):
    chapter_title: str = Short
    topics: list[Topic] = Field(default_factory=list, max_length=40)
    definitions: list[SourceDefinition] = Field(default_factory=list, max_length=80)
    formulas: list[SourceFormula] = Field(default_factory=list, max_length=80)
    derivations: list[SourceDerivation] = Field(default_factory=list, max_length=30)
    examples: list[SourceExample] = Field(default_factory=list, max_length=40)
    exercises: list[SourceExercise] = Field(default_factory=list, max_length=60)
    concept_links: list[ConceptLink] = Field(default_factory=list, max_length=60)
    units_notation: list[str] = Field(default_factory=list, max_length=40)


# ---------- Stage E: personalised teaching content ----------

class Explanation(BaseModel):
    topic: str = Short
    body: str = Field(max_length=6000, description="Markdown; math in $...$ or $$...$$")
    analogy: str | None = Field(default=None, max_length=1200)
    check_question: str | None = Field(default=None, max_length=600)


class Comparison(BaseModel):
    title: str = Short
    columns: list[str] = Field(min_length=2, max_length=4)
    rows: list[list[str]] = Field(max_length=16)


class StepFlow(BaseModel):
    title: str = Short
    steps: list[str] = Field(min_length=2, max_length=10)


class WorkedExample(BaseModel):
    title: str = Short
    based_on_source_page: int | None = None
    is_from_source: bool = Field(description="True only if the problem itself is taken from the document")
    problem: str = Long
    steps: list[str] = Field(min_length=1, max_length=14)
    final_answer: str = Field(max_length=300)
    final_value: float | None = None
    check_expression: str | None = Field(default=None, max_length=300,
                                         description="SymPy expression that evaluates to final_value, using numbers only")


class Mistake(BaseModel):
    mistake: str = Field(max_length=500)
    why_wrong: str = Field(max_length=800)
    fix: str = Field(max_length=500)


class Flashcard(BaseModel):
    front: str = Field(max_length=300)
    back: str = Field(max_length=600)


class RevisionBlock(BaseModel):
    heading: str = Short
    points: list[str] = Field(max_length=12)


class TeachingContent(BaseModel):
    overview: str = Field(max_length=2500)
    explanations: list[Explanation] = Field(max_length=20)
    comparisons: list[Comparison] = Field(default_factory=list, max_length=6)
    step_flows: list[StepFlow] = Field(default_factory=list, max_length=8)
    worked_examples: list[WorkedExample] = Field(default_factory=list, max_length=12)
    common_mistakes: list[Mistake] = Field(default_factory=list, max_length=15)
    flashcards: list[Flashcard] = Field(default_factory=list, max_length=40)
    memory_associations: list[str] = Field(default_factory=list, max_length=15)
    recall_prompts: list[str] = Field(default_factory=list, max_length=25)
    spaced_revision: list[str] = Field(default_factory=list, max_length=8)
    revision_sheet: list[RevisionBlock] = Field(default_factory=list, max_length=12)
    self_assessment: list[str] = Field(default_factory=list, max_length=15)


# ---------- Practice questions ----------

class Option(BaseModel):
    id: Literal["A", "B", "C", "D"]
    text: str = Field(max_length=600)


QuestionType = Literal["mcq_single", "numerical_value", "multi_correct", "multi_concept"]


class GenQuestion(BaseModel):
    question_type: QuestionType
    exam_category: Literal["main", "advanced"]
    difficulty: Literal["easy", "medium", "hard"]
    concept_tested: str = Short
    targets_dimension: Literal["D1", "D2", "D3", "D4", "D5", "D6"]
    question: str = Field(max_length=3000)
    options: list[Option] = Field(default_factory=list, max_length=4)
    correct_options: list[Literal["A", "B", "C", "D"]] = Field(default_factory=list, max_length=4)
    numeric_answer: float | None = None
    answer_unit: str = Field(default="", max_length=40)
    quantity_kind: str = Field(default="", max_length=40, description="e.g. acceleration, energy, angular_velocity; empty for pure numbers")
    answer_expression: str | None = Field(default=None, max_length=400,
                                          description="SymPy expression (numbers only) whose value is the answer")
    option_expressions: list[str | None] = Field(default_factory=list, max_length=4,
                                                 description="SymPy value of each option in order A-D when options are quantitative")
    solution_steps: list[str] = Field(min_length=1, max_length=16)
    final_answer_statement: str = Field(max_length=400)
    common_incorrect_approaches: list[str] = Field(default_factory=list, max_length=4)

    # Free/smaller models often write "a", "(A)" or "Main" — normalise instead of rejecting the whole batch.
    @field_validator("correct_options", mode="before")
    @classmethod
    def _upper_keys(cls, v):
        if isinstance(v, str):
            v = [v]
        return [str(x).strip("() ").upper() for x in (v or [])]

    @field_validator("question_type", "exam_category", "difficulty", mode="before")
    @classmethod
    def _lower(cls, v):
        return str(v).strip().lower() if v is not None else v

    # Trim over-long lists instead of failing.
    @field_validator("solution_steps", mode="before")
    @classmethod
    def _trim_steps(cls, v):
        return list(v)[:16] if isinstance(v, list) else v

    @field_validator("common_incorrect_approaches", mode="before")
    @classmethod
    def _trim_wrong(cls, v):
        return list(v)[:4] if isinstance(v, list) else v


class QuestionSet(BaseModel):
    questions: list[GenQuestion] = Field(max_length=30)


class IndependentAnswer(BaseModel):
    correct_options: list[Literal["A", "B", "C", "D"]] = Field(default_factory=list)
    numeric_answer: float | None = None
    confident: bool