import pytest

from app.modules.materials.validation import UploadRejected, sanitize_filename, validate_pdf
from tests.fixtures import make_embedded_pdf, make_encrypted_pdf, make_js_pdf, make_pdf


def test_valid_pdf_accepted():
    v = validate_pdf(make_pdf(), "Rotational Motion.pdf", "application/pdf")
    assert v.page_count == 3 and len(v.sha256) == 64 and not v.likely_scanned


@pytest.mark.parametrize("maker,code", [(make_js_pdf, "active_content"), (make_embedded_pdf, "active_content"),
                                        (make_encrypted_pdf, "encrypted")])
def test_dangerous_pdfs_rejected(maker, code):
    with pytest.raises(UploadRejected) as e:
        validate_pdf(maker(), "x.pdf", "application/pdf")
    assert e.value.code == code


def test_disguised_executable_rejected():
    with pytest.raises(UploadRejected) as e:
        validate_pdf(b"MZ\x90\x00" + b"\x00" * 500, "notes.pdf", "application/pdf")
    assert e.value.code == "not_pdf"


def test_html_disguised_as_pdf_rejected():
    with pytest.raises(UploadRejected):
        validate_pdf(b"<html><script>alert(1)</script></html>", "a.pdf", "application/pdf")


def test_truncated_pdf_rejected():
    with pytest.raises(UploadRejected):
        validate_pdf(make_pdf()[:400], "a.pdf", "application/pdf")


def test_wrong_mime_rejected():
    with pytest.raises(UploadRejected) as e:
        validate_pdf(make_pdf(), "a.pdf", "text/html")
    assert e.value.code == "bad_mime"


def test_size_and_empty(monkeypatch):
    with pytest.raises(UploadRejected) as e:
        validate_pdf(b"", "a.pdf", "application/pdf")
    assert e.value.code == "empty"
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "max_upload_bytes", 100)
    with pytest.raises(UploadRejected) as e:
        validate_pdf(make_pdf(), "a.pdf", "application/pdf")
    assert e.value.code == "too_large"


def test_page_limit(monkeypatch):
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "max_pdf_pages", 2)
    with pytest.raises(UploadRejected) as e:
        validate_pdf(make_pdf(), "a.pdf", "application/pdf")
    assert e.value.code == "too_many_pages"


@pytest.mark.parametrize("name", ['<img src=x onerror=alert(1)>.pdf', "../../etc/passwd", "a‮gnp.pdf", 'x"; rm -rf /.pdf'])
def test_filename_sanitized(name):
    out = sanitize_filename(name)
    assert "<" not in out and ">" not in out and "/" not in out and '"' not in out and "‮" not in out
    assert out.endswith(".pdf")
