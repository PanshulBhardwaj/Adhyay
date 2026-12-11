"""Upload validation (spec 11.13). A successful upload is not proof the file is safe —
every check below must pass, and later stages still treat the content as untrusted."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass

from app.core.config import get_settings
from app.modules.materials.isolation import IsolatedParseError, run_isolated

PDF_MAGIC = b"%PDF-"
ALLOWED_MIME = {"application/pdf", "application/x-pdf"}

USER_MESSAGES = {
    "too_large": "This file is larger than the {mb} MB limit.",
    "empty": "The file is empty.",
    "not_pdf": "This doesn't look like a PDF. Only PDF files are supported.",
    "bad_mime": "The file type doesn't match a PDF.",
    "not_a_valid_pdf": "The PDF appears to be damaged and can't be opened.",
    "encrypted": "This PDF is password-protected. Please upload an unlocked copy.",
    "too_many_pages": "This PDF has more than {pages} pages. Please upload a single chapter.",
    "too_many_objects": "This PDF is unusually complex and can't be processed safely.",
    "active_content": "This PDF contains active content (scripts, attachments, media or forms) and was rejected for safety. "
                      "Try printing it to a new PDF first.",
    "parse_failed": "We couldn't process this PDF safely.",
}
ACTIVE_ISSUES = {"javascript", "launch_action", "embedded_file", "rich_media", "xfa_form", "submit_form", "import_data"}


class UploadRejected(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class ValidatedPdf:
    sha256: str
    size_bytes: int
    page_count: int
    display_filename: str
    likely_scanned: bool


def sanitize_filename(name: str | None) -> str:
    name = unicodedata.normalize("NFKC", name or "document.pdf")
    name = name.replace("\\", "/").split("/")[-1]
    name = re.sub(r"[^\w.\- ()]+", "_", name, flags=re.UNICODE).strip(" .") or "document.pdf"
    if not name.lower().endswith(".pdf"):
        name += ".pdf"
    return name[:120]


def validate_pdf(data: bytes, filename: str | None, content_type: str | None) -> ValidatedPdf:
    s = get_settings()
    if not data:
        raise UploadRejected("empty", USER_MESSAGES["empty"])
    if len(data) > s.max_upload_bytes:
        raise UploadRejected("too_large", USER_MESSAGES["too_large"].format(mb=s.max_upload_bytes // (1024 * 1024)))
    # Signature must be at the very start (we do not accept the 1 KiB offset leniency some readers allow).
    if not data.startswith(PDF_MAGIC):
        raise UploadRejected("not_pdf", USER_MESSAGES["not_pdf"])
    if content_type and content_type.split(";")[0].strip().lower() not in ALLOWED_MIME | {"application/octet-stream"}:
        raise UploadRejected("bad_mime", USER_MESSAGES["bad_mime"])
    if b"%%EOF" not in data[-2048:]:
        raise UploadRejected("not_a_valid_pdf", USER_MESSAGES["not_a_valid_pdf"])
    try:
        report = run_isolated("app.modules.materials.pdf_inspector", data)
    except IsolatedParseError as exc:
        raise UploadRejected("parse_failed", USER_MESSAGES["parse_failed"]) from exc
    issues = set(report.get("issues", []))
    if issues & ACTIVE_ISSUES:
        raise UploadRejected("active_content", USER_MESSAGES["active_content"])
    for code in ("not_a_valid_pdf", "encrypted", "too_many_objects"):
        if code in issues:
            raise UploadRejected(code, USER_MESSAGES[code])
    pages = int(report.get("page_count", 0))
    if pages <= 0:
        raise UploadRejected("not_a_valid_pdf", USER_MESSAGES["not_a_valid_pdf"])
    if pages > s.max_pdf_pages:
        raise UploadRejected("too_many_pages", USER_MESSAGES["too_many_pages"].format(pages=s.max_pdf_pages))
    return ValidatedPdf(
        sha256=hashlib.sha256(data).hexdigest(), size_bytes=len(data), page_count=pages,
        display_filename=sanitize_filename(filename),
        likely_scanned=report.get("text_chars_first_pages", 0) < 100 * min(pages, 5),
    )
