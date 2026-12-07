#!/usr/bin/env python3
"""Deterministic quality, hygiene, and structural validator for course workspaces."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

EM_DASH = "\u2014"
LEARNING_OUTCOME_VERBS = (
    "discuss",
    "analyse",
    "analyze",
    "differentiate",
    "enumerate",
    "describe",
    "explain",
    "understand",
    "evaluate",
    "apply",
    "implement",
    "identify",
    "list",
)
FILLER_PATTERNS = (
    re.compile(r"\bin this section\b", re.IGNORECASE),
    re.compile(r"\bwe shall now\b", re.IGNORECASE),
    re.compile(r"\blet'?s dive into\b", re.IGNORECASE),
    re.compile(r"\bit is worth noting\b", re.IGNORECASE),
    re.compile(r"\bin today'?s fast-paced\b", re.IGNORECASE),
)
REFUSAL_MARKERS = (
    "user safety:",
    "i can't help",
    "i cannot help",
    "i am unable",
    "i'm unable",
    "as an ai",
    "cannot assist",
    "can't assist",
)
FORBIDDEN_RAW_TAGS = (
    "[CHAPTER]",
    "[/CHAPTER]",
    "[TERMINOLOGY]",
    "[/TERMINOLOGY]",
    "\\documentclass",
    "\\begin{document}",
)


def _strip_frontmatter(text: str) -> str:
    """Strip optional YAML frontmatter block from markdown text."""
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                return "\n".join(lines[idx + 1 :]).lstrip("\n")
    return text


def _split_fenced_segments(text: str) -> list[tuple[bool, int, str]]:
    """Split text into (in_fence, start_line_no, line_text) entries."""
    result: list[tuple[bool, int, str]] = []
    in_fence = False
    for line_no, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            result.append((True, line_no, line))
            in_fence = not in_fence
            continue
        result.append((in_fence, line_no, line))
    return result


def _count_unescaped_dollars(line: str) -> tuple[int, int]:
    """Count display $$ and inline $ tokens in a single line outside code spans."""
    cleaned = re.sub(r"`[^`]*`", "", line)
    cleaned = cleaned.replace(r"\$", "")
    display_count = cleaned.count("$$")
    cleaned = cleaned.replace("$$", "")
    inline_count = cleaned.count("$")
    return display_count, inline_count


def _validate_chapter_file(
    chapter_num: int,
    draft_path: Path,
    min_words: int,
    strict: bool,
) -> tuple[list[str], list[str], dict[str, Any]]:
    """Validate one Canonical Academic Markdown IR chapter draft."""
    critical: list[str] = []
    warnings: list[str] = []

    raw = draft_path.read_text(encoding="utf-8")
    if EM_DASH in raw:
        # Report exact line numbers containing em dashes outside fenced code blocks
        for in_fence, line_no, line in _split_fenced_segments(raw):
            if not in_fence and EM_DASH in line:
                critical.append(f"{draft_path.name}:{line_no}: Em dash character found in prose.")

    body = _strip_frontmatter(raw).strip()
    if not body:
        critical.append(f"{draft_path.name}: Chapter body is empty.")
        return critical, warnings, {"words": 0}

    for marker in FORBIDDEN_RAW_TAGS:
        if marker in body:
            critical.append(f"{draft_path.name}: Forbidden raw delimiter or LaTeX preamble '{marker}' found.")

    low = body.lower()
    for refusal in REFUSAL_MARKERS:
        if refusal in low:
            critical.append(f"{draft_path.name}: Refusal marker '{refusal}' detected.")

    first_non_empty = next((ln.strip() for ln in body.splitlines() if ln.strip()), "")
    if not first_non_empty.startswith("## "):
        critical.append(
            f"{draft_path.name}: Must begin directly with an unnumbered '##' section heading (found: '{first_non_empty[:40]}')."
        )

    in_fence = False
    fence_lang = ""
    display_dollar_total = 0
    inline_dollar_total = 0
    prose_lines: list[str] = []

    for line_no, line in enumerate(body.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            if not in_fence:
                in_fence = True
                fence_lang = stripped[3:].strip().lower()
            else:
                in_fence = False
                fence_lang = ""
            continue

        if in_fence:
            if fence_lang in {"", "ascii", "text", "diagram"} and len(line) > 78:
                msg = f"{draft_path.name}:{line_no}: Diagram/code line is {len(line)} chars (> 78 limit for PDF verbatim)."
                if strict:
                    critical.append(msg)
                else:
                    warnings.append(msg)
            continue

        prose_lines.append(line)
        if " -- " in line and not stripped.startswith("|"):
            warnings.append(f"{draft_path.name}:{line_no}: Double-hyphen prose dash ' -- ' detected.")

        d_cnt, i_cnt = _count_unescaped_dollars(line)
        display_dollar_total += d_cnt
        inline_dollar_total += i_cnt

        for pattern in FILLER_PATTERNS:
            if pattern.search(line):
                warnings.append(f"{draft_path.name}:{line_no}: Conversational filler matched '{pattern.pattern}'.")

        if re.match(r"^#{2,4}\s+\d+(?:\.\d+)*[\.\s]", stripped):
            warnings.append(
                f"{draft_path.name}:{line_no}: Manual section number in heading '{stripped[:50]}' (use unnumbered headings)."
            )

    if in_fence:
        critical.append(f"{draft_path.name}: Unclosed fenced code/diagram block.")
    if display_dollar_total % 2 != 0:
        critical.append(f"{draft_path.name}: Unbalanced display math '$$' delimiter.")
    if inline_dollar_total % 2 != 0:
        critical.append(f"{draft_path.name}: Unbalanced inline math '$' delimiter.")

    prose_text = "\n".join(prose_lines)
    words = len(re.findall(r"\b\w+\b", prose_text))
    if words < min_words:
        critical.append(f"{draft_path.name}: Chapter prose too short ({words} words < minimum {min_words}).")

    # Tutorial questions check
    tq_match = re.search(r"^##\s+Tutorial Questions\s*$([\s\S]*)$", body, flags=re.MULTILINE)
    if not tq_match:
        critical.append(f"{draft_path.name}: Missing '## Tutorial Questions' section.")
        question_count = 0
    else:
        tq_block = tq_match.group(1)
        question_count = len(re.findall(r"^\d+\.\s+", tq_block, flags=re.MULTILINE))
        if question_count < 6 or question_count > 8:
            msg = f"{draft_path.name}: Expected 6 to 8 numbered tutorial questions, found {question_count}."
            if question_count < 4:
                critical.append(msg)
            else:
                warnings.append(msg)

    return critical, warnings, {"chapter": chapter_num, "words": words, "tutorial_questions": question_count}


def _validate_slides_json(slides_path: Path, strict: bool) -> tuple[list[str], list[str], dict[str, Any]]:
    """Validate structured slides.json deck."""
    critical: list[str] = []
    warnings: list[str] = []
    raw = slides_path.read_text(encoding="utf-8")
    if EM_DASH in raw:
        critical.append("slides.json: Contains forbidden em dash character.")

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        critical.append(f"slides.json: Invalid JSON ({exc}).")
        return critical, warnings, {}

    slides = data.get("slides")
    if not isinstance(slides, list) or not slides:
        critical.append("slides.json: Missing or empty 'slides' array.")
        return critical, warnings, {"slide_count": 0}

    for idx, slide in enumerate(slides, start=1):
        if not isinstance(slide, dict):
            critical.append(f"slides.json: Slide {idx} is not an object.")
            continue
        if not str(slide.get("title") or "").strip():
            critical.append(f"slides.json: Slide {idx} is missing a 'title'.")
        bullets = slide.get("bullets") or []
        if isinstance(bullets, list):
            if len(bullets) > 6:
                msg = f"slides.json: Slide {idx} has {len(bullets)} bullets (max 6)."
                (critical if strict else warnings).append(msg)
            for b_idx, bullet in enumerate(bullets, start=1):
                word_count = len(str(bullet).split())
                if word_count > 22:
                    warnings.append(
                        f"slides.json: Slide {idx} bullet {b_idx} has {word_count} words (> 22 word slide conciseness limit)."
                    )
    return critical, warnings, {"slide_count": len(slides)}


def _validate_study_guide_json(sg_path: Path) -> tuple[list[str], list[str], dict[str, Any]]:
    """Validate structured study_guide.json."""
    critical: list[str] = []
    warnings: list[str] = []
    raw = sg_path.read_text(encoding="utf-8")
    if EM_DASH in raw:
        critical.append("study_guide.json: Contains forbidden em dash character.")

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        critical.append(f"study_guide.json: Invalid JSON ({exc}).")
        return critical, warnings, {}

    cards = data.get("flashcards", [])
    if not isinstance(cards, list) or not cards:
        critical.append("study_guide.json: Missing or empty 'flashcards' array.")
        return critical, warnings, {"flashcards": 0}

    for idx, card in enumerate(cards, start=1):
        if not isinstance(card, dict):
            critical.append(f"study_guide.json: Flashcard {idx} is not an object.")
            continue
        for req in ("front", "back", "tags"):
            val = card.get(req)
            if not val or (isinstance(val, str) and not val.strip()):
                critical.append(f"study_guide.json: Flashcard {idx} missing required field '{req}'.")
    return critical, warnings, {"flashcards": len(cards)}


def validate_course(
    course_dir: Path,
    mode: str = "all",
    min_words: int = 400,
    strict: bool = False,
) -> dict[str, Any]:
    """Run deterministic validation across course artifacts and write validation_report.json."""
    critical: list[str] = []
    warnings: list[str] = []
    stats: dict[str, Any] = {"chapters": []}

    outline_path = course_dir / "outline.json"
    if not outline_path.exists():
        critical.append("Missing outline.json in course directory.")
        outline: dict[str, Any] = {"chapters": []}
    else:
        outline_raw = outline_path.read_text(encoding="utf-8")
        if EM_DASH in outline_raw:
            critical.append("outline.json: Contains forbidden em dash character.")
        outline = json.loads(outline_raw)

    chapters = outline.get("chapters", [])
    if not chapters:
        critical.append("outline.json: No chapters defined.")

    for ch in chapters:
        title = str(ch.get("title") or "").strip()
        first_word = title.split()[0].lower() if title else ""
        if first_word in LEARNING_OUTCOME_VERBS:
            critical.append(
                f"outline.json: Chapter {ch.get('number')} title '{title}' starts with learning-outcome verb '{first_word}'."
            )

    term_path = course_dir / "terminology.json"
    if not term_path.exists():
        critical.append("Missing terminology.json in course directory.")
    else:
        term_raw = term_path.read_text(encoding="utf-8")
        if EM_DASH in term_raw:
            critical.append("terminology.json: Contains forbidden em dash character.")
        term_data = json.loads(term_raw)
        if not isinstance(term_data.get("terms"), dict):
            critical.append("terminology.json: Must contain a 'terms' object.")
        conflicts = term_data.get("conflicts", [])
        if conflicts:
            warnings.append(f"terminology.json: {len(conflicts)} unresolved terminology conflict(s) recorded.")
        stats["terms_count"] = len(term_data.get("terms", {}))

    if mode in ("book", "all"):
        drafts_dir = course_dir / "drafts"
        for ch in chapters:
            num = int(ch["number"])
            draft_path = drafts_dir / f"ch{num:02d}.md"
            if not draft_path.exists():
                if (
                    mode == "book"
                    or not (course_dir / "slides.json").exists()
                    and not (course_dir / "study_guide.json").exists()
                ):
                    critical.append(f"Missing chapter draft: drafts/ch{num:02d}.md")
                continue
            ch_crit, ch_warn, ch_stats = _validate_chapter_file(num, draft_path, min_words=min_words, strict=strict)
            critical.extend(ch_crit)
            warnings.extend(ch_warn)
            stats["chapters"].append(ch_stats)

    slides_path = course_dir / "slides.json"
    if mode in ("slides", "all") and (slides_path.exists() or mode == "slides"):
        if not slides_path.exists():
            critical.append("Missing slides.json for slides mode.")
        else:
            s_crit, s_warn, s_stats = _validate_slides_json(slides_path, strict=strict)
            critical.extend(s_crit)
            warnings.extend(s_warn)
            stats.update(s_stats)

    sg_path = course_dir / "study_guide.json"
    if mode in ("study-guide", "all") and (sg_path.exists() or mode == "study-guide"):
        if not sg_path.exists():
            critical.append("Missing study_guide.json for study-guide mode.")
        else:
            g_crit, g_warn, g_stats = _validate_study_guide_json(sg_path)
            critical.extend(g_crit)
            warnings.extend(g_warn)
            stats.update(g_stats)

    if strict and warnings:
        critical.extend([f"[strict] {w}" for w in warnings])

    status = "PASS" if not critical else "FAIL"
    report = {
        "status": status,
        "critical_issues": critical,
        "warnings": warnings,
        "stats": stats,
    }
    final_dir = course_dir / "final"
    final_dir.mkdir(parents=True, exist_ok=True)
    (final_dir / "validation_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate a Pseudo-Scribe course workspace.")
    parser.add_argument("--course", required=True, help="Path to the course workspace directory.")
    parser.add_argument(
        "--mode",
        default="all",
        choices=("book", "slides", "study-guide", "all"),
        help="Validation mode based on requested output formats.",
    )
    parser.add_argument("--min-words", type=int, default=400, help="Minimum prose word count per chapter.")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as critical failures.")
    args = parser.parse_args(argv)

    report = validate_course(Path(args.course), mode=args.mode, min_words=args.min_words, strict=args.strict)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
