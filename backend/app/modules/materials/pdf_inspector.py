"""Child-process entry point: structural safety inspection of an untrusted PDF.

Usage: python -m app.modules.materials.pdf_inspector < file.pdf
Prints a JSON report. Never renders, never executes, never writes files."""
from __future__ import annotations

import json
import re
import sys

DANGEROUS_KEYS = {
    "javascript": re.compile(rb"/(JavaScript|JS)\b"),
    "launch_action": re.compile(rb"/Launch\b"),
    "embedded_file": re.compile(rb"/(EmbeddedFiles?|FileAttachment)\b"),
    "rich_media": re.compile(rb"/(RichMedia|Movie|Sound)\b"),
    "xfa_form": re.compile(rb"/XFA\b"),
    "submit_form": re.compile(rb"/SubmitForm\b"),
    "import_data": re.compile(rb"/ImportData\b"),
}
MAX_XREFS = 300_000


def inspect(data: bytes) -> dict:
    import pymupdf

    report: dict = {"ok": False, "issues": []}
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception:
        report["issues"].append("not_a_valid_pdf")
        return report
    report["page_count"] = doc.page_count
    report["encrypted"] = bool(doc.needs_pass or doc.is_encrypted)
    if report["encrypted"]:
        report["issues"].append("encrypted")
        return report
    if doc.is_repaired:
        report["repaired"] = True
    xref_len = doc.xref_length()
    report["xref_count"] = xref_len
    if xref_len > MAX_XREFS:
        report["issues"].append("too_many_objects")
        return report
    found: set[str] = set()
    for xref in range(1, xref_len):
        try:
            obj = doc.xref_object(xref, compressed=False).encode("latin-1", "replace")
        except Exception:
            continue
        for name, rx in DANGEROUS_KEYS.items():
            if rx.search(obj):
                found.add(name)
    try:
        if doc.embfile_count() > 0:
            found.add("embedded_file")
    except Exception:
        pass
    report["active_content"] = sorted(found)
    report["issues"].extend(sorted(found))
    sample_chars = 0
    for i in range(min(doc.page_count, 5)):
        sample_chars += len(doc[i].get_text("text"))
    report["text_chars_first_pages"] = sample_chars
    report["ok"] = not report["issues"]
    return report


if __name__ == "__main__":
    print(json.dumps(inspect(sys.stdin.buffer.read())))
