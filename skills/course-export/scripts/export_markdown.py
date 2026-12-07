#!/usr/bin/env python3
"""Export Canonical Academic Markdown IR to unified book.md and modular Obsidian/GitHub markdown."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from ir_parser import CourseContext, load_course_context  # noqa: E402


def _slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip()).strip("_").lower()
    return cleaned or "chapter"


def _anchor_slug(value: str) -> str:
    return re.sub(r"[^a-z0-9\s-]", "", value.lower()).strip().replace(" ", "-")


def _render_glossary_md(ctx: CourseContext) -> str:
    terms = ctx.terminology.get("terms", {})
    defined = [
        (entry.get("preferred_term", key), entry.get("definition"))
        for key, entry in sorted(terms.items(), key=lambda kv: kv[0].lower())
        if entry.get("definition")
    ]
    if not defined:
        return ""
    lines = ["## Glossary of Canonical Terms", ""]
    for term, definition in defined:
        lines.append(f"- **{term}**: {definition}")
    return "\n".join(lines)


def export_markdown(course_dir: Path) -> dict[str, str]:
    """Export unified book.md, per-chapter files, INDEX.md, and GLOSSARY.md."""
    ctx = load_course_context(course_dir)
    if not ctx.chapters:
        raise RuntimeError(f"No chapter drafts found under {course_dir / 'drafts'}")

    out_dir = course_dir / "exports" / "markdown"
    chapters_dir = out_dir / "chapters"
    chapters_dir.mkdir(parents=True, exist_ok=True)

    course_code = ctx.profile.get("course code", ctx.outline.get("course_code", ""))
    course_title = ctx.profile.get("course title", ctx.outline.get("course_title", "Course Lecture Notes"))
    department = ctx.profile.get("department", ctx.outline.get("department", ""))
    university = ctx.profile.get("university", ctx.outline.get("university", ""))
    session = ctx.profile.get("academic session", ctx.outline.get("academic_session", ""))
    prepared_by = ctx.profile.get("prepared by", ctx.outline.get("prepared_by", ""))

    header_title = f"{course_code}: {course_title}".strip(": ")
    book_lines = [
        "---",
        f'title: "{course_title}"',
        f'course_code: "{course_code}"',
        f'university: "{university}"',
        f'department: "{department}"',
        f'academic_session: "{session}"',
    ]
    if prepared_by:
        book_lines.append(f'prepared_by: "{prepared_by}"')
    book_lines.extend(
        [
            "---",
            "",
            f"# {header_title}",
            "",
        ]
    )
    meta_bits = [bit for bit in (department, university, session) if bit]
    if meta_bits:
        book_lines.append(" | ".join(meta_bits))
        book_lines.append("")
    if prepared_by:
        book_lines.append(f"Prepared by: {prepared_by}")
        book_lines.append("")

    book_lines.append("## Table of Contents")
    book_lines.append("")
    index_lines = [
        "---",
        f'title: "{header_title} Index"',
        "---",
        "",
        f"# {header_title}",
        "",
        "## Chapters",
        "",
    ]

    chapter_files: list[str] = []
    for ch in ctx.chapters:
        ch_heading = f"Chapter {ch.number}: {ch.title}"
        book_lines.append(f"- [{ch_heading}](#{_anchor_slug(ch_heading)})")

        slug = _slugify(ch.title)
        rel_name = f"chapters/ch{ch.number:02d}_{slug}.md"
        ch_path = out_dir / rel_name
        ch_frontmatter = [
            "---",
            f"chapter: {ch.number}",
            f'title: "{ch.title}"',
            f'course_code: "{course_code}"',
            "---",
            "",
            f"# {ch_heading}",
            "",
            ch.raw_body.strip(),
            "",
        ]
        ch_path.write_text("\n".join(ch_frontmatter), encoding="utf-8")
        chapter_files.append(str(ch_path))
        index_lines.append(f"- [{ch_heading}](./{rel_name}) (Obsidian: [[ch{ch.number:02d}_{slug}|{ch_heading}]])")

    glossary_md = _render_glossary_md(ctx)
    if glossary_md:
        book_lines.append("- [Glossary of Canonical Terms](#glossary-of-canonical-terms)")
        glossary_path = out_dir / "GLOSSARY.md"
        glossary_doc = [
            "---",
            f'title: "{header_title} Glossary"',
            "---",
            "",
            f"# {header_title}: Glossary",
            "",
            glossary_md.replace("## Glossary of Canonical Terms\n\n", ""),
            "",
        ]
        glossary_path.write_text("\n".join(glossary_doc), encoding="utf-8")
        index_lines.append("")
        index_lines.append("## Reference")
        index_lines.append("")
        index_lines.append("- [Glossary of Canonical Terms](./GLOSSARY.md) (Obsidian: [[GLOSSARY]])")

    book_lines.append("")
    for ch in ctx.chapters:
        book_lines.append(f"# Chapter {ch.number}: {ch.title}")
        book_lines.append("")
        book_lines.append(ch.raw_body.strip())
        book_lines.append("")

    if glossary_md:
        book_lines.append(glossary_md)
        book_lines.append("")

    book_path = out_dir / "book.md"
    index_path = out_dir / "INDEX.md"
    book_path.write_text("\n".join(book_lines), encoding="utf-8")
    index_path.write_text("\n".join(index_lines) + "\n", encoding="utf-8")

    return {
        "book": str(book_path),
        "index": str(index_path),
        "chapters_count": str(len(chapter_files)),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export course drafts to Markdown.")
    parser.add_argument("--course", required=True, help="Path to course directory.")
    args = parser.parse_args(argv)

    result = export_markdown(Path(args.course))
    print(f"Wrote Markdown book: {result['book']} ({result['chapters_count']} chapters)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
