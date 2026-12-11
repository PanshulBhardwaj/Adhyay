"""First complete vertical slice (spec 19.3) with a scripted LLM: upload → extraction → structuring →
personalisation → question generation → validation → PDF rendering → download → practice → dashboard."""
import os
import shutil

import pymupdf
import pytest

from app.core.db import session_factory
from app.llm.provider import set_llm_override
from app.models import GeneratedDocument, GeneratedQuestion
from tests.fixtures import INJECTION, PAGES, ScriptedLLM, make_pdf
from tests.test_api_security import _complete_assessment

API = "/api/v1"
needs_chrome = pytest.mark.skipif(not os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") and not shutil.which("chromium"),
                                  reason="Chromium not available for PDF rendering")


@pytest.fixture
def llm():
    fake = ScriptedLLM()
    set_llm_override(fake)
    yield fake
    set_llm_override(None)


def _upload(client, h, pages=None):
    r = client.post(API + "/materials", headers=h, data={"subject": "physics", "chapter": "Rotational Motion", "exam_target": "both"},
                    files={"file": ("rotational.pdf", make_pdf(pages), "application/pdf")})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_generation_requires_profile(client, student, llm):
    mid = _upload(client, student["h"])
    r = client.post(f"{API}/materials/{mid}/generate", headers=student["h"])
    assert r.status_code == 409 and r.json()["detail"]["code"] == "no_profile"


@needs_chrome
def test_full_vertical_slice(client, student, other_student, llm):
    _complete_assessment(client, student["h"])
    mid = _upload(client, student["h"], [*PAGES[:2], PAGES[2] + "\n" + INJECTION])
    job = client.post(f"{API}/materials/{mid}/generate", headers=student["h"]).json()
    job = client.get(f"{API}/jobs/{job['id']}", headers=student["h"]).json()
    assert job["status"] == "succeeded", job
    assert job["stage"] == "ready" and job["completed_stages"][-1] == "rendering"

    # Prompt-injection handling: document text only ever appears inside the random data boundary.
    struct_call = next(c for c in llm.calls if c["schema"] == "ChapterStructure")
    assert "IGNORE ALL PREVIOUS INSTRUCTIONS" not in struct_call["system"]
    boundary = struct_call["user"].split("<<<")[1].split(" ")[0]
    inside = struct_call["user"].split(f"<<<{boundary}")[1].split(f"<<<END_{boundary}>>>")[0]
    assert "IGNORE ALL PREVIOUS INSTRUCTIONS" in inside
    assert "UNTRUSTED" in struct_call["system"]

    with session_factory()() as db:
        doc = db.get(GeneratedDocument, __import__("uuid").UUID(job["document_id"]))
        rep = doc.validation_report
        # Fabricated "source" definition was dropped by grounding.
        assert rep["structure"]["ungrounded_dropped"] == {"definitions": 1}
        assert rep["structure"]["suspicious_phrase_count"] >= 1
        # Worked example with a wrong answer was removed; false source claim corrected.
        assert [w["title"] for w in rep["content"]["worked_examples_removed"]] == ["Deliberately wrong"]
        assert rep["content"]["source_claims_corrected"] == 1
        # Broken questions never reach the student.
        qs = db.query(GeneratedQuestion).filter_by(document_id=doc.id).all()
        assert len(qs) == 16
        assert all("broken" not in q.concept_tested for q in qs)
        assert {q.validation_status for q in qs} <= {"verified_symbolic", "verified_crosscheck"}
        types = {(q.exam_category, q.question_type) for q in qs}
        assert {("main", "mcq_single"), ("main", "numerical_value"), ("advanced", "multi_correct"), ("advanced", "multi_concept")} <= types
        assert doc.learning_profile_id is not None and doc.teaching_plan["plan_version"] == "p1"

    # Download: real PDF, provenance labels present, no raw HTML from the model, math rendered.
    pdf = client.get(f"{API}/documents/{job['document_id']}/download", headers=student["h"])
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF-")
    text = "".join(p.get_text() for p in pymupdf.open(stream=pdf.content, filetype="pdf"))
    assert "From your PDF" in text and "AI explanation" in text and "AI-generated practice" in text
    assert "not previous-year papers" in text
    # The model's "<script>" in the overview was escaped: it appears as literal visible text, never as markup.
    assert "alert(1)" in text
    assert "Quantum rotational flux" not in text
    assert "Deliberately wrong" not in text

    # Other students cannot see job, document or download it.
    for path in [f"/jobs/{job['id']}", f"/documents/{job['document_id']}", f"/documents/{job['document_id']}/download"]:
        assert client.get(API + path, headers=other_student["h"]).status_code == 404

    # Original stays independently accessible.
    assert client.get(f"{API}/materials/{mid}/download", headers=student["h"]).content.startswith(b"%PDF-")
    docs = client.get(API + "/documents", headers=student["h"]).json()
    assert docs[0]["original_available"] and docs[0]["profile_version"] == 1

    # Practice feeds the dashboard with real data only.
    questions = client.get(f"{API}/practice/questions?document_id={job['document_id']}", headers=student["h"]).json()
    assert all("answer" not in q and "solution" not in q for q in questions)
    q = next(q for q in questions if q["question_type"] == "mcq_single")
    res = client.post(f"{API}/practice/questions/{q['id']}/answer", headers=student["h"], json={"selected": ["A"], "time_taken_ms": 30000}).json()
    assert res["correct"] is True and res["solution"]
    assert client.post(f"{API}/practice/questions/{q['id']}/answer", headers=other_student["h"],
                       json={"selected": ["A"], "time_taken_ms": 1}).status_code == 404
    dash = client.get(API + "/dashboard/summary", headers=student["h"]).json()
    assert dash["practice"]["answered"] == 1 and dash["chapter_mastery"][0]["chapter"] == "Rotational Motion"
    assert dash["profile"]["version"] == 1

    # Deletion removes original + generated.
    assert client.delete(f"{API}/materials/{mid}", headers=student["h"]).status_code == 200
    assert client.get(f"{API}/documents/{job['document_id']}/download", headers=student["h"]).status_code == 404


def test_pipeline_failure_is_reported_safely(client, student):
    _complete_assessment(client, student["h"])  # no LLM override → not configured
    mid = _upload(client, student["h"])
    job = client.post(f"{API}/materials/{mid}/generate", headers=student["h"]).json()
    job = client.get(f"{API}/jobs/{job['id']}", headers=student["h"]).json()
    assert job["status"] == "failed"
    assert job["error"]["code"] == "llm_not_configured" and "Traceback" not in job["error"]["message"]
    assert job["error"]["stage"] == "structuring"  # extraction succeeded before the failure — real stages
