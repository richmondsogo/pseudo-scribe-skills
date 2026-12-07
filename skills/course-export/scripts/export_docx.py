#!/usr/bin/env python3
"""Export Canonical Academic Markdown IR to a formatted Microsoft Word (.docx) book."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from ir_parser import (  # noqa: E402
    Callout,
    CodeBlock,
    CourseContext,
    Heading,
    ListBlock,
    MathBlock,
    Paragraph,
    Table,
    load_course_context,
    tokenize_inline,
)


def _set_cell_shading(cell: Any, fill_hex: str) -> None:
    from docx.oxml import OxmlElement  # type: ignore
    from docx.oxml.ns import qn  # type: ignore

    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)
    tc_pr.append(shd)


def _set_paragraph_shading(paragraph: Any, fill_hex: str) -> None:
    from docx.oxml import OxmlElement  # type: ignore
    from docx.oxml.ns import qn  # type: ignore

    p_pr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)
    p_pr.append(shd)


def _add_inline_runs(paragraph: Any, text: str, base_bold: bool = False, base_italic: bool = False) -> None:
    from docx.shared import Pt  # type: ignore

    for kind, value in tokenize_inline(text):
        if kind == "text":
            run = paragraph.add_run(value.replace(r"\$", "$"))
            run.bold = base_bold
            run.italic = base_italic
        elif kind == "bold":
            _add_inline_runs(paragraph, value, base_bold=True, base_italic=base_italic)
        elif kind == "italic":
            _add_inline_runs(paragraph, value, base_bold=base_bold, base_italic=True)
        elif kind == "code":
            run = paragraph.add_run(value)
            run.font.name = "Consolas"
            run.font.size = Pt(10)
            run.bold = base_bold
        elif kind == "math":
            run = paragraph.add_run(value)
            run.italic = True
            run.font.name = "Cambria Math"


def _add_shaded_box(doc: Any, content: str, monospace: bool, fill_hex: str = "F4F6F9") -> None:
    from docx.shared import Inches, Pt, RGBColor  # type: ignore

    para = doc.add_paragraph()
    para.paragraph_format.left_indent = Inches(0.25)
    para.paragraph_format.right_indent = Inches(0.25)
    para.paragraph_format.space_before = Pt(6)
    para.paragraph_format.space_after = Pt(8)
    _set_paragraph_shading(para, fill_hex)
    run = para.add_run(content)
    if monospace:
        run.font.name = "Consolas"
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    else:
        run.font.name = "Cambria Math"
        run.font.size = Pt(11)
        run.italic = True


def _add_styled_table(doc: Any, table_block: Table) -> None:
    from docx.shared import Pt, RGBColor  # type: ignore

    cols = max(1, len(table_block.headers))
    tbl = doc.add_table(rows=1 + len(table_block.rows), cols=cols)
    tbl.style = "Table Grid"

    for c_idx, header in enumerate(table_block.headers):
        cell = tbl.rows[0].cells[c_idx]
        _set_cell_shading(cell, "1B365D")
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        run = p.add_run(header)
        run.bold = True
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row in enumerate(table_block.rows, start=1):
        bg = "F8FAFC" if r_idx % 2 == 0 else "FFFFFF"
        for c_idx in range(cols):
            val = row[c_idx] if c_idx < len(row) else ""
            cell = tbl.rows[r_idx].cells[c_idx]
            _set_cell_shading(cell, bg)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            _add_inline_runs(p, val)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(4)


def export_docx(course_dir: Path) -> Path:
    """Export course drafts and terminology to <course_dir>/exports/output.docx."""
    try:
        from docx import Document  # type: ignore
        from docx.enum.text import WD_ALIGN_PARAGRAPH  # type: ignore
        from docx.shared import Pt, RGBColor  # type: ignore
    except ImportError as exc:
        raise RuntimeError("python-docx is required for DOCX export (`pip install python-docx`).") from exc

    ctx: CourseContext = load_course_context(course_dir)
    if not ctx.chapters:
        raise RuntimeError(f"No chapter drafts found under {course_dir / 'drafts'}")

    doc = Document()
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(11)
    normal_style.paragraph_format.space_after = Pt(6)
    normal_style.paragraph_format.line_spacing = 1.15

    course_code = ctx.profile.get("course code", ctx.outline.get("course_code", ""))
    course_title = ctx.profile.get("course title", ctx.outline.get("course_title", "Course Lecture Notes"))
    department = ctx.profile.get("department", ctx.outline.get("department", ""))
    university = ctx.profile.get("university", ctx.outline.get("university", ""))
    session = ctx.profile.get("academic session", ctx.outline.get("academic_session", ""))
    prepared_by = ctx.profile.get("prepared by", ctx.outline.get("prepared_by", ""))

    # Cover Page
    for _ in range(4):
        doc.add_paragraph()
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = title_p.add_run(course_title)
    r_title.bold = True
    r_title.font.size = Pt(24)
    r_title.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    if course_code:
        code_p = doc.add_paragraph()
        code_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_code = code_p.add_run(course_code)
        r_code.bold = True
        r_code.font.size = Pt(16)

    sub_p = doc.add_paragraph()
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_sub = sub_p.add_run("Lecture Notes")
    r_sub.font.size = Pt(14)

    for line_val in (department, university, session, f"Prepared by: {prepared_by}" if prepared_by else ""):
        if line_val:
            meta_p = doc.add_paragraph()
            meta_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            meta_p.add_run(line_val)

    doc.add_page_break()

    # Contents Summary
    doc.add_heading("Contents", level=1)
    for ch in ctx.chapters:
        toc_p = doc.add_paragraph(f"Chapter {ch.number}: {ch.title}")
        toc_p.paragraph_format.space_after = Pt(3)

    # Chapters
    for ch in ctx.chapters:
        doc.add_page_break()
        doc.add_heading(f"Chapter {ch.number}: {ch.title}", level=1)

        for block in ch.blocks:
            if isinstance(block, Heading):
                lvl = min(4, max(2, block.level))
                doc.add_heading(block.text, level=lvl)
            elif isinstance(block, Paragraph):
                p = doc.add_paragraph()
                _add_inline_runs(p, block.text)
            elif isinstance(block, ListBlock):
                style_name = "List Number" if block.ordered else "List Bullet"
                for item in block.items:
                    p = doc.add_paragraph(style=style_name)
                    _add_inline_runs(p, item)
            elif isinstance(block, Table):
                _add_styled_table(doc, block)
            elif isinstance(block, CodeBlock):
                _add_shaded_box(doc, block.content, monospace=True, fill_hex="F1F5F9")
            elif isinstance(block, MathBlock):
                _add_shaded_box(doc, block.content, monospace=False, fill_hex="F8FAFC")
            elif isinstance(block, Callout):
                p = doc.add_paragraph()
                _set_paragraph_shading(p, "EFF6FF")
                r_lbl = p.add_run(f"{block.kind.title()}: ")
                r_lbl.bold = True
                _add_inline_runs(p, block.content)

    # Glossary
    terms = ctx.terminology.get("terms", {})
    defined = [
        (entry.get("preferred_term", key), entry.get("definition"))
        for key, entry in sorted(terms.items(), key=lambda kv: kv[0].lower())
        if entry.get("definition")
    ]
    if defined:
        doc.add_page_break()
        doc.add_heading("Glossary of Canonical Terms", level=1)
        for term, definition in defined:
            p = doc.add_paragraph()
            r_term = p.add_run(f"{term}: ")
            r_term.bold = True
            _add_inline_runs(p, str(definition))

    out_path = course_dir / "exports" / "output.docx"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export course drafts to DOCX.")
    parser.add_argument("--course", required=True, help="Path to course directory.")
    args = parser.parse_args(argv)

    out_path = export_docx(Path(args.course))
    print(f"Wrote DOCX: {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
