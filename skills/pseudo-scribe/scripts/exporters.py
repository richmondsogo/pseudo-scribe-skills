#!/usr/bin/env python3
"""Multi-format deterministic exporters writing clean top-level deliverables."""

from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from ir_parser import (  # noqa: E402
    Block,
    Callout,
    CodeBlock,
    CourseData,
    Heading,
    ListBlock,
    MathBlock,
    Paragraph,
    Table,
    tokenize_inline,
)


def _slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip()).strip("_").lower()
    return cleaned or "item"


def _anchor_slug(value: str) -> str:
    return re.sub(r"[^a-z0-9\s-]", "", value.lower()).strip().replace(" ", "-")


def _defined_terms(data: CourseData) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for key, entry in sorted(data.terms.items(), key=lambda kv: kv[0].lower()):
        if isinstance(entry, dict) and entry.get("definition"):
            out.append((str(entry.get("preferred_term") or key), str(entry["definition"])))
    return out


# ---------------------------------------------------------------------------
# 1. LaTeX / PDF
# ---------------------------------------------------------------------------


def latex_escape_plain(text: str) -> str:
    """Escape LaTeX special characters in plain prose or metadata."""
    if not text:
        return ""
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(ch, ch) for ch in text)


def render_inline_latex(text: str) -> str:
    """Render inline markdown tokens into safe LaTeX while keeping math spans intact."""
    out: list[str] = []
    for kind, value in tokenize_inline(text):
        if kind == "text":
            parts = value.split(r"\$")
            out.append(r"\$".join(latex_escape_plain(p) for p in parts))
        elif kind == "code":
            out.append(r"\texttt{" + latex_escape_plain(value) + "}")
        elif kind == "math":
            out.append("$" + value + "$")
        elif kind == "bold":
            out.append(r"\textbf{" + render_inline_latex(value) + "}")
        elif kind == "italic":
            out.append(r"\textit{" + render_inline_latex(value) + "}")
    return "".join(out)


def _table_column_spec(headers: list[str], rows: list[list[str]], use_longtable: bool) -> str:
    num_cols = max(1, len(headers))
    max_lens = [len(h) for h in headers]
    for row in rows:
        for idx, cell in enumerate(row[:num_cols]):
            max_lens[idx] = max(max_lens[idx], len(cell))

    if use_longtable:
        total_weight = sum(max(8, length) for length in max_lens) or num_cols
        cols = [
            rf">{{\raggedright\arraybackslash}}p{{{max(0.14, min(0.65, max(8, length) / total_weight * 0.92)):.2f}\textwidth}}"
            for length in max_lens
        ]
        return "@{} " + " ".join(cols) + " @{}"

    cols = ["l" if length <= 14 else "X" for length in max_lens]
    if "X" not in cols:
        cols[-1] = "X"
    return "@{} " + " ".join(cols) + " @{}"


def _render_table_latex(table: Table) -> str:
    use_longtable = len(table.rows) > 12
    spec = _table_column_spec(table.headers, table.rows, use_longtable=use_longtable)
    header_row = " & ".join(render_inline_latex(h) for h in table.headers) + r" \\"
    body_rows = [" & ".join(render_inline_latex(c) for c in row) + r" \\" for row in table.rows]

    if use_longtable:
        return "\n".join(
            [
                f"\\begin{{longtable}}{{{spec}}}",
                r"\toprule",
                header_row,
                r"\midrule",
                r"\endfirsthead",
                r"\toprule",
                header_row,
                r"\midrule",
                r"\endhead",
                r"\bottomrule",
                r"\endfoot",
                *body_rows,
                r"\end{longtable}",
            ]
        )

    return "\n".join(
        [
            r"\begin{center}",
            f"\\begin{{tabularx}}{{\\textwidth}}{{{spec}}}",
            r"\toprule",
            header_row,
            r"\midrule",
            *body_rows,
            r"\bottomrule",
            r"\end{tabularx}",
            r"\end{center}",
        ]
    )


def _render_blocks_latex(blocks: list[Block]) -> str:
    parts: list[str] = []
    for block in blocks:
        if isinstance(block, Heading):
            title_tex = render_inline_latex(block.text)
            if block.level <= 2:
                if block.text.strip().lower() == "tutorial questions":
                    parts.append(f"\\section*{{{title_tex}}}")
                else:
                    parts.append(f"\\section{{{title_tex}}}")
            elif block.level == 3:
                parts.append(f"\\subsection{{{title_tex}}}")
            else:
                parts.append(f"\\subsubsection{{{title_tex}}}")
        elif isinstance(block, Paragraph):
            parts.append(render_inline_latex(block.text))
        elif isinstance(block, ListBlock):
            env = "enumerate" if block.ordered else "itemize"
            items = "\n".join(f"  \\item {render_inline_latex(item)}" for item in block.items)
            parts.append(f"\\begin{{{env}}}\n{items}\n\\end{{{env}}}")
        elif isinstance(block, Table):
            parts.append(_render_table_latex(block))
        elif isinstance(block, CodeBlock):
            safe_content = block.content.replace("\\end{verbatim}", "\\end {verbatim}")
            parts.append(f"\\begin{{verbatim}}\n{safe_content}\n\\end{{verbatim}}")
        elif isinstance(block, MathBlock):
            parts.append(f"\\[\n{block.content}\n\\]")
        elif isinstance(block, Callout):
            label = latex_escape_plain(block.kind.title())
            parts.append(f"\\begin{{quote}}\n\\textbf{{{label}:}} {render_inline_latex(block.content)}\n\\end{{quote}}")
    return "\n\n".join(parts)


def build_latex_book(data: CourseData, include_glossary: bool = False) -> str:
    """Assemble full LaTeX book matching original Pseudo-Scribe typography by default."""
    m = data.meta
    course_code = latex_escape_plain(m.get("course_code", ""))
    course_title = latex_escape_plain(m.get("course_title", "") or "Course Lecture Notes")
    department = latex_escape_plain(m.get("department", ""))
    university = latex_escape_plain(m.get("university", ""))
    session = latex_escape_plain(m.get("academic_session", ""))
    prepared_by = latex_escape_plain(m.get("prepared_by", ""))

    inst_lines = [val for val in (department, university, session) if val]
    preamble = [
        r"\documentclass[12pt]{report}",
        r"\usepackage[top=2.3cm,bottom=2.5cm,left=2.5cm,right=2.5cm]{geometry}",
        r"\usepackage[T1]{fontenc}",
        r"\usepackage{lmodern}",
        r"\usepackage{microtype}",
        r"\usepackage{graphicx}",
        r"\usepackage{booktabs}",
        r"\usepackage{enumitem}",
        r"\setlist{itemsep=0.15em,topsep=0.35em,parsep=0pt}",
        r"\usepackage{array}",
        r"\usepackage{float}",
        r"\usepackage{longtable}",
        r"\usepackage{tabularx}",
        r"\usepackage{amsmath}",
        r"\usepackage{amssymb}",
        r"\usepackage{parskip}",
        r"\usepackage[hidelinks]{hyperref}",
        "",
        r"\begin{document}",
        r"\begin{titlepage}",
        r"\thispagestyle{empty}",
        r"\centering",
        r"\vspace*{2cm}",
        f"{{\\LARGE {course_title}}}\\\\[1cm]",
    ]
    if course_code:
        preamble.append(f"{{\\Large {course_code}}}\\\\[1cm]")
    if inst_lines:
        preamble.append(r"{\Large Lecture Notes}\\[1.5cm]")
        for idx, val in enumerate(inst_lines):
            is_last = idx == len(inst_lines) - 1
            if is_last and prepared_by:
                preamble.append(f"{val}\\\\[2cm]")
            elif not is_last:
                preamble.append(f"{val}\\\\")
            else:
                preamble.append(f"{val}")
    elif prepared_by:
        preamble.append(r"{\Large Lecture Notes}\\[2cm]")
    else:
        preamble.append(r"{\Large Lecture Notes}")

    if prepared_by:
        preamble.append(r"Prepared by\\")
        preamble.append(f"{prepared_by}")
    preamble.extend([r"\end{titlepage}", "", r"\tableofcontents", r"\newpage", ""])

    body_parts: list[str] = ["\n".join(preamble)]
    for ch in data.chapters:
        body_parts.append(f"\\setcounter{{chapter}}{{{ch.number - 1}}}")
        body_parts.append(f"\\chapter{{{latex_escape_plain(ch.title)}}}\n")
        body_parts.append(_render_blocks_latex(ch.blocks))
        body_parts.append("")

    if include_glossary:
        defined = _defined_terms(data)
        if defined:
            body_parts.append(r"\chapter*{Glossary of Canonical Terms}")
            body_parts.append(r"\addcontentsline{toc}{chapter}{Glossary of Canonical Terms}")
            body_parts.append(r"\begin{description}")
            for term, definition in defined:
                body_parts.append(f"  \\item[{latex_escape_plain(term)}] {render_inline_latex(definition)}")
            body_parts.append(r"\end{description}")

    body_parts.append(r"\end{document}")
    return "\n".join(body_parts) + "\n"


def export_pdf(
    data: CourseData,
    out_dir: Path,
    tex_only: bool = False,
    include_glossary: bool = False,
) -> Path:
    """Compile LaTeX inside work_dir/latex/ and write clean <Slug>.pdf (or .tex) to out_dir."""
    if not data.chapters:
        raise RuntimeError("No chapter drafts found for PDF export.")

    latex_dir = data.work_dir / "latex"
    latex_dir.mkdir(parents=True, exist_ok=True)
    tex_path = latex_dir / "main.tex"
    tex_text = build_latex_book(data, include_glossary=include_glossary)
    tex_path.write_text(tex_text, encoding="utf-8")

    out_dir.mkdir(parents=True, exist_ok=True)
    if tex_only:
        dest_tex = out_dir / f"{data.slug}.tex"
        dest_tex.write_text(tex_text, encoding="utf-8")
        return dest_tex

    cmd = ["pdflatex", "-interaction=nonstopmode", tex_path.name]
    last_output = b""
    res: subprocess.CompletedProcess[bytes] | None = None
    for _ in range(3):
        try:
            res = subprocess.run(cmd, cwd=str(latex_dir), capture_output=True)
        except FileNotFoundError:
            dest_tex = out_dir / f"{data.slug}.tex"
            dest_tex.write_text(tex_text, encoding="utf-8")
            print(
                f"WARNING: 'pdflatex' not found on PATH. Wrote {dest_tex}; export html for printable PDF.",
                file=sys.stderr,
            )
            return dest_tex
        last_output = res.stdout + b"\n" + res.stderr

    log_text = last_output.decode("utf-8", errors="replace")
    error_lines = [
        ln.strip()
        for ln in log_text.splitlines()
        if ln.strip().startswith("!") and "Emergency stop" not in ln and "==> Fatal error occurred" not in ln
    ]
    if error_lines or (res is not None and res.returncode != 0):
        err_log = out_dir / f"{data.slug}_latex_error.log"
        err_log.write_bytes(last_output)
        raise RuntimeError(
            f"pdflatex failed ({error_lines[0] if error_lines else f'exit code {res.returncode if res else 1}'}). "
            f"See {err_log}."
        )

    compiled_pdf = latex_dir / "main.pdf"
    if not compiled_pdf.exists():
        raise RuntimeError("pdflatex finished without producing main.pdf")

    dest_pdf = out_dir / f"{data.slug}.pdf"
    shutil.copy2(compiled_pdf, dest_pdf)
    return dest_pdf


# ---------------------------------------------------------------------------
# 2. Markdown
# ---------------------------------------------------------------------------


def export_markdown(data: CourseData, out_dir: Path, obsidian_vault: bool = False) -> Path:
    """Write unified <Slug>.md directly to out_dir (or <Slug>_Vault/ if requested)."""
    if not data.chapters:
        raise RuntimeError("No chapter drafts found for Markdown export.")

    m = data.meta
    course_code = m.get("course_code", "")
    course_title = m.get("course_title", "") or "Course Lecture Notes"
    header_title = f"{course_code}: {course_title}".strip(": ")

    fm_lines = ["---", f'title: "{course_title}"']
    for k in ("course_code", "university", "department", "academic_session", "prepared_by"):
        if m.get(k):
            fm_lines.append(f'{k}: "{m[k]}"')
    fm_lines.extend(["---", "", f"# {header_title}", ""])

    meta_bits = [m.get(k, "") for k in ("department", "university", "academic_session") if m.get(k)]
    if meta_bits:
        fm_lines.append(" | ".join(meta_bits))
        fm_lines.append("")
    if m.get("prepared_by"):
        fm_lines.append(f"Prepared by: {m['prepared_by']}")
        fm_lines.append("")

    toc_lines = ["## Table of Contents", ""]
    chapter_blocks: list[str] = []
    for ch in data.chapters:
        ch_heading = f"Chapter {ch.number}: {ch.title}"
        toc_lines.append(f"- [{ch_heading}](#{_anchor_slug(ch_heading)})")
        chapter_blocks.append(f"# {ch_heading}\n\n{ch.raw_body.strip()}\n")

    defined = _defined_terms(data)
    glossary_md = ""
    if defined:
        toc_lines.append("- [Glossary of Canonical Terms](#glossary-of-canonical-terms)")
        g_lines = ["## Glossary of Canonical Terms", ""]
        for term, definition in defined:
            g_lines.append(f"- **{term}**: {definition}")
        glossary_md = "\n".join(g_lines) + "\n"

    out_dir.mkdir(parents=True, exist_ok=True)
    book_path = out_dir / f"{data.slug}.md"
    book_text = "\n".join(fm_lines + toc_lines + [""] + chapter_blocks)
    if glossary_md:
        book_text += "\n" + glossary_md
    book_path.write_text(book_text, encoding="utf-8")

    if obsidian_vault:
        vault_dir = out_dir / f"{data.slug}_Vault"
        ch_dir = vault_dir / "chapters"
        ch_dir.mkdir(parents=True, exist_ok=True)
        index_lines = [f"# {header_title}", "", "## Chapters", ""]
        for ch in data.chapters:
            ch_heading = f"Chapter {ch.number}: {ch.title}"
            ch_slug = _slugify(ch.title)
            rel = f"chapters/ch{ch.number:02d}_{ch_slug}.md"
            (vault_dir / rel).write_text(
                f'---\nchapter: {ch.number}\ntitle: "{ch.title}"\n---\n\n# {ch_heading}\n\n{ch.raw_body.strip()}\n',
                encoding="utf-8",
            )
            index_lines.append(f"- [{ch_heading}](./{rel}) ([[ch{ch.number:02d}_{ch_slug}|{ch_heading}]])")
        if glossary_md:
            (vault_dir / "GLOSSARY.md").write_text(f"# {header_title}: Glossary\n\n{glossary_md}", encoding="utf-8")
            index_lines.append("- [Glossary](./GLOSSARY.md) ([[GLOSSARY]])")
        (vault_dir / "INDEX.md").write_text("\n".join(index_lines) + "\n", encoding="utf-8")

    return book_path


# ---------------------------------------------------------------------------
# 3. DOCX
# ---------------------------------------------------------------------------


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


def _add_docx_inline(paragraph: Any, text: str, bold: bool = False, italic: bool = False) -> None:
    from docx.shared import Pt  # type: ignore

    for kind, value in tokenize_inline(text):
        if kind == "text":
            run = paragraph.add_run(value.replace(r"\$", "$"))
            run.bold = bold
            run.italic = italic
        elif kind == "bold":
            _add_docx_inline(paragraph, value, bold=True, italic=italic)
        elif kind == "italic":
            _add_docx_inline(paragraph, value, bold=bold, italic=True)
        elif kind == "code":
            run = paragraph.add_run(value)
            run.font.name = "Consolas"
            run.font.size = Pt(10)
            run.bold = bold
        elif kind == "math":
            run = paragraph.add_run(value)
            run.italic = True
            run.font.name = "Cambria Math"


def export_docx(data: CourseData, out_dir: Path) -> Path:
    """Write styled Word document directly to <out>/<Slug>.docx."""
    try:
        from docx import Document  # type: ignore
        from docx.enum.text import WD_ALIGN_PARAGRAPH  # type: ignore
        from docx.shared import Inches, Pt, RGBColor  # type: ignore
    except ImportError as exc:
        raise RuntimeError("python-docx is required for DOCX export (`pip install python-docx`).") from exc

    if not data.chapters:
        raise RuntimeError("No chapter drafts found for DOCX export.")

    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15

    m = data.meta
    course_code = m.get("course_code", "")
    course_title = m.get("course_title", "") or "Course Lecture Notes"

    for _ in range(4):
        doc.add_paragraph()
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rt = title_p.add_run(course_title)
    rt.bold = True
    rt.font.size = Pt(24)
    rt.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    if course_code:
        cp = doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rc = cp.add_run(course_code)
        rc.bold = True
        rc.font.size = Pt(16)

    sp = doc.add_paragraph()
    sp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sp.add_run("Lecture Notes").font.size = Pt(14)

    for line_val in (
        m.get("department", ""),
        m.get("university", ""),
        m.get("academic_session", ""),
        f"Prepared by: {m['prepared_by']}" if m.get("prepared_by") else "",
    ):
        if line_val:
            mp = doc.add_paragraph()
            mp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            mp.add_run(line_val)

    doc.add_page_break()
    doc.add_heading("Contents", level=1)
    for ch in data.chapters:
        tp = doc.add_paragraph(f"Chapter {ch.number}: {ch.title}")
        tp.paragraph_format.space_after = Pt(3)

    for ch in data.chapters:
        doc.add_page_break()
        doc.add_heading(f"Chapter {ch.number}: {ch.title}", level=1)
        for block in ch.blocks:
            if isinstance(block, Heading):
                doc.add_heading(block.text, level=min(4, max(2, block.level)))
            elif isinstance(block, Paragraph):
                _add_docx_inline(doc.add_paragraph(), block.text)
            elif isinstance(block, ListBlock):
                style = "List Number" if block.ordered else "List Bullet"
                for item in block.items:
                    _add_docx_inline(doc.add_paragraph(style=style), item)
            elif isinstance(block, Table):
                cols = max(1, len(block.headers))
                tbl = doc.add_table(rows=1 + len(block.rows), cols=cols)
                tbl.style = "Table Grid"
                for c_i, h in enumerate(block.headers):
                    cell = tbl.rows[0].cells[c_i]
                    _set_cell_shading(cell, "1B365D")
                    p = cell.paragraphs[0]
                    r = p.add_run(h)
                    r.bold = True
                    r.font.size = Pt(10)
                    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                for r_i, row in enumerate(block.rows, start=1):
                    bg = "F8FAFC" if r_i % 2 == 0 else "FFFFFF"
                    for c_i in range(cols):
                        cell = tbl.rows[r_i].cells[c_i]
                        _set_cell_shading(cell, bg)
                        _add_docx_inline(cell.paragraphs[0], row[c_i] if c_i < len(row) else "")
                doc.add_paragraph().paragraph_format.space_after = Pt(4)
            elif isinstance(block, (CodeBlock, MathBlock)):
                para = doc.add_paragraph()
                para.paragraph_format.left_indent = Inches(0.25)
                para.paragraph_format.right_indent = Inches(0.25)
                _set_paragraph_shading(para, "F1F5F9" if isinstance(block, CodeBlock) else "F8FAFC")
                run = para.add_run(block.content)
                if isinstance(block, CodeBlock):
                    run.font.name = "Consolas"
                    run.font.size = Pt(9.5)
                else:
                    run.font.name = "Cambria Math"
                    run.italic = True
            elif isinstance(block, Callout):
                para = doc.add_paragraph()
                _set_paragraph_shading(para, "EFF6FF")
                lbl = para.add_run(f"{block.kind.title()}: ")
                lbl.bold = True
                _add_docx_inline(para, block.content)

    defined = _defined_terms(data)
    if defined:
        doc.add_page_break()
        doc.add_heading("Glossary of Canonical Terms", level=1)
        for term, definition in defined:
            p = doc.add_paragraph()
            rt = p.add_run(f"{term}: ")
            rt.bold = True
            _add_docx_inline(p, definition)

    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{data.slug}.docx"
    doc.save(str(out_path))
    return out_path


# ---------------------------------------------------------------------------
# 4. HTML
# ---------------------------------------------------------------------------


def _render_inline_html(text: str) -> str:
    parts: list[str] = []
    for kind, value in tokenize_inline(text):
        if kind == "text":
            parts.append(html.escape(value.replace(r"\$", "$")))
        elif kind == "code":
            parts.append(f"<code>{html.escape(value)}</code>")
        elif kind == "math":
            parts.append(f'<span class="math-inline">${html.escape(value)}$</span>')
        elif kind == "bold":
            parts.append(f"<strong>{_render_inline_html(value)}</strong>")
        elif kind == "italic":
            parts.append(f"<em>{_render_inline_html(value)}</em>")
    return "".join(parts)


def _render_blocks_html(blocks: list[Block], ch_num: int) -> str:
    out: list[str] = []
    for idx, block in enumerate(blocks):
        if isinstance(block, Heading):
            tag = f"h{min(4, max(2, block.level))}"
            sec_id = f"ch{ch_num}-{idx}-{re.sub(r'[^a-z0-9]+', '-', block.text.lower()).strip('-')}"
            out.append(f'<{tag} id="{sec_id}">{_render_inline_html(block.text)}</{tag}>')
        elif isinstance(block, Paragraph):
            out.append(f"<p>{_render_inline_html(block.text)}</p>")
        elif isinstance(block, ListBlock):
            tag = "ol" if block.ordered else "ul"
            items = "\n".join(f"  <li>{_render_inline_html(item)}</li>" for item in block.items)
            out.append(f"<{tag}>\n{items}\n</{tag}>")
        elif isinstance(block, Table):
            ths = "".join(f"<th>{_render_inline_html(h)}</th>" for h in block.headers)
            trs = "\n".join(
                "<tr>" + "".join(f"<td>{_render_inline_html(c)}</td>" for c in row) + "</tr>" for row in block.rows
            )
            out.append(
                f'<div class="table-wrap"><table><thead><tr>{ths}</tr></thead><tbody>\n{trs}\n</tbody></table></div>'
            )
        elif isinstance(block, CodeBlock):
            cls = "diagram-block" if block.is_diagram else "code-block"
            out.append(f'<pre class="{cls}"><code>{html.escape(block.content)}</code></pre>')
        elif isinstance(block, MathBlock):
            out.append(f'<div class="math-block">$${html.escape(block.content)}$$</div>')
        elif isinstance(block, Callout):
            out.append(
                f'<aside class="callout callout-{html.escape(block.kind.lower())}">'
                f'<div class="callout-title">{html.escape(block.kind.title())}</div>'
                f"<p>{_render_inline_html(block.content)}</p></aside>"
            )
    return "\n".join(out)


def export_html(data: CourseData, out_dir: Path) -> Path:
    """Write standalone printable HTML book directly to <out>/<Slug>.html."""
    if not data.chapters:
        raise RuntimeError("No chapter drafts found for HTML export.")

    m = data.meta
    course_code = m.get("course_code", "")
    course_title = m.get("course_title", "") or "Course Lecture Notes"

    toc_items: list[str] = []
    sections: list[str] = []
    for ch in data.chapters:
        ch_id = f"chapter-{ch.number}"
        toc_items.append(f'<li><a href="#{ch_id}">Chapter {ch.number}: {html.escape(ch.title)}</a></li>')
        sections.append(
            f'<section class="chapter" id="{ch_id}">\n'
            f'<div class="chapter-kicker">Chapter {ch.number}</div>\n'
            f"<h1>{html.escape(ch.title)}</h1>\n"
            f"{_render_blocks_html(ch.blocks, ch.number)}\n</section>"
        )

    defined = _defined_terms(data)
    glossary_html = ""
    if defined:
        toc_items.append('<li><a href="#glossary">Glossary of Canonical Terms</a></li>')
        items = "\n".join(f"<dt>{html.escape(t)}</dt><dd>{_render_inline_html(d)}</dd>" for t, d in defined)
        glossary_html = f'<section class="chapter" id="glossary"><h1>Glossary of Canonical Terms</h1><dl class="glossary">{items}</dl></section>'

    meta_parts = [m.get(k, "") for k in ("department", "university", "academic_session") if m.get(k)]
    meta_html = (
        '<p class="meta">' + " &middot; ".join(html.escape(p) for p in meta_parts) + "</p>" if meta_parts else ""
    )
    prep_html = f'<p class="prepared">Prepared by {html.escape(m["prepared_by"])}</p>' if m.get("prepared_by") else ""

    html_text = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(course_code + ": " if course_code else "")}{html.escape(course_title)}</title>
<style>
  :root {{ --bg:#fcfcfa; --surface:#fff; --ink:#1e293b; --muted:#475569; --accent:#1b365d; --border:#e2e8f0; --code-bg:#f4f6f9; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink); font-family:Georgia,"Times New Roman",serif; line-height:1.68; font-size:16px; }}
  .layout {{ display:grid; grid-template-columns:270px minmax(0,1fr); min-height:100vh; }}
  nav.sidebar {{ position:sticky; top:0; height:100vh; overflow-y:auto; padding:1.75rem 1.25rem; background:var(--surface); border-right:1px solid var(--border); font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; font-size:.9rem; }}
  nav.sidebar .brand {{ font-weight:700; color:var(--accent); margin-bottom:1rem; }}
  nav.sidebar ul {{ list-style:none; margin:0; padding:0; }}
  nav.sidebar li {{ margin-bottom:.55rem; }}
  nav.sidebar a {{ color:var(--muted); text-decoration:none; }}
  nav.sidebar a:hover {{ color:var(--accent); text-decoration:underline; }}
  main {{ max-width:820px; width:100%; margin:0 auto; padding:2.5rem 2.5rem 4rem; }}
  header.cover {{ padding:2.5rem 0 2rem; border-bottom:2px solid var(--accent); margin-bottom:2.5rem; }}
  header.cover .code {{ font-family:sans-serif; font-size:.88rem; font-weight:700; letter-spacing:.08em; color:var(--accent); text-transform:uppercase; }}
  header.cover h1 {{ margin:.35rem 0 .75rem; font-size:2.2rem; line-height:1.2; color:#0f172a; }}
  header.cover .meta, header.cover .prepared {{ margin:.25rem 0; color:var(--muted); font-family:sans-serif; font-size:.92rem; }}
  .chapter {{ margin-bottom:3.5rem; }}
  .chapter-kicker {{ font-family:sans-serif; font-size:.82rem; font-weight:700; text-transform:uppercase; letter-spacing:.08em; color:var(--accent); }}
  .chapter > h1 {{ margin-top:.2rem; font-size:1.85rem; border-bottom:1px solid var(--border); padding-bottom:.45rem; }}
  code, pre {{ font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; }}
  code {{ background:var(--code-bg); padding:.12em .32em; border-radius:3px; font-size:.9em; }}
  pre.diagram-block, pre.code-block {{ background:var(--code-bg); border:1px solid var(--border); border-radius:6px; padding:1rem 1.15rem; overflow-x:auto; font-size:.86rem; line-height:1.45; break-inside:avoid; }}
  .table-wrap {{ overflow-x:auto; margin:1.25rem 0; break-inside:avoid; }}
  table {{ width:100%; border-collapse:collapse; font-family:sans-serif; font-size:.92rem; }}
  th, td {{ text-align:left; padding:.6rem .75rem; border-bottom:1px solid var(--border); vertical-align:top; }}
  thead th {{ border-top:2px solid var(--accent); border-bottom:2px solid var(--accent); color:var(--accent); }}
  .math-block {{ margin:1rem 0; padding:.75rem 1rem; background:#f8fafc; border-left:3px solid var(--accent); overflow-x:auto; break-inside:avoid; }}
  .callout {{ margin:1.25rem 0; padding:.85rem 1.1rem; background:#eff6ff; border-left:4px solid var(--accent); border-radius:0 6px 6px 0; break-inside:avoid; }}
  .callout-title {{ font-family:sans-serif; font-weight:700; font-size:.85rem; text-transform:uppercase; color:var(--accent); margin-bottom:.25rem; }}
  .callout p {{ margin:0; }}
  dl.glossary dt {{ font-weight:700; margin-top:.9rem; }}
  dl.glossary dd {{ margin-left:1.2rem; color:var(--muted); }}
  @media (max-width:860px) {{ .layout {{ grid-template-columns:1fr; }} nav.sidebar {{ position:static; height:auto; border-right:none; border-bottom:1px solid var(--border); }} main {{ padding:1.5rem 1.25rem; }} }}
  @media print {{ body {{ background:#fff; font-size:11pt; }} .layout {{ display:block; }} nav.sidebar {{ display:none; }} main {{ max-width:none; padding:0; }} .chapter {{ page-break-before:always; }} header.cover {{ page-break-after:always; border-bottom:none; padding-top:3cm; }} }}
</style>
<script>window.MathJax = {{ tex: {{ inlineMath: [['$', '$']], displayMath: [['$$', '$$']] }} }};</script>
<script defer src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>
</head>
<body>
<div class="layout">
  <nav class="sidebar" aria-label="Course Table of Contents">
    <div class="brand">{html.escape(course_code or course_title)}</div>
    <ul>{"".join(toc_items)}</ul>
  </nav>
  <main>
    <header class="cover">
      <div class="code">{html.escape(course_code or "Lecture Notes")}</div>
      <h1>{html.escape(course_title)}</h1>
      {meta_html}
      {prep_html}
    </header>
    {"".join(sections)}
    {glossary_html}
  </main>
</div>
</body>
</html>
"""
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{data.slug}.html"
    out_path.write_text(html_text, encoding="utf-8")
    return out_path


# ---------------------------------------------------------------------------
# 5. PPTX
# ---------------------------------------------------------------------------


def _truncate_words(text: str, max_words: int = 20) -> str:
    words = text.strip().split()
    return " ".join(words) if len(words) <= max_words else " ".join(words[:max_words]) + "..."


def _synthesize_slides(data: CourseData) -> dict[str, Any]:
    slides: list[dict[str, Any]] = []
    for ch in data.chapters:
        slides.append(
            {
                "type": "section",
                "title": f"Chapter {ch.number}: {ch.title}",
                "subtitle": ch.topic or "Core Concepts",
                "notes": f"Introduce Chapter {ch.number}: {ch.title}.",
            }
        )
        curr_title = ch.title
        bullets: list[str] = []
        for block in ch.blocks:
            if isinstance(block, Heading):
                if bullets:
                    slides.append({"type": "bullets", "title": curr_title, "bullets": bullets[:5], "notes": curr_title})
                    bullets = []
                curr_title = block.text
            elif isinstance(block, Paragraph):
                sent = block.text.split(". ")[0].strip()
                if sent:
                    bullets.append(_truncate_words(sent, 20))
            elif isinstance(block, ListBlock):
                for item in block.items[:4]:
                    bullets.append(_truncate_words(item, 20))
            elif isinstance(block, Table):
                slides.append(
                    {
                        "type": "table",
                        "title": curr_title,
                        "headers": block.headers,
                        "rows": block.rows[:6],
                        "notes": curr_title,
                    }
                )
            elif isinstance(block, CodeBlock) and block.is_diagram:
                slides.append({"type": "diagram", "title": curr_title, "diagram": block.content, "notes": curr_title})
        if bullets:
            is_tq = curr_title.strip().lower() == "tutorial questions"
            slides.append(
                {
                    "type": "questions" if is_tq else "bullets",
                    "title": f"Chapter {ch.number}: {curr_title}" if is_tq else curr_title,
                    "questions" if is_tq else "bullets": bullets[:6],
                    "notes": "Review with students.",
                }
            )
    m = data.meta
    return {
        "title": m.get("course_title", "") or "Course Lecture Slides",
        "subtitle": f"{m.get('course_code', '')} Lecture Deck".strip(),
        "metadata": " | ".join(m.get(k, "") for k in ("department", "university", "prepared_by") if m.get(k)),
        "slides": slides,
    }


def export_pptx(data: CourseData, out_dir: Path) -> Path:
    """Render slides.json (or synthesized chapter slides) directly to <out>/<Slug>_Slides.pptx."""
    try:
        from pptx import Presentation  # type: ignore
        from pptx.dml.color import RGBColor  # type: ignore
        from pptx.enum.shapes import MSO_SHAPE  # type: ignore
        from pptx.enum.text import PP_ALIGN  # type: ignore
        from pptx.util import Inches, Pt  # type: ignore
    except ImportError as exc:
        raise RuntimeError("python-pptx is required for PPTX export (`pip install python-pptx`).") from exc

    slides_path = data.work_dir / "slides.json"
    deck = json.loads(slides_path.read_text(encoding="utf-8")) if slides_path.exists() else _synthesize_slides(data)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    NAVY = RGBColor(0x1B, 0x36, 0x5D)
    SLATE = RGBColor(0x1E, 0x29, 0x3B)
    MUTED = RGBColor(0x47, 0x55, 0x69)
    ACCENT = RGBColor(0xD9, 0x77, 0x06)
    LIGHT_BG = RGBColor(0xF8, 0xFA, 0xFC)
    WHITE = RGBColor(0xFF, 0xFF, 0xFF)

    def add_run(p: Any, text: str, size_pt: int, color: Any, bold: bool = False, font_name: str = "Calibri") -> Any:
        r = p.add_run()
        r.text = text
        r.font.name = font_name
        r.font.size = Pt(size_pt)
        r.font.bold = bold
        r.font.color.rgb = color
        return r

    def add_header(slide: Any, title: str, num: int) -> None:
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
        bar.fill.solid()
        bar.fill.fore_color.rgb = NAVY
        bar.line.fill.background()
        acc = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(1.05), Inches(13.333), Inches(0.06))
        acc.fill.solid()
        acc.fill.fore_color.rgb = ACCENT
        acc.line.fill.background()
        tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.18), Inches(11.5), Inches(0.75))
        tf = tb.text_frame
        tf.word_wrap = True
        add_run(tf.paragraphs[0], title, 24, WHITE, bold=True)
        nb = slide.shapes.add_textbox(Inches(12.2), Inches(6.95), Inches(0.8), Inches(0.35))
        np = nb.text_frame.paragraphs[0]
        np.alignment = PP_ALIGN.RIGHT
        add_run(np, str(num), 11, MUTED)

    cover = prs.slides.add_slide(blank)
    bg = cover.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()
    stripe = cover.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.9), Inches(2.2), Inches(1.4), Inches(0.08))
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = ACCENT
    stripe.line.fill.background()
    tb = cover.shapes.add_textbox(Inches(0.9), Inches(2.5), Inches(11.4), Inches(2.4))
    ttf = tb.text_frame
    ttf.word_wrap = True
    add_run(
        ttf.paragraphs[0],
        str(deck.get("title") or deck.get("course_title") or "Course Lecture Slides"),
        40,
        WHITE,
        bold=True,
    )
    if deck.get("subtitle"):
        sp = ttf.add_paragraph()
        sp.space_before = Pt(14)
        add_run(sp, str(deck["subtitle"]), 20, RGBColor(0xCB, 0xD5, 0xE1))
    if deck.get("metadata"):
        mp = ttf.add_paragraph()
        mp.space_before = Pt(18)
        add_run(mp, str(deck["metadata"]), 14, RGBColor(0x94, 0xA3, 0xB8))

    for idx, sdata in enumerate(deck.get("slides", []), start=2):
        stype = str(sdata.get("type") or "bullets").lower()
        stitle = str(sdata.get("title") or f"Slide {idx}")
        slide = prs.slides.add_slide(blank)
        if stype == "section":
            sbg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
            sbg.fill.solid()
            sbg.fill.fore_color.rgb = LIGHT_BG
            sbg.line.fill.background()
            lb = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.35), Inches(7.5))
            lb.fill.solid()
            lb.fill.fore_color.rgb = NAVY
            lb.line.fill.background()
            box = slide.shapes.add_textbox(Inches(1.1), Inches(2.6), Inches(11.0), Inches(2.5))
            tf = box.text_frame
            tf.word_wrap = True
            add_run(tf.paragraphs[0], stitle, 34, NAVY, bold=True)
            if sdata.get("subtitle"):
                sp = tf.add_paragraph()
                sp.space_before = Pt(12)
                add_run(sp, str(sdata["subtitle"]), 18, MUTED)
        else:
            add_header(slide, stitle, idx)
            if stype == "two_column":
                for c_idx, key in enumerate(("left", "right")):
                    col = sdata.get(key, {})
                    box = slide.shapes.add_textbox(
                        Inches(0.65 if c_idx == 0 else 6.85), Inches(1.45), Inches(5.8), Inches(5.3)
                    )
                    tf = box.text_frame
                    tf.word_wrap = True
                    c_title = col.get("heading") if isinstance(col, dict) else ""
                    c_items = col.get("bullets", []) if isinstance(col, dict) else list(col or [])
                    if c_title:
                        add_run(tf.paragraphs[0], str(c_title), 20, NAVY, bold=True)
                    for b_i, item in enumerate(c_items[:6]):
                        bp = tf.paragraphs[0] if (b_i == 0 and not c_title) else tf.add_paragraph()
                        bp.space_before = Pt(8)
                        add_run(bp, f"• {item}", 17, SLATE)
            elif stype == "table" and sdata.get("headers"):
                headers = list(sdata["headers"])
                rows = list(sdata.get("rows", []))[:7]
                cols_count = max(1, len(headers))
                tbl = slide.shapes.add_table(
                    1 + len(rows), cols_count, Inches(0.65), Inches(1.45), Inches(12.0), Inches(0.55 * (1 + len(rows)))
                ).table
                for c_i, h in enumerate(headers):
                    cell = tbl.cell(0, c_i)
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = NAVY
                    add_run(cell.text_frame.paragraphs[0], str(h), 14, WHITE, bold=True)
                for r_i, row in enumerate(rows, start=1):
                    for c_i in range(cols_count):
                        cell = tbl.cell(r_i, c_i)
                        cell.fill.solid()
                        cell.fill.fore_color.rgb = LIGHT_BG if r_i % 2 == 0 else WHITE
                        add_run(cell.text_frame.paragraphs[0], str(row[c_i]) if c_i < len(row) else "", 13, SLATE)
            elif stype == "diagram" and sdata.get("diagram"):
                card = slide.shapes.add_shape(
                    MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(1.4), Inches(12.0), Inches(5.4)
                )
                card.fill.solid()
                card.fill.fore_color.rgb = LIGHT_BG
                card.line.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)
                tf = card.text_frame
                tf.word_wrap = False
                add_run(tf.paragraphs[0], str(sdata["diagram"]), 13, SLATE, font_name="Consolas")
            else:
                items = sdata.get("questions") if stype == "questions" else sdata.get("bullets", [])
                box = slide.shapes.add_textbox(Inches(0.75), Inches(1.45), Inches(11.8), Inches(5.3))
                tf = box.text_frame
                tf.word_wrap = True
                for b_i, item in enumerate(list(items or [])[:6]):
                    p = tf.paragraphs[0] if b_i == 0 else tf.add_paragraph()
                    p.space_before = Pt(10)
                    prefix = f"{b_i + 1}. " if stype == "questions" else "• "
                    add_run(p, prefix + str(item), 19, SLATE)

        notes = sdata.get("notes") or sdata.get("speaker_notes")
        if notes:
            slide.notes_slide.notes_text_frame.text = str(notes)

    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{data.slug}_Slides.pptx"
    prs.save(str(out_path))
    return out_path


# ---------------------------------------------------------------------------
# 6. Study Guide & Anki TSV
# ---------------------------------------------------------------------------


def _tsv_escape(value: str) -> str:
    return value.replace("\t", "    ").replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>")


def _synthesize_study_pack(data: CourseData) -> dict[str, Any]:
    code = (data.meta.get("course_code") or "COURSE").replace(" ", "")
    title = data.meta.get("course_title") or "Course Study Guide"
    cards: list[dict[str, Any]] = []
    for key, entry in sorted(data.terms.items(), key=lambda kv: kv[0].lower()):
        if isinstance(entry, dict) and entry.get("definition"):
            ch_num = entry.get("introduced_in")
            tag = f"{code}::Ch{int(ch_num):02d}" if ch_num else f"{code}::Terminology"
            cards.append(
                {
                    "front": f"Define: {entry.get('preferred_term') or key}",
                    "back": str(entry["definition"]),
                    "tags": tag,
                }
            )

    summaries: list[dict[str, Any]] = []
    for ch in data.chapters:
        takeaways: list[str] = []
        questions: list[str] = []
        in_tq = False
        for block in ch.blocks:
            if isinstance(block, Heading):
                in_tq = block.text.strip().lower() == "tutorial questions"
            elif isinstance(block, Paragraph) and not in_tq and len(takeaways) < 5:
                first = block.text.split(". ")[0].strip()
                if first:
                    takeaways.append(first + ("" if first.endswith(".") else "."))
            elif isinstance(block, ListBlock) and in_tq:
                questions.extend(block.items)
        summaries.append(
            {
                "chapter": ch.number,
                "title": ch.title,
                "takeaways": takeaways,
                "self_test": [
                    {"question": q, "answer": "Review the chapter section and worked examples."} for q in questions
                ],
            }
        )
    return {"title": f"{title} Study Guide", "chapters": summaries, "flashcards": cards}


def export_study_guide(data: CourseData, out_dir: Path, include_html: bool = False) -> list[Path]:
    """Write <Slug>_Anki.tsv and <Slug>_Study_Guide.md directly to out_dir."""
    sg_path = data.work_dir / "study_pack.json"
    pack = json.loads(sg_path.read_text(encoding="utf-8")) if sg_path.exists() else _synthesize_study_pack(data)

    cards = list(pack.get("flashcards", []))
    tsv_lines: list[str] = []
    for c in cards:
        front = _tsv_escape(str(c.get("front", "")).strip())
        back = _tsv_escape(str(c.get("back", "")).strip())
        raw_tags = c.get("tags", "")
        tags = (
            " ".join(str(t).strip() for t in raw_tags if str(t).strip())
            if isinstance(raw_tags, list)
            else str(raw_tags).strip()
        )
        if front and back:
            tsv_lines.append(f"{front}\t{back}\t{tags}")

    out_dir.mkdir(parents=True, exist_ok=True)
    tsv_path = out_dir / f"{data.slug}_Anki.tsv"
    tsv_path.write_text("\n".join(tsv_lines) + ("\n" if tsv_lines else ""), encoding="utf-8")

    title = str(pack.get("title") or pack.get("course_title") or f"{data.slug} Study Guide")
    md_lines = [f"# {title}", "", f"Total Flashcards: {len(tsv_lines)}", ""]
    for ch in pack.get("chapters", []):
        ch_num = ch.get("chapter") or ch.get("chapter_number")
        md_lines.extend([f"## Chapter {ch_num}: {ch.get('title')}", ""])
        takeaways = ch.get("takeaways") or ch.get("key_concepts") or []
        if takeaways:
            md_lines.append("### Key Takeaways")
            md_lines.extend(f"- {item}" for item in takeaways)
            md_lines.append("")
        formulas = ch.get("formulas", [])
        if formulas:
            md_lines.append("### Essential Formulas")
            md_lines.extend(f"- `{f}`" for f in formulas)
            md_lines.append("")
        self_test = ch.get("self_test") or ch.get("review_questions") or []
        if self_test:
            md_lines.append("### Self-Test Questions")
            for idx, qa in enumerate(self_test, start=1):
                q = qa.get("question", "") if isinstance(qa, dict) else str(qa)
                a = qa.get("answer", "") if isinstance(qa, dict) else ""
                md_lines.append(f"{idx}. {q}")
                if a:
                    md_lines.extend(["   <details><summary>Answer</summary>", f"   {a}", "   </details>"])
            md_lines.append("")

    if cards:
        md_lines.extend(["## Flashcard Bank", "", "| Prompt | Answer | Tags |", "| --- | --- | --- |"])
        for c in cards:
            f = str(c.get("front", "")).replace("|", "\\|").replace("\n", " ")
            b = str(c.get("back", "")).replace("|", "\\|").replace("\n", " ")
            raw_t = c.get("tags", "")
            t_str = " ".join(raw_t) if isinstance(raw_t, list) else str(raw_t)
            md_lines.append(f"| {f} | {b} | `{t_str}` |")
        md_lines.append("")

    md_path = out_dir / f"{data.slug}_Study_Guide.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")
    written = [tsv_path, md_path]

    if include_html:
        cards_html = "".join(
            f"<tr><td>{html.escape(str(c.get('front', '')))}</td><td>{html.escape(str(c.get('back', '')))}</td>"
            f"<td><code>{html.escape(' '.join(c.get('tags', [])) if isinstance(c.get('tags'), list) else str(c.get('tags', '')))}</code></td></tr>"
            for c in cards
        )
        html_path = out_dir / f"{data.slug}_Study_Guide.html"
        html_path.write_text(
            f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{html.escape(title)}</title>"
            "<style>body{font-family:sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;color:#1e293b}table{width:100%;border-collapse:collapse}th,td{border-bottom:1px solid #e2e8f0;padding:.5rem;text-align:left}</style>"
            f"</head><body><h1>{html.escape(title)}</h1><table><thead><tr><th>Front</th><th>Back</th><th>Tags</th></tr></thead><tbody>{cards_html}</tbody></table></body></html>\n",
            encoding="utf-8",
        )
        written.append(html_path)

    return written
