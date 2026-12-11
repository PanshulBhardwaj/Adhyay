"""Stage B — extraction. Text, math-bearing lines, tables and figures with page numbers; OCR fallback
for scanned pages (PaddleOCR if installed). Figures are stored privately in object storage."""
from __future__ import annotations

import base64
import logging
import uuid
from dataclasses import dataclass, field
from typing import Any

from app.core.config import get_settings
from app.modules.materials.isolation import run_isolated
from app.storage.backend import get_storage

log = logging.getLogger("adhyay.extraction")


@dataclass
class ExtractionResult:
    pages: list[dict[str, Any]]
    tables: list[dict[str, Any]]
    figures: list[dict[str, Any]]  # {page, key, width, height}
    ocr_pages: list[int] = field(default_factory=list)
    ocr_unavailable_pages: list[int] = field(default_factory=list)
    truncated: bool = False

    def to_json(self) -> dict[str, Any]:
        return self.__dict__.copy()

    @property
    def full_text(self) -> str:
        return "\n".join(f"[page {p['page']}]\n{p['text']}" for p in self.pages)


def _ocr(png_bytes: bytes) -> str | None:
    try:
        from paddleocr import PaddleOCR  # optional heavy dependency (requirements-ocr.txt)
    except ImportError:
        return None
    import numpy as np
    from PIL import Image
    import io

    engine = _ocr.__dict__.setdefault("engine", PaddleOCR(use_angle_cls=True, lang="en", show_log=False))
    img = np.array(Image.open(io.BytesIO(png_bytes)).convert("RGB"))
    result = engine.ocr(img, cls=True) or []
    lines = [ln[1][0] for block in result if block for ln in block]
    return "\n".join(lines)


def extract_document(data: bytes, user_id: uuid.UUID) -> ExtractionResult:
    s = get_settings()
    raw = run_isolated("app.modules.extraction.pdf_extract_child", data, [str(s.max_extracted_chars)],
                       timeout=s.parser_timeout_seconds * 2)
    pages = raw["pages"]
    result = ExtractionResult(pages=pages, tables=raw["tables"], figures=[], truncated=raw.get("truncated", False))

    need = [p["page"] for p in pages if p["needs_ocr"]]
    if need:
        rendered = run_isolated("app.modules.extraction.pdf_extract_child", data,
                                ["ocr-render", ",".join(map(str, need))], timeout=s.parser_timeout_seconds * 2)
        by_page = {p["page"]: p for p in pages}
        for item in rendered["pages"]:
            text = _ocr(base64.b64decode(item["png_b64"]))
            if text is None:
                result.ocr_unavailable_pages.append(item["page"])
                continue
            by_page[item["page"]]["text"] = text
            by_page[item["page"]]["ocr"] = True
            result.ocr_pages.append(item["page"])
        if result.ocr_unavailable_pages:
            log.warning("extraction.ocr_unavailable", extra={"pages": len(result.ocr_unavailable_pages)})

    storage = get_storage()
    for fig in raw["figures"]:
        key = f"users/{user_id}/generated/fig_{uuid.uuid4().hex}.png"
        storage.put(key, base64.b64decode(fig["png_b64"]), "image/png")
        result.figures.append({"page": fig["page"], "key": key, "width": fig["width"], "height": fig["height"]})
    return result
