---
name: lecture-slides
description: Use when a user wants ONLY a lecture presentation deck (PPTX) from a course outline, topic list, or uploaded notes without full textbook chapters
---

# Lecture Slides Builder (Standalone PPTX)

Distill any outline or uploaded material directly into a crisp 16:9 presentation deck (`./<Slug>_Slides.pptx`) in the user's working directory. Never waste tokens writing full prose chapters first.

## 1. Compact Intake

Check `python scripts/build_slides.py --load-profile` first. Ask once in one compact message for anything missing:
- Outline, topics, or uploaded files (`.pdf`, `.docx`, `.pptx`, `.md`, `.txt`).
- `Course Code`, `Course Title`, slide count target (default: 10 to 15 slides), and optional cover metadata (`Prepared by`, `Department`, `University`). Leave omitted fields `""`; never fabricate placeholders.

## 2. Ground in OS Temp

1. `TEMP=$(python scripts/build_slides.py --init-temp <Slug>)`
2. If files uploaded: `python scripts/build_slides.py --ingest "$TEMP" --sources <paths...> --priority instructor_notes`
3. Query focused excerpts per topic if files are large: `python scripts/build_slides.py --search "$TEMP" --query "<topic>" --max-chars 3500`

## 3. Author `$TEMP/slides.json` and Build

Write ONE `"$TEMP/slides.json"` following [references/slides-schema.md](./references/slides-schema.md):
- Lock key definitions and `avoid_aliases` in `terms` inside `slides.json`.
- Keep slides scannable in plain, direct English: max 6 bullets per slide, max 20 words per bullet, use `two_column`, `table`, `diagram`, and `questions` slides to break monotony, and include clear speaker `notes` on every slide.
- Verify any worked numbers with Python before writing.
- **Zero em dashes** anywhere in titles, bullets, tables, or notes.

Build directly to `--out .`:
```bash
python scripts/build_slides.py --build "$TEMP" --out .
```
On pass, `./<Slug>_Slides.pptx` lands in the current folder and `$TEMP` deletes automatically.
