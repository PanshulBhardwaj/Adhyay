"""Auth, consent gate, IDOR, privilege escalation, XSS-in-fields and rate limiting through the real API."""
import uuid

from app.core.email import outbox
from tests.conftest import auth, get_user, make_token
from tests.fixtures import make_js_pdf, make_pdf

API = "/api/v1"


def test_requires_auth(client):
    for method, path in [("get", "/me"), ("get", "/profiles/current"), ("post", "/assessments"), ("get", "/documents")]:
        assert getattr(client, method)(API + path).status_code == 401


def test_rejects_forged_and_expired_tokens(client):
    import jwt, time
    forged = jwt.encode({"sub": str(uuid.uuid4()), "aud": "authenticated", "exp": int(time.time()) + 60, "email": "a@b.c"},
                        "wrong-secret", algorithm="HS256")
    assert client.get(API + "/me", headers=auth(forged)).status_code == 401
    assert client.get(API + "/me", headers=auth(make_token(exp_offset=-10))).status_code == 401
    none_alg = jwt.encode({"sub": str(uuid.uuid4()), "aud": "authenticated", "exp": int(time.time()) + 60}, None, algorithm="none")
    assert client.get(API + "/me", headers=auth(none_alg)).status_code == 401
    wrong_aud = jwt.encode({"sub": str(uuid.uuid4()), "aud": "anon", "exp": int(time.time()) + 60, "email": "a@b.c"},
                           "test-secret-not-for-production-0123456789abcdef", algorithm="HS256")
    assert client.get(API + "/me", headers=auth(wrong_aud)).status_code == 401


def test_consent_gate_blocks_processing(client):
    h = auth(make_token())
    assert client.get(API + "/me", headers=h).json()["processing_allowed"] is False
    r = client.post(API + "/assessments", headers=h)
    assert r.status_code == 403 and r.json()["detail"]["code"] == "consent_required"


def test_minor_requires_guardian_consent(client):
    uid = uuid.uuid4()
    h = auth(make_token(uid, email="student@example.com"))
    base = {"age_band": "under_18", "accept_terms": True, "accept_privacy_policy": True, "accept_ai_processing": True}
    assert client.post(API + "/consent", headers=h, json=base).status_code == 422  # guardian email needed
    r = client.post(API + "/consent", headers=h, json={**base, "guardian_email": "parent@example.com"})
    assert r.json() == {"processing_allowed": False, "guardian_consent_pending": True}
    assert client.post(API + "/assessments", headers=h).status_code == 403

    msg = outbox()[-1]
    token = str(msg.get_content()).split("token=")[1].split()[0]
    view = client.get(f"{API}/guardian/consent/{token}").json()
    assert view["student"].startswith("st***@")
    assert client.post(f"{API}/guardian/consent/{token}", json={"decision": "grant", "guardian_confirms_relationship": False}).status_code == 422
    assert client.post(f"{API}/guardian/consent/{token}", json={"decision": "grant", "guardian_confirms_relationship": True}).status_code == 200
    assert get_user(uid).processing_allowed is True
    # single use
    assert client.post(f"{API}/guardian/consent/{token}", json={"decision": "grant", "guardian_confirms_relationship": True}).status_code == 404
    assert client.post(API + "/assessments", headers=h).status_code == 201


def test_withdrawal_stops_processing(client, student):
    assert client.post(API + "/consent/withdraw", headers=student["h"]).status_code == 200
    assert client.post(API + "/assessments", headers=student["h"]).status_code == 403


def test_no_self_promotion_to_admin(client, student):
    r = client.put(API + "/me/student-profile", headers=student["h"], json={
        "exam_target": "main", "academic_level": "class_12", "preparation_stage": "revision", "role": "admin", "is_admin": True})
    assert r.status_code == 200
    assert client.get(API + "/me", headers=student["h"]).json()["is_admin"] is False
    assert client.get(API + "/admin/stats", headers=student["h"]).status_code == 404
    # A token claiming admin role in its payload is ignored — roles come only from the database.
    tok = make_token(student["id"], role="admin", app_metadata={"role": "admin"})
    assert client.get(API + "/admin/stats", headers=auth(tok)).status_code == 404


def test_admin_from_db_role(client, student):
    from app.core.db import session_factory
    from app.models import UserRole
    with session_factory()() as db:
        db.add(UserRole(user_id=student["id"], role="admin"))
        db.commit()
    assert client.get(API + "/admin/stats", headers=student["h"]).status_code == 200


def _complete_assessment(client, h):
    from tests.test_diagnostic import ALL, _correct
    start = client.post(API + "/assessments", headers=h).json()
    for qid in ALL:
        raw = _correct(qid)
        body = {"time_taken_ms": raw.time_taken_ms, "confidence": raw.confidence}
        body.update({"selected": raw.answer["selected"]} if "selected" in raw.answer else
                    {"value": raw.answer["value"]} if "value" in raw.answer else {"acknowledged": True})
        assert client.put(f"{API}/assessments/{start['id']}/responses/{qid}", headers=h, json=body).status_code == 200
    r = client.post(f"{API}/assessments/{start['id']}/submit", headers=h)
    assert r.status_code == 200, r.text
    return start["id"], r.json()


def test_assessment_flow_and_no_answer_leak(client, student):
    start = client.post(API + "/assessments", headers=student["h"]).json()
    assert len(start["questions"]) == 17
    assert all("answer" not in q and "weights" not in q for q in start["questions"])
    early = client.post(f"{API}/assessments/{start['id']}/submit", headers=student["h"])
    assert early.status_code == 422  # not enough evidence
    attempt_id, profile = _complete_assessment(client, student["h"])
    assert profile["version"] == 1 and set(profile["dimension_scores"]) == {"D1", "D2", "D3", "D4", "D5", "D6"}
    assert "provisional" in profile["disclaimer"]
    assert client.get(f"{API}/assessments/{attempt_id}/review", headers=student["h"]).status_code == 200
    # Profiles are versioned
    _, p2 = _complete_assessment(client, student["h"])
    assert p2["version"] == 2
    assert [p["version"] for p in client.get(API + "/profiles", headers=student["h"]).json()] == [2, 1]
    expl = client.post(f"{API}/profiles/{p2['id']}/explain", headers=student["h"]).json()
    assert expl["source"] == "deterministic"  # no LLM configured → transparent fallback


def test_idor_across_students(client, student, other_student):
    attempt_id, profile = _complete_assessment(client, student["h"])
    up = client.post(API + "/materials", headers=student["h"], data={"subject": "physics", "chapter": "Rotational Motion", "exam_target": "both"},
                     files={"file": ("rm.pdf", make_pdf(), "application/pdf")})
    assert up.status_code == 201, up.text
    mid = up.json()["id"]
    o = other_student["h"]
    for method, path in [("get", f"/profiles/{profile['id']}"), ("post", f"/profiles/{profile['id']}/explain"),
                         ("get", f"/assessments/{attempt_id}/review"), ("get", f"/materials/{mid}"),
                         ("get", f"/materials/{mid}/download"), ("delete", f"/materials/{mid}"),
                         ("post", f"/materials/{mid}/generate")]:
        r = getattr(client, method)(API + path, headers=o)
        assert r.status_code == 404, f"{method} {path} → {r.status_code}"
    r = client.put(f"{API}/assessments/{attempt_id}/responses/c1", headers=o, json={"selected": ["a"], "time_taken_ms": 1})
    assert r.status_code == 404
    assert client.get(API + "/materials", headers=o).json() == []
    # owner still has access
    assert client.get(f"{API}/materials/{mid}/download", headers=student["h"]).content.startswith(b"%PDF-")


def test_upload_rejects_active_content_via_api(client, student):
    r = client.post(API + "/materials", headers=student["h"], data={"subject": "physics", "chapter": "RM", "exam_target": "main"},
                    files={"file": ("evil.pdf", make_js_pdf(), "application/pdf")})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "active_content"


def test_xss_strings_are_stored_inert(client, student):
    payload = '<img src=x onerror=alert(1)>'
    r = client.post(API + "/materials", headers=student["h"], data={"subject": "physics", "chapter": payload, "exam_target": "main"},
                    files={"file": (f"{payload}.pdf", make_pdf(), "application/pdf")})
    assert r.status_code == 201
    body = r.json()
    assert "<" not in body["filename"]
    assert r.headers["content-type"].startswith("application/json")  # never rendered as HTML by the API
    assert r.headers["x-content-type-options"] == "nosniff"


def test_invalid_enum_and_numeric_inputs(client, student):
    r = client.post(API + "/materials", headers=student["h"], data={"subject": "biology", "chapter": "x", "exam_target": "main"},
                    files={"file": ("a.pdf", make_pdf(), "application/pdf")})
    assert r.status_code == 422
    start = client.post(API + "/assessments", headers=student["h"]).json()
    for bad in [{"selected": ["a"], "time_taken_ms": -5}, {"selected": ["a"], "time_taken_ms": 10, "confidence": 9},
                {"value": float("1e20"), "time_taken_ms": 10}]:
        assert client.put(f"{API}/assessments/{start['id']}/responses/c1", headers=student["h"], json=bad).status_code == 422


def test_rate_limit(client, student):
    codes = [client.post(API + "/assessments", headers=student["h"]).status_code for _ in range(12)]
    assert 429 in codes


def test_account_deletion(client, student):
    _complete_assessment(client, student["h"])
    client.post(API + "/materials", headers=student["h"], data={"subject": "physics", "chapter": "RM", "exam_target": "main"},
                files={"file": ("a.pdf", make_pdf(), "application/pdf")})
    assert client.request("DELETE", API + "/me", headers=student["h"], json={"confirm": "nope"}).status_code == 422
    assert client.request("DELETE", API + "/me", headers=student["h"], json={"confirm": "DELETE MY ACCOUNT"}).status_code == 200
    assert get_user(student["id"]) is None
