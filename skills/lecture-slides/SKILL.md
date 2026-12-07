---
name: lecture-slides
description: Use when the user wants ONLY a lecture presentation deck (.pptx) from a course outline, topic list, lecture notes, or uploaded PDF/DOCX/Markdown documents, without full textbook chapters. Not for full written lecture books or flashcard-only study packs.
metadata:
  version: 1.0.0
---

# Lecture Slides Builder (Standalone PPTX)

Distill an outline or uploaded notes directly into `./<Slug>_Slides.pptx` in the user's working directory. Skip full prose chapters completely.

`<skill-dir>` is the folder containing this `SKILL.md`; keep `cwd` in the user's folder so `--out .` writes `./<Slug>_Slides.pptx` directly.

## 1. Compact Intake

Run `python -B "<skill-dir>/scripts/build_slides.py" --load-profile` first. On bare invocation or missing inputs, ask once in one compact message and wait (never invent a sample syllabus):
- Outline, topic list, or uploaded files (`.pdf`, `.docx`, `.pptx`, `.md`, `.txt`).
- `Course Code`, `Course Title`, slide count target (default: 10 to 15 slides), and optional cover metadata (`Prepared by`, `Department`, `University`). Leave omitted fields `""`; never fabricate placeholders.

## 2. Ground in OS Temp

1. `TEMP=$(python -B "<skill-dir>/scripts/build_slides.py" --init-temp <Slug>)`
2. If files uploaded: `python -B "<skill-dir>/scripts/build_slides.py" --ingest "$TEMP" --sources <paths...> --priority instructor_notes`
3. Query focused excerpts per topic if files are large: `python -B "<skill-dir>/scripts/build_slides.py" --search "$TEMP" --query "<topic>" --max-chars 3500`

## 3. Author `$TEMP/slides.json` and Build

Write ONE `"$TEMP/slides.json"` following [references/slides-schema.md](./references/slides-schema.md):
- Lock key definitions and `avoid_aliases` in `terms` inside `slides.json`.
- Keep slides scannable in plain, direct English: max 6 bullets per slide, max 20 words per bullet, mix `two_column`, `table`, `diagram`, and `questions` slides, and add clear speaker `notes` on every slide.
- Verify worked numbers in ONE `python -c` call before writing.
- **Zero em dashes** anywhere in titles, bullets, tables, or notes.

Build directly to `--out .`:
```bash
python -B "<skill-dir>/scripts/build_slides.py" --build "$TEMP" --out .
```
If `python-pptx` is missing, instruct the user to run `pip install python-pptx`. On pass, `./<Slug>_Slides.pptx` lands in `./` and `$TEMP` deletes automatically.
