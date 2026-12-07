#!/usr/bin/env python3
"""Export Canonical Academic Markdown IR to LaTeX source and compiled PDF."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from ir_parser import (  # noqa: E402
    Block,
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
            # Preserve explicit \$ escapes while escaping bare special characters
            parts = value.split(r"\$")
            escaped_parts = [latex_escape_plain(part) for part in parts]
            out.append(r"\$".join(escaped_parts))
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
    """Choose balanced tabularx / longtable column alignments based on content width."""
    num_cols = max(1, len(headers))
    max_lens = [len(h) for h in headers]
    for row in rows:
        for idx, cell in enumerate(row[:num_cols]):
            max_lens[idx] = max(max_lens[idx], len(cell))

    if use_longtable:
        # Fixed proportional p{} columns summing to ~0.92\textwidth
        total_weight = sum(max(8, length) for length in max_lens) or num_cols
        cols = []
        for length in max_lens:
            frac = max(0.14, min(0.65, max(8, length) / total_weight * 0.92))
            cols.append(rf">{{\raggedright\arraybackslash}}p{{{frac:.2f}\textwidth}}")
        return "@{} " + " ".join(cols) + " @{}"

    cols = []
    for length in max_lens:
        if length <= 14:
            cols.append("l")
        else:
            cols.append("X")
    if "X" not in cols:
        cols[-1] = "X"
    return "@{} " + " ".join(cols) + " @{}"


def _render_table_latex(table: Table) -> str:
    """Render Table AST into booktabs tabularx or longtable."""
    use_longtable = len(table.rows) > 12
    spec = _table_column_spec(table.headers, table.rows, use_longtable=use_longtable)
    header_row = " & ".join(r"\textbf{" + render_inline_latex(h) + "}" for h in table.headers) + r" \\"
    body_rows = [" & ".join(render_inline_latex(c) for c in row) + r" \\" for row in table.rows]

    if use_longtable:
        lines = [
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
        return "\n".join(lines)

    lines = [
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
    return "\n".join(lines)


def render_blocks_latex(blocks: list[Block]) -> str:
    """Convert AST blocks of a chapter into LaTeX chapter body commands."""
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


def build_latex_book(ctx: CourseContext) -> str:
    """Assemble full LaTeX book document with title page, ToC, chapters, and glossary."""
    course_code = latex_escape_plain(ctx.profile.get("course code", ctx.outline.get("course_code", "")))
    course_title = latex_escape_plain(
        ctx.profile.get("course title", ctx.outline.get("course_title", "Course Lecture Notes"))
    )
    department = latex_escape_plain(ctx.profile.get("department", ctx.outline.get("department", "")))
    university = latex_escape_plain(ctx.profile.get("university", ctx.outline.get("university", "")))
    session = latex_escape_plain(ctx.profile.get("academic session", ctx.outline.get("academic_session", "")))
    prepared_by = latex_escape_plain(ctx.profile.get("prepared by", ctx.outline.get("prepared_by", "")))

    preamble = [
        r"\documentclass[12pt]{report}",
        r"\usepackage[top=2.3cm,bottom=2.5cm,left=2.5cm,right=2.5cm]{geometry}",
        r"\usepackage[T1]{fontenc}",
        r"\usepackage{lmodern}",
        r"\usepackage{microtype}",
        r"\usepackage{booktabs}",
        r"\usepackage{enumitem}",
        r"\setlist{itemsep=0.15em,topsep=0.35em,parsep=0pt}",
        r"\usepackage{array}",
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
    preamble.append(r"{\Large Lecture Notes}\\[1.5cm]")
    for field_val in (department, university, session):
        if field_val:
            preamble.append(f"{field_val}\\\\")
    if prepared_by:
        preamble.append(r"\vspace{1.5cm}")
        preamble.append(r"Prepared by\\")
        preamble.append(f"{prepared_by}")
    preamble.extend(
        [
            r"\end{titlepage}",
            "",
            r"\tableofcontents",
            r"\newpage",
            "",
        ]
    )

    body_parts: list[str] = ["\n".join(preamble)]
    for ch in ctx.chapters:
        body_parts.append(f"\\setcounter{{chapter}}{{{ch.number - 1}}}")
        body_parts.append(f"\\chapter{{{latex_escape_plain(ch.title)}}}\n")
        body_parts.append(render_blocks_latex(ch.blocks))
        body_parts.append("")

    terms = ctx.terminology.get("terms", {})
    defined_terms = [
        (entry.get("preferred_term", key), entry.get("definition"))
        for key, entry in sorted(terms.items(), key=lambda kv: kv[0].lower())
        if entry.get("definition")
    ]
    if defined_terms:
        body_parts.append(r"\chapter*{Glossary of Canonical Terms}")
        body_parts.append(r"\addcontentsline{toc}{chapter}{Glossary of Canonical Terms}")
        body_parts.append(r"\begin{description}")
        for term, definition in defined_terms:
            body_parts.append(f"  \\item[{latex_escape_plain(str(term))}] {render_inline_latex(str(definition))}")
        body_parts.append(r"\end{description}")

    body_parts.append(r"\end{document}")
    return "\n".join(body_parts) + "\n"


def run_pdflatex(latex_dir: Path, tex_path: Path, pdf_out: Path, passes: int = 3) -> Path | None:
    """Compile main.tex using pdflatex (3 passes) and scan log for '!' errors."""
    cmd = ["pdflatex", "-interaction=nonstopmode", tex_path.name]
    last_output = b""
    res: subprocess.CompletedProcess[bytes] | None = None

    for _ in range(passes):
        try:
            res = subprocess.run(cmd, cwd=str(latex_dir), capture_output=True)
        except FileNotFoundError:
            print(
                "WARNING: 'pdflatex' not found on PATH. Wrote LaTeX source to "
                f"{tex_path}. Run export_html.py as a zero-LaTeX printable PDF fallback.",
                file=sys.stderr,
            )
            return None
        last_output = res.stdout + b"\n" + res.stderr

    log_text = last_output.decode("utf-8", errors="replace")
    error_lines = [
        ln.strip()
        for ln in log_text.splitlines()
        if ln.strip().startswith("!") and "Emergency stop" not in ln and "==> Fatal error occurred" not in ln
    ]
    if error_lines or (res is not None and res.returncode != 0):
        err_log = tex_path.with_suffix(".error.log")
        err_log.write_bytes(last_output)
        raise RuntimeError(
            f"pdflatex failed ({error_lines[0] if error_lines else f'exit code {res.returncode if res else 1}'}). "
            f"See {err_log}."
        )

    compiled_pdf = latex_dir / tex_path.with_suffix(".pdf").name
    if not compiled_pdf.exists():
        raise RuntimeError(f"pdflatex completed without producing {compiled_pdf}")

    pdf_out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(compiled_pdf, pdf_out)
    return pdf_out


def export_latex_pdf(course_dir: Path, tex_only: bool = False) -> dict[str, str | None]:
    """Export course chapters to LaTeX and optionally compile output.pdf."""
    ctx = load_course_context(course_dir)
    if not ctx.chapters:
        raise RuntimeError(f"No chapter drafts found under {course_dir / 'drafts'}")

    latex_dir = course_dir / "exports" / "latex"
    latex_dir.mkdir(parents=True, exist_ok=True)
    tex_path = latex_dir / "main.tex"
    tex_path.write_text(build_latex_book(ctx), encoding="utf-8")

    pdf_out = course_dir / "exports" / "output.pdf"
    if tex_only:
        return {"tex": str(tex_path), "pdf": None}

    compiled = run_pdflatex(latex_dir, tex_path, pdf_out, passes=3)
    return {"tex": str(tex_path), "pdf": str(compiled) if compiled else None}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export course drafts to LaTeX and compiled PDF.")
    parser.add_argument("--course", required=True, help="Path to course directory.")
    parser.add_argument("--tex-only", action="store_true", help="Write main.tex without invoking pdflatex.")
    args = parser.parse_args(argv)

    result = export_latex_pdf(Path(args.course), tex_only=args.tex_only)
    print(f"Wrote LaTeX: {result['tex']}")
    if result["pdf"]:
        print(f"Compiled PDF: {result['pdf']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
