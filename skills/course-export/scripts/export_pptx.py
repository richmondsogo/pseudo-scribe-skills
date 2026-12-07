#!/usr/bin/env python3
"""Export slides.json (or canonical chapter drafts) to a 16:9 styled academic PPTX deck."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from ir_parser import CodeBlock, Heading, ListBlock, Paragraph, Table, load_course_context  # noqa: E402


def _truncate_words(text: str, max_words: int = 20) -> str:
    words = text.strip().split()
    if len(words) <= max_words:
        return " ".join(words)
    return " ".join(words[:max_words]) + "..."


def _synthesize_slides_from_chapters(course_dir: Path) -> dict[str, Any]:
    """Build structured slides data deterministically from canonical chapter drafts."""
    ctx = load_course_context(course_dir)
    if not ctx.chapters:
        raise RuntimeError(f"Neither slides.json nor chapter drafts found in {course_dir}")

    course_code = ctx.profile.get("course code", ctx.outline.get("course_code", ""))
    course_title = ctx.profile.get("course title", ctx.outline.get("course_title", "Course Lecture Notes"))
    department = ctx.profile.get("department", ctx.outline.get("department", ""))
    university = ctx.profile.get("university", ctx.outline.get("university", ""))
    prepared_by = ctx.profile.get("prepared by", ctx.outline.get("prepared_by", ""))

    slides: list[dict[str, Any]] = []
    for ch in ctx.chapters:
        slides.append(
            {
                "type": "section",
                "title": f"Chapter {ch.number}: {ch.title}",
                "subtitle": ch.topic or "Core Concepts and Applications",
                "notes": f"Introduce Chapter {ch.number}: {ch.title}.",
            }
        )
        current_title = ch.title
        bullets: list[str] = []
        for block in ch.blocks:
            if isinstance(block, Heading):
                if bullets:
                    slides.append(
                        {
                            "type": "bullets",
                            "title": current_title,
                            "bullets": bullets[:5],
                            "notes": f"Key points for {current_title}.",
                        }
                    )
                    bullets = []
                current_title = block.text
            elif isinstance(block, Paragraph):
                first_sentence = block.text.split(". ")[0].strip()
                if first_sentence:
                    bullets.append(_truncate_words(first_sentence, 20))
            elif isinstance(block, ListBlock):
                for item in block.items[:4]:
                    bullets.append(_truncate_words(item, 20))
            elif isinstance(block, Table):
                slides.append(
                    {
                        "type": "table",
                        "title": current_title,
                        "headers": block.headers,
                        "rows": block.rows[:6],
                        "notes": f"Compare concepts in {current_title}.",
                    }
                )
            elif isinstance(block, CodeBlock) and block.is_diagram:
                slides.append(
                    {
                        "type": "diagram",
                        "title": f"Architecture: {current_title}",
                        "diagram": block.content,
                        "notes": "Walk through the system diagram step by step.",
                    }
                )
        if bullets:
            is_tq = current_title.strip().lower() == "tutorial questions"
            slides.append(
                {
                    "type": "questions" if is_tq else "bullets",
                    "title": f"Chapter {ch.number}: {current_title}" if is_tq else current_title,
                    "questions" if is_tq else "bullets": bullets[:6],
                    "notes": "Review and discuss with students.",
                }
            )

    return {
        "title": course_title,
        "subtitle": f"{course_code} Lecture Deck".strip(),
        "metadata": " | ".join(p for p in (department, university, prepared_by) if p),
        "slides": slides,
    }


def export_pptx(course_dir: Path) -> Path:
    """Render slides.json (or synthesized chapter slides) to <course_dir>/exports/slides.pptx."""
    try:
        from pptx import Presentation  # type: ignore
        from pptx.dml.color import RGBColor  # type: ignore
        from pptx.enum.shapes import MSO_SHAPE  # type: ignore
        from pptx.enum.text import PP_ALIGN  # type: ignore
        from pptx.util import Inches, Pt  # type: ignore
    except ImportError as exc:
        raise RuntimeError("python-pptx is required for PPTX export (`pip install python-pptx`).") from exc

    slides_json_path = course_dir / "slides.json"
    if slides_json_path.exists():
        deck = json.loads(slides_json_path.read_text(encoding="utf-8"))
    else:
        deck = _synthesize_slides_from_chapters(course_dir)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    NAVY = RGBColor(0x1B, 0x36, 0x5D)
    SLATE = RGBColor(0x1E, 0x29, 0x3B)
    MUTED = RGBColor(0x47, 0x55, 0x69)
    ACCENT = RGBColor(0xD9, 0x77, 0x06)
    LIGHT_BG = RGBColor(0xF8, 0xFA, 0xFC)
    WHITE = RGBColor(0xFF, 0xFF, 0xFF)

    def add_run(
        paragraph: Any,
        text: str,
        size_pt: int,
        color: Any,
        bold: bool = False,
        font_name: str = "Calibri",
    ) -> Any:
        run = paragraph.add_run()
        run.text = text
        run.font.name = font_name
        run.font.size = Pt(size_pt)
        run.font.bold = bold
        run.font.color.rgb = color
        return run

    def add_header(slide: Any, title: str, slide_num: int) -> None:
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
        bar.fill.solid()
        bar.fill.fore_color.rgb = NAVY
        bar.line.fill.background()

        accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(1.05), Inches(13.333), Inches(0.06))
        accent.fill.solid()
        accent.fill.fore_color.rgb = ACCENT
        accent.line.fill.background()

        tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.18), Inches(11.5), Inches(0.75))
        tf = tb.text_frame
        tf.word_wrap = True
        add_run(tf.paragraphs[0], title, 24, WHITE, bold=True)

        num_box = slide.shapes.add_textbox(Inches(12.2), Inches(6.95), Inches(0.8), Inches(0.35))
        np = num_box.text_frame.paragraphs[0]
        np.alignment = PP_ALIGN.RIGHT
        add_run(np, str(slide_num), 11, MUTED)

    # Cover Slide
    cover = prs.slides.add_slide(blank_layout)
    bg = cover.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()

    stripe = cover.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.9), Inches(2.2), Inches(1.4), Inches(0.08))
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = ACCENT
    stripe.line.fill.background()

    title_box = cover.shapes.add_textbox(Inches(0.9), Inches(2.5), Inches(11.4), Inches(2.4))
    ttf = title_box.text_frame
    ttf.word_wrap = True
    cover_title = deck.get("title") or deck.get("course_title") or "Course Lecture Slides"
    add_run(ttf.paragraphs[0], str(cover_title), 40, WHITE, bold=True)

    if deck.get("subtitle"):
        sp = ttf.add_paragraph()
        sp.space_before = Pt(14)
        add_run(sp, str(deck["subtitle"]), 20, RGBColor(0xCB, 0xD5, 0xE1))

    if deck.get("metadata"):
        mp = ttf.add_paragraph()
        mp.space_before = Pt(18)
        add_run(mp, str(deck["metadata"]), 14, RGBColor(0x94, 0xA3, 0xB8))

    # Content Slides
    for idx, sdata in enumerate(deck.get("slides", []), start=2):
        stype = str(sdata.get("type") or "bullets").lower()
        stitle = str(sdata.get("title") or f"Slide {idx}")
        slide = prs.slides.add_slide(blank_layout)

        if stype == "section":
            sbg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
            sbg.fill.solid()
            sbg.fill.fore_color.rgb = LIGHT_BG
            sbg.line.fill.background()

            left_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.35), Inches(7.5))
            left_bar.fill.solid()
            left_bar.fill.fore_color.rgb = NAVY
            left_bar.line.fill.background()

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
                for col_idx, col_key in enumerate(("left", "right")):
                    col_data = sdata.get(col_key, {})
                    x_pos = Inches(0.65 if col_idx == 0 else 6.85)
                    box = slide.shapes.add_textbox(x_pos, Inches(1.45), Inches(5.8), Inches(5.3))
                    tf = box.text_frame
                    tf.word_wrap = True
                    col_title = col_data.get("heading") if isinstance(col_data, dict) else ""
                    col_items = col_data.get("bullets", []) if isinstance(col_data, dict) else list(col_data or [])
                    if col_title:
                        add_run(tf.paragraphs[0], str(col_title), 20, NAVY, bold=True)
                    for b_i, item in enumerate(col_items[:6]):
                        bp = tf.paragraphs[0] if (b_i == 0 and not col_title) else tf.add_paragraph()
                        bp.space_before = Pt(8)
                        add_run(bp, f"• {item}", 17, SLATE)

            elif stype == "table" and sdata.get("headers"):
                headers = list(sdata["headers"])
                rows = list(sdata.get("rows", []))[:7]
                cols_count = max(1, len(headers))
                tbl_shape = slide.shapes.add_table(
                    1 + len(rows), cols_count, Inches(0.65), Inches(1.45), Inches(12.0), Inches(0.55 * (1 + len(rows)))
                )
                tbl = tbl_shape.table
                for c_i, h in enumerate(headers):
                    cell = tbl.cell(0, c_i)
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = NAVY
                    add_run(cell.text_frame.paragraphs[0], str(h), 14, WHITE, bold=True)
                for r_i, row in enumerate(rows, start=1):
                    for c_i in range(cols_count):
                        val = str(row[c_i]) if c_i < len(row) else ""
                        cell = tbl.cell(r_i, c_i)
                        cell.fill.solid()
                        cell.fill.fore_color.rgb = LIGHT_BG if r_i % 2 == 0 else WHITE
                        add_run(cell.text_frame.paragraphs[0], val, 13, SLATE)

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

        slide_notes = sdata.get("notes") or sdata.get("speaker_notes")
        if slide_notes:
            notes_slide = slide.notes_slide
            notes_slide.notes_text_frame.text = str(slide_notes)

    out_path = course_dir / "exports" / "slides.pptx"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_path))
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export course slides to PPTX.")
    parser.add_argument("--course", required=True, help="Path to course directory.")
    args = parser.parse_args(argv)

    out_path = export_pptx(Path(args.course))
    print(f"Wrote PPTX: {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
