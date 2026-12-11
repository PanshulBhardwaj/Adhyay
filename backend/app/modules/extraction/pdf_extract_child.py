"""Child-process entry point: extract page text, tables and figures from an (already inspected) PDF.

python -m app.modules.extraction.pdf_extract_child < file.pdf  →  JSON on stdout.
Figures are returned as base64 PNG crops (bounded count and size)."""
from __future__ import annotations

import base64
import json
import re
import sys

MAX_FIGURES = 12
MAX_FIG_PIXELS = 1600 * 1600
MAX_TABLES = 20
MATH_HINT = re.compile(r"[=∫∑√πθωαβγΔ∝≈≤≥±×÷^]|\b(sin|cos|tan|log|ln|lim|dx|dy)\b")


def extract(data: bytes, max_chars: int) -> dict:
    import pymupdf

    doc = pymupdf.open(stream=data, filetype="pdf")
    pages, figures, tables, total = [], [], [], 0
    candidates = []
    for pno in range(doc.page_count):
        page = doc[pno]
        text = page.get_text("text", sort=True)
        if total + len(text) > max_chars:
            text = text[: max(0, max_chars - total)]
        total += len(text)
        images = page.get_image_info(xrefs=True)
        drawings = len(page.get_drawings()) if len(text) < 4000 else 0
        math_lines = [ln.strip() for ln in text.splitlines() if MATH_HINT.search(ln)][:60]
        pages.append({"page": pno + 1, "text": text, "image_count": len(images), "math_lines": math_lines,
                      "needs_ocr": len(text.strip()) < 40 and (len(images) > 0 or drawings > 0)})
        for img in images:
            bbox = pymupdf.Rect(img["bbox"])
            if bbox.width > 80 and bbox.height > 60:
                candidates.append((bbox.width * bbox.height, pno, bbox))
        if len(tables) < MAX_TABLES:
            try:
                for t in page.find_tables().tables[: MAX_TABLES - len(tables)]:
                    rows = [[(c or "").strip()[:80] for c in row] for row in t.extract()[:40]]
                    if rows and len(rows[0]) > 1:
                        tables.append({"page": pno + 1, "rows": rows})
            except Exception:
                pass
        if total >= max_chars:
            break

    for _, pno, bbox in sorted(candidates, key=lambda c: -c[0])[:MAX_FIGURES]:
        page = doc[pno]
        zoom = min(2.0, (MAX_FIG_PIXELS / max(1.0, bbox.width * bbox.height)) ** 0.5)
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=bbox, alpha=False)
        figures.append({"page": pno + 1, "width": pix.width, "height": pix.height,
                        "png_b64": base64.b64encode(pix.tobytes("png")).decode()})
    return {"page_count": doc.page_count, "pages": pages, "tables": tables, "figures": figures,
            "truncated": total >= max_chars}


def render_pages_for_ocr(data: bytes, page_numbers: list[int]) -> dict:
    import pymupdf

    doc = pymupdf.open(stream=data, filetype="pdf")
    out = []
    for p in page_numbers[:60]:
        pix = doc[p - 1].get_pixmap(dpi=200, alpha=False)
        out.append({"page": p, "png_b64": base64.b64encode(pix.tobytes("png")).decode()})
    return {"pages": out}


if __name__ == "__main__":
    raw = sys.stdin.buffer.read()
    if len(sys.argv) > 1 and sys.argv[1] == "ocr-render":
        print(json.dumps(render_pages_for_ocr(raw, [int(x) for x in sys.argv[2].split(",") if x])))
    else:
        print(json.dumps(extract(raw, int(sys.argv[1]) if len(sys.argv) > 1 else 600_000)))
