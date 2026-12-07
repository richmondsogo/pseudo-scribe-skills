---
name: pseudo-scribe
description: Use when the user provides a course outline, syllabus, curriculum, or uploaded materials (.pdf, .docx, .pptx, .md, .txt) to generate university lecture notes, a textbook, or multi-format course bundles (PDF, DOCX, HTML, Markdown, plus optional slides or Anki). Not for slide-only or flashcard-only requests.
metadata:
  version: 1.0.0
---

# Pseudo-Scribe Course Suite

Generate grounded course materials into `./` (`<Slug>.pdf`, `.docx`, `.html`, `.md`, `_Slides.pptx`, `_Anki.tsv`, `_Study_Guide.md`). Temp files auto-delete on success. `<skill-dir>` is this `SKILL.md` folder; keep `cwd` in the user's directory.

## Intent Routing

- **Slides only (`pptx`)**: Use `lecture-slides`.
- **Flashcards / study guide only**: Use `study-pack`.
- **Book or bundle**: Follow steps 1 to 4. Default PDF keeps original Pseudo-Scribe LaTeX typography unless directed otherwise.

## 1. One-Turn Intake and Saved Defaults

Run `python -B "<skill-dir>/scripts/scribe.py" --load-profile`. On bare invocation with no syllabus, ask once for missing inputs and wait (never invent a syllabus):
1. Outline (text/file) and uploaded docs (optional).
2. Format(s): `pdf`, `docx`, `html`, `markdown`, `pptx`, `study-guide`, or `all`.
3. Depth: `concise`, `standard` (default), `comprehensive`.
4. Metadata: `Course Code`, `Course Title`, `Prepared by` (or omit), `University`, `Department`, `Academic Session`, `Level`.

Show saved defaults on one line; ask only for new fields/overrides. Persist updates via `--save-profile`. Never fabricate placeholders (`"Course Instructor"`, `"University"`, `"TBD"`); leave omitted fields `""`.

## 2. Grounding in OS Temp (`course.json`)

1. `TEMP=$(python -B "<skill-dir>/scripts/scribe.py" --init-temp <Slug>)`
2. If uploads exist: `python -B "<skill-dir>/scripts/scribe.py" --ingest "$TEMP" --sources <paths...> --priority instructor_notes`
3. Write `"$TEMP/course.json"` (`meta`, noun-phrase `chapters`, locked `terms` + `avoid_aliases`; see [references/formats-and-ir.md](./references/formats-and-ir.md)).

## 3. Single-Agent Batched Authoring

**Do NOT spawn subagents by default** (multiplies system prompts and breaks caching). Follow `academic-prose`: batch 2-3 `write_file` chapter writes per turn into `"$TEMP/chNN.md"`, verify batch math in ONE `python -c` call, never echo prose in chat. Spawn subagents only for explicit speed requests or 12+ chapters.

## 4. Verify and Build Clean Outputs

```bash
python -B "<skill-dir>/scripts/scribe.py" --build "$TEMP" --out . --formats <csv>
```
Gate blocks em dashes, placeholders, outcome-verb titles, conflicts, `avoid_aliases`, or bad math. If `pdflatex` is missing, export `html` for print-to-PDF; if `python-docx`/`python-pptx` is missing, show `pip install python-docx python-pptx`.
