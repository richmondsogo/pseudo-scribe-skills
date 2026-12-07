---
name: pseudo-scribe
description: Use when a user provides a course outline, syllabus, or uploaded documents to generate complete university lecture notes or multi-format course bundles
---

# Pseudo-Scribe Course Suite

Generate accurate, source-grounded course materials and drop clean deliverables directly in the user's working directory (`./CSC305_Networks.pdf`, `.docx`, `.html`, `.md`, `_Slides.pptx`, `_Anki.tsv`, `_Study_Guide.md`). Intermediate files live in OS temp and delete automatically on success.

## Intent Routing

- **Slides only (`pptx`)**: Switch to `lecture-slides` (skip prose chapters).
- **Flashcards / study guide only**: Switch to `study-pack` (skip prose chapters).
- **Book or bundle (`pdf`, `docx`, `html`, `markdown`, or multi-format)**: Run the lean workflow below. Default PDF uses the original Pseudo-Scribe LaTeX book typography unless the user requests another style.

## 1. One-Turn Intake and Saved Defaults

Run `python scripts/scribe.py --load-profile` first. Ask once in one compact checklist for anything missing:
1. Outline (text or file) plus uploaded documents (optional).
2. Output format(s): `pdf`, `docx`, `html`, `markdown`, `pptx`, `study-guide`, or `all`.
3. Depth: `concise`, `standard` (default), or `comprehensive`.
4. Cover metadata: `Course Code`, `Course Title`, `Prepared by` (author name or omit), `University`, `Department`, `Academic Session`, `Level`.

Show saved defaults on one line; ask only for new course fields/overrides. Persist updated defaults with `python scripts/scribe.py --save-profile ...`. Never fabricate placeholder names (`"Course Instructor"`, `"University"`, `"TBD"`); leave omitted fields `""`.

## 2. Grounding in OS Temp (`course.json`)

1. `TEMP=$(python scripts/scribe.py --init-temp <Slug>)`
2. If files uploaded: `python scripts/scribe.py --ingest "$TEMP" --sources <paths...> --priority instructor_notes`
3. Write one `"$TEMP/course.json"` (`meta`, noun-phrase `chapters`, locked `terms` with `avoid_aliases`; see [references/formats-and-ir.md](./references/formats-and-ir.md)).

## 3. Token-Lean Parallel Authoring

Follow `academic-prose` rules. For 3+ chapters, spawn fresh subagents (1-2 chapters each) passing ONLY `course.json` + chapter `--search` excerpt (`--max-chars 3500`). Each subagent writes `chNN.md` into `"$TEMP"` and replies with a 1-line summary (do not echo prose in chat). Merge any new terms via `--merge-terms`.

## 4. Verify and Build Clean Outputs

```bash
python scripts/scribe.py --build "$TEMP" --out . --formats <csv>
```
Built-in checks fail fast on em dashes, placeholders, outcome-verb titles, term conflicts, `avoid_aliases` drift, or broken math. Fix reported lines and re-run; temp auto-deletes on success.
