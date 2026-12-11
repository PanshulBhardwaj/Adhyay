"""Stage G — HTML/CSS → PDF with Playwright (Chromium), KaTeX for equations.

Safety
* Jinja autoescape is on; LLM text is never marked safe except after our own markdown renderer,
  which has raw HTML disabled and escapes math segments.
* Rendering is fully offline: every network request from the page is aborted; only file:// and
  data: URLs load (self-hosted KaTeX + fonts). KaTeX runs with trust=false.
"""
from __future__ import annotations

import base64
import html
import os
import re
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markdown_it import MarkdownIt
from markupsafe import Markup

HERE = Path(__file__).parent
ASSETS = HERE / "assets"
_md = MarkdownIt("commonmark", {"html": False, "linkify": False, "typographer": False}).disable(["image", "link"])
_MATH = re.compile(r"(\$\$.+?\$\$|\$[^$\n]+?\$)", re.DOTALL)

SECTION_TITLES = {
    "overview": "Chapter overview", "source_concepts": "Key concepts & definitions",
    "explanations": "Concepts, explained for you", "formulas": "Formulas & relationships",
    "visuals": "Visual explanations", "worked_examples": "Worked examples", "common_mistakes": "Common mistakes & misconceptions",
    "source_examples": "Examples & exercises from your material", "practice_main": "Practice — JEE Main",
    "practice_advanced": "Practice — JEE Advanced", "solutions": "Detailed solutions", "active_recall": "Active recall",
    "revision_sheet": "Chapter revision sheet", "self_assessment": "Self-assessment",
}


def md(text: str | None) -> Markup:
    """Markdown (no HTML, no links/images) with $math$ preserved verbatim (escaped) for KaTeX."""
    if not text:
        return Markup("")
    stash: list[str] = []

    def keep(m: re.Match) -> str:
        stash.append(m.group(0))
        return f"\ue000{len(stash) - 1}\ue001"

    text = text.replace("\ue000", "").replace("\ue001", "")
    protected = _MATH.sub(keep, text)
    rendered = _md.render(protected)
    rendered = re.sub(r"\ue000(\d+)\ue001", lambda m: html.escape(stash[int(m.group(1))], quote=False), rendered)
    return Markup(rendered)


def inline(text: str | None) -> Markup:
    out = str(md(text)).strip()
    if out.startswith("<p>") and out.endswith("</p>") and out.count("<p>") == 1:
        out = out[3:-4]
    return Markup(out)


def _env() -> Environment:
    env = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=select_autoescape(["html"]))
    env.filters["md"] = md
    env.filters["inline"] = inline
    return env


def build_context(*, title: str, subject: str, chapter: str, exam_target: str, profile_version: int,
                  plan: dict[str, Any], structure: dict[str, Any], content: dict[str, Any],
                  questions: list[dict[str, Any]], figures: list[dict[str, Any]], original_filename: str,
                  validation_summary: dict[str, Any]) -> dict[str, Any]:
    emphasis = plan["emphasis"]
    avg = sum(emphasis.values()) / len(emphasis)
    focus_sections = {s for s, w in emphasis.items() if w > avg * 1.25}
    main_q = [q for q in questions if q["exam_category"] == "main"]
    adv_q = [q for q in questions if q["exam_category"] == "advanced"]
    for i, q in enumerate(main_q + adv_q, start=1):
        q["number"] = i
    return {
        "title": title, "subject": subject.title(), "chapter": chapter,
        "exam_target": {"main": "JEE Main", "advanced": "JEE Advanced", "both": "JEE Main & Advanced"}[exam_target],
        "generated_on": datetime.now(timezone.utc).strftime("%d %b %Y"), "profile_version": profile_version,
        "sequence": plan["sequence"], "titles": SECTION_TITLES, "focus_sections": focus_sections,
        "style": plan["style_directives"], "s": structure, "c": content, "main_q": main_q, "adv_q": adv_q,
        "figures": figures, "original_filename": original_filename, "validation": validation_summary,
    }


def render_html(context: dict[str, Any]) -> str:
    return _env().get_template("study_document.html").render(**context)


def render_pdf(html_doc: str) -> bytes:
    from playwright.sync_api import sync_playwright

    workdir = Path(tempfile.mkdtemp(prefix="render_"))
    try:
        shutil.copytree(ASSETS, workdir / "assets")
        page_path = workdir / "doc.html"
        page_path.write_text(html_doc, encoding="utf-8")
        launch: dict[str, Any] = {"args": ["--disable-gpu", "--no-first-run"]}
        exe = os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE")
        if exe:
            launch["executable_path"] = exe
        with sync_playwright() as p:
            browser = p.chromium.launch(**launch)
            try:
                ctx = browser.new_context(java_script_enabled=True, offline=True)
                page = ctx.new_page()
                page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(("file:", "data:")) else r.abort())
                page.goto(page_path.as_uri(), wait_until="load", timeout=60_000)
                page.wait_for_function("window.__mathDone === true", timeout=60_000)
                page.evaluate("document.fonts.ready")
                return page.pdf(
                    format="A4", print_background=True, margin={"top": "16mm", "bottom": "18mm", "left": "15mm", "right": "15mm"},
                    display_header_footer=True, header_template="<span></span>",
                    footer_template=('<div style="font-size:8px;width:100%;text-align:center;color:#8a8a8a;font-family:sans-serif">'
                                     'Adhyay · personalised study document · page <span class="pageNumber"></span> / '
                                     '<span class="totalPages"></span></div>'))
            finally:
                browser.close()
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def figure_data_uri(png: bytes) -> str:
    return "data:image/png;base64," + base64.b64encode(png).decode()
