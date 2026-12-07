---
name: study-pack
description: Use when the user wants ONLY Anki flashcards (.tsv), active-recall Q&A, or a condensed exam study guide from a course outline, syllabus, or uploaded notes (.pdf, .docx, .pptx, .md). Not for full written lecture books or PowerPoint decks.
metadata:
  version: 1.0.0
---

# Study Pack Builder (Anki TSV + Revision Guide)

Distill an outline or uploaded notes directly into `./<Slug>_Anki.tsv` (3-column UTF-8 Anki import) and `./<Slug>_Study_Guide.md` in the user's working directory. Skip full textbook prose completely.

`<skill-dir>` is the folder containing this `SKILL.md`; keep `cwd` in the user's folder so `--out .` writes deliverables right there.

## 1. Compact Intake

On bare invocation or missing inputs, ask once in one compact message and wait (never invent a sample syllabus):
- Course outline, topic list, or uploaded files (`.pdf`, `.docx`, `.pptx`, `.md`, `.txt`).
- `Course Code`, `Course Title`, and optional card count target (default: 8 to 12 atomic cards per chapter). Never fabricate placeholder metadata; leave omitted fields `""`.

## 2. Ground in OS Temp

1. `TEMP=$(python -B "<skill-dir>/scripts/build_study_pack.py" --init-temp <Slug>)`
2. If files uploaded: `python -B "<skill-dir>/scripts/build_study_pack.py" --ingest "$TEMP" --sources <paths...> --priority instructor_notes`
3. Retrieve focused excerpts per topic: `python -B "<skill-dir>/scripts/build_study_pack.py" --search "$TEMP" --query "<topic>" --max-chars 3500`

## 3. Author `$TEMP/study_pack.json` and Build

Write ONE `"$TEMP/study_pack.json"` following [references/study-pack-schema.md](./references/study-pack-schema.md):
- Lock instructor definitions, exact symbols, and `avoid_aliases` inside `terms`.
- Write atomic cards in plain, easy-to-understand English (one testable fact, formula, or comparison per card) with `front`, `back`, and hierarchical `tags` (e.g., `CSC301::Ch01`).
- Verify numerical answers in ONE `python -c` call before writing.
- **Zero em dashes** anywhere in takeaways, self-test Q&A, or flashcards.

Build directly to `--out .` (add `--html` if printable HTML is also desired):
```bash
python -B "<skill-dir>/scripts/build_study_pack.py" --build "$TEMP" --out .
```
On pass, `<Slug>_Anki.tsv` and `<Slug>_Study_Guide.md` land in `./` and `$TEMP` deletes automatically.
