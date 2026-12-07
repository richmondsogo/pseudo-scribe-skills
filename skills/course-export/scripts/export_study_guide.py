#!/usr/bin/env python3
"""Export study_guide.json (or canonical chapters + terminology) to Anki TSV, Markdown, and HTML."""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from ir_parser import Heading, ListBlock, Paragraph, load_course_context  # noqa: E402


def _tsv_escape(value: str) -> str:
    """Clean field for Anki tab-separated import (newlines converted to <br>, tabs replaced)."""
    cleaned = value.replace("\t", "    ").replace("\r\n", "\n").replace("\r", "\n")
    return cleaned.replace("\n", "<br>")


def _synthesize_study_guide(course_dir: Path) -> dict[str, Any]:
    """Synthesize study_guide data from terminology.json and canonical chapter drafts."""
    ctx = load_course_context(course_dir)
    course_code = ctx.profile.get("course code", ctx.outline.get("course_code", "COURSE")).replace(" ", "")
    course_title = ctx.profile.get("course title", ctx.outline.get("course_title", "Course Study Guide"))

    flashcards: list[dict[str, Any]] = []
    summaries: list[dict[str, Any]] = []

    terms = ctx.terminology.get("terms", {})
    for key, entry in sorted(terms.items(), key=lambda kv: kv[0].lower()):
        definition = entry.get("definition")
        if not definition:
            continue
        term = entry.get("preferred_term", key)
        ch_num = entry.get("introduced_in")
        tag = f"{course_code}::Ch{int(ch_num):02d}" if ch_num else f"{course_code}::Terminology"
        flashcards.append(
            {
                "front": f"Define: {term}",
                "back": str(definition),
                "tags": tag,
            }
        )

    for ch in ctx.chapters:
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
                    {"question": q, "answer": "Review the corresponding chapter section and worked examples."}
                    for q in questions
                ],
            }
        )

    if not flashcards and not summaries:
        raise RuntimeError(
            f"Neither study_guide.json, terminology definitions, nor chapter drafts found in {course_dir}"
        )

    return {
        "title": f"{course_title} Study Guide",
        "course_code": course_code,
        "chapters": summaries,
        "flashcards": flashcards,
    }


def export_study_guide(course_dir: Path) -> dict[str, str]:
    """Export anki_flashcards.tsv, study_guide.md, and study_guide.html."""
    sg_path = course_dir / "study_guide.json"
    if sg_path.exists():
        data = json.loads(sg_path.read_text(encoding="utf-8"))
    else:
        data = _synthesize_study_guide(course_dir)

    out_dir = course_dir / "exports" / "study_guide"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Anki TSV (tab-separated Front, Back, Tags without header row so Anki imports cleanly)
    cards = list(data.get("flashcards", []))
    tsv_lines: list[str] = []
    for card in cards:
        front = _tsv_escape(str(card.get("front", "")).strip())
        back = _tsv_escape(str(card.get("back", "")).strip())
        raw_tags = card.get("tags", "")
        if isinstance(raw_tags, list):
            tags = " ".join(str(t).strip() for t in raw_tags if str(t).strip())
        else:
            tags = str(raw_tags).strip()
        if front and back:
            tsv_lines.append(f"{front}\t{back}\t{tags}")

    tsv_path = out_dir / "anki_flashcards.tsv"
    tsv_path.write_text("\n".join(tsv_lines) + ("\n" if tsv_lines else ""), encoding="utf-8")

    # 2. Markdown Study Guide
    title = str(data.get("title") or data.get("course_title") or "Course Study Guide")
    md_lines = [
        f"# {title}",
        "",
        f"Total Flashcards: {len(tsv_lines)}",
        "",
    ]
    for ch in data.get("chapters", []):
        ch_num = ch.get("chapter") or ch.get("chapter_number")
        md_lines.append(f"## Chapter {ch_num}: {ch.get('title')}")
        md_lines.append("")
        takeaways = ch.get("takeaways") or ch.get("key_concepts") or []
        if takeaways:
            md_lines.append("### Key Takeaways")
            for item in takeaways:
                md_lines.append(f"- {item}")
            md_lines.append("")
        formulas = ch.get("formulas", [])
        if formulas:
            md_lines.append("### Essential Formulas")
            for f in formulas:
                md_lines.append(f"- `{f}`")
            md_lines.append("")
        self_test = ch.get("self_test") or ch.get("review_questions") or []
        if self_test:
            md_lines.append("### Self-Test Questions")
            for idx, qa in enumerate(self_test, start=1):
                q = qa.get("question", "") if isinstance(qa, dict) else str(qa)
                a = qa.get("answer", "") if isinstance(qa, dict) else ""
                md_lines.append(f"{idx}. {q}")
                if a:
                    md_lines.append("   <details><summary>Answer</summary>")
                    md_lines.append(f"   {a}")
                    md_lines.append("   </details>")
            md_lines.append("")

    if cards:
        md_lines.append("## Flashcard Reference Table")
        md_lines.append("")
        md_lines.append("| Prompt | Answer | Tags |")
        md_lines.append("| --- | --- | --- |")
        for card in cards:
            f = str(card.get("front", "")).replace("|", "\\|").replace("\n", " ")
            b = str(card.get("back", "")).replace("|", "\\|").replace("\n", " ")
            t = card.get("tags", "")
            t_str = " ".join(t) if isinstance(t, list) else str(t)
            md_lines.append(f"| {f} | {b} | `{t_str}` |")
        md_lines.append("")

    md_path = out_dir / "study_guide.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    # 3. Printable HTML Study Guide
    ch_html: list[str] = []
    for ch in data.get("chapters", []):
        ch_num = ch.get("chapter") or ch.get("chapter_number")
        ch_takeaways = ch.get("takeaways") or ch.get("key_concepts") or []
        ch_self_test = ch.get("self_test") or ch.get("review_questions") or []
        takeaways_li = "".join(f"<li>{html.escape(str(t))}</li>" for t in ch_takeaways)
        qa_html = ""
        for idx, qa in enumerate(ch_self_test, start=1):
            q = qa.get("question", "") if isinstance(qa, dict) else str(qa)
            a = qa.get("answer", "") if isinstance(qa, dict) else ""
            qa_html += f'<div class="qa"><p><strong>{idx}. {html.escape(q)}</strong></p>'
            if a:
                qa_html += f"<details><summary>Show Answer</summary><p>{html.escape(a)}</p></details>"
            qa_html += "</div>"
        ch_html.append(
            f"<section><h2>Chapter {html.escape(str(ch_num))}: {html.escape(str(ch.get('title')))}</h2>"
            + (f"<h3>Key Takeaways</h3><ul>{takeaways_li}</ul>" if takeaways_li else "")
            + (f"<h3>Self-Test</h3>{qa_html}" if qa_html else "")
            + "</section>"
        )

    cards_html = "".join(
        f"<tr><td>{html.escape(str(c.get('front', '')))}</td>"
        f"<td>{html.escape(str(c.get('back', '')))}</td>"
        f"<td><code>{html.escape(' '.join(c.get('tags', [])) if isinstance(c.get('tags'), list) else str(c.get('tags', '')))}</code></td></tr>"
        for c in cards
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; max-width: 900px; margin: 2rem auto; padding: 0 1.25rem; color: #1e293b; line-height: 1.6; }}
  h1 {{ color: #1b365d; border-bottom: 2px solid #1b365d; padding-bottom: 0.4rem; }}
  h2 {{ color: #1b365d; margin-top: 2rem; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 1rem; }}
  th, td {{ border-bottom: 1px solid #e2e8f0; text-align: left; padding: 0.55rem 0.7rem; vertical-align: top; }}
  th {{ background: #f8fafc; color: #1b365d; }}
  details {{ margin: 0.3rem 0 0.8rem; background: #f8fafc; padding: 0.45rem 0.75rem; border-radius: 4px; }}
  summary {{ cursor: pointer; font-weight: 600; color: #1b365d; }}
  @media print {{ details[open] {{ border: 1px solid #cbd5e1; }} }}
</style>
</head>
<body>
<h1>{html.escape(title)}</h1>
<p>Anki-ready flashcards generated: <strong>{len(tsv_lines)}</strong> (import <code>anki_flashcards.tsv</code> with Tab separator).</p>
{"".join(ch_html)}
<h2>Flashcard Bank</h2>
<table><thead><tr><th>Front</th><th>Back</th><th>Tags</th></tr></thead><tbody>{cards_html}</tbody></table>
</body>
</html>
"""
    html_path = out_dir / "study_guide.html"
    html_path.write_text(html_doc, encoding="utf-8")

    return {
        "anki_tsv": str(tsv_path),
        "study_guide_md": str(md_path),
        "study_guide_html": str(html_path),
        "flashcard_count": str(len(tsv_lines)),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export study guide and Anki flashcards.")
    parser.add_argument("--course", required=True, help="Path to course directory.")
    args = parser.parse_args(argv)

    result = export_study_guide(Path(args.course))
    print(f"Wrote Anki TSV ({result['flashcard_count']} cards): {result['anki_tsv']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
