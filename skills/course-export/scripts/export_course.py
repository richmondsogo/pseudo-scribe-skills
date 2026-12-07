#!/usr/bin/env python3
"""Unified CLI dispatcher exporting course artifacts to any combination of 6 formats."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from export_docx import export_docx  # noqa: E402
from export_html import export_html  # noqa: E402
from export_latex_pdf import export_latex_pdf  # noqa: E402
from export_markdown import export_markdown  # noqa: E402
from export_pptx import export_pptx  # noqa: E402
from export_study_guide import export_study_guide  # noqa: E402

ALL_FORMATS = ("pdf", "markdown", "docx", "html", "pptx", "study-guide")
FORMAT_ALIASES = {
    "anki": "study-guide",
    "flashcards": "study-guide",
    "slides": "pptx",
    "md": "markdown",
}


def _parse_formats(raw: str) -> list[str]:
    tokens = [FORMAT_ALIASES.get(t.strip().lower(), t.strip().lower()) for t in raw.split(",") if t.strip()]
    if not tokens:
        raise ValueError("No output formats specified.")
    if "all" in tokens:
        return list(ALL_FORMATS)
    invalid = [t for t in tokens if t not in ALL_FORMATS]
    if invalid:
        raise ValueError(f"Unsupported format(s): {', '.join(invalid)}. Valid: {', '.join(ALL_FORMATS)}")
    seen: set[str] = set()
    ordered: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            ordered.append(tok)
    return ordered


def run_exports(course_dir: Path, formats: list[str], tex_only: bool = False) -> list[tuple[str, str, int]]:
    """Run requested exporters and return (format, primary_artifact_path, size_bytes) rows."""
    summary: list[tuple[str, str, int]] = []
    for fmt in formats:
        if fmt == "pdf":
            res = export_latex_pdf(course_dir, tex_only=tex_only)
            artifact = Path(res["pdf"] or res["tex"] or "")
            summary.append(
                ("pdf" if res["pdf"] else "latex", str(artifact), artifact.stat().st_size if artifact.exists() else 0)
            )
        elif fmt == "markdown":
            res = export_markdown(course_dir)
            artifact = Path(res["book"])
            summary.append(("markdown", str(artifact), artifact.stat().st_size if artifact.exists() else 0))
        elif fmt == "docx":
            artifact = export_docx(course_dir)
            summary.append(("docx", str(artifact), artifact.stat().st_size))
        elif fmt == "html":
            artifact = export_html(course_dir)
            summary.append(("html", str(artifact), artifact.stat().st_size))
        elif fmt == "pptx":
            artifact = export_pptx(course_dir)
            summary.append(("pptx", str(artifact), artifact.stat().st_size))
        elif fmt == "study-guide":
            res = export_study_guide(course_dir)
            artifact = Path(res["anki_tsv"])
            summary.append(("study-guide", str(artifact), artifact.stat().st_size if artifact.exists() else 0))
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export a Pseudo-Scribe course to one or more formats.")
    parser.add_argument("--course", required=True, help="Path to course workspace directory.")
    parser.add_argument(
        "--formats",
        required=True,
        help="Comma-separated formats (pdf,markdown,docx,html,pptx,study-guide) or 'all'.",
    )
    parser.add_argument("--tex-only", action="store_true", help="Skip pdflatex compilation for PDF format.")
    args = parser.parse_args(argv)

    formats = _parse_formats(args.formats)
    rows = run_exports(Path(args.course), formats, tex_only=args.tex_only)
    print(f"{'Format':<14} {'Bytes':>10}  Artifact")
    print("-" * 72)
    for fmt, path, size in rows:
        print(f"{fmt:<14} {size:>10}  {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
