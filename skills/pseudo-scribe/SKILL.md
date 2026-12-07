---
name: pseudo-scribe
description: Use when a user provides a course outline, syllabus, or uploaded documents to generate complete university lecture notes or multi-format course bundles
---

# Pseudo-Scribe Course Suite

Generate grounded course materials directly into `./` (`<Slug>.pdf`, `.docx`, `.html`, `.md`, `_Slides.pptx`, `_Anki.tsv`, `_Study_Guide.md`). Temp build files auto-delete on success.

## Intent Routing

- **Slides only (`pptx`)**: Use `lecture-slides`.
- **Flashcards / study guide only**: Use `study-pack`.
- **Book or bundle**: Follow steps 1 to 4 below. Default PDF matches original Pseudo-Scribe LaTeX typography unless directed otherwise.

## 1. One-Turn Intake and Saved Defaults

Run `python scripts/scribe.py --load-profile` first. Ask once for missing essentials:
1. Outline (text/file) and uploaded docs (optional).
2. Format(s): `pdf`, `docx`, `html`, `markdown`, `pptx`, `study-guide`, or `all`.
3. Depth: `concise`, `standard` (default), `comprehensive`.
4. Metadata: `Course Code`, `Course Title`, `Prepared by` (or omit), `University`, `Department`, `Academic Session`, `Level`.

Show saved defaults on one line; ask only for new fields/overrides. Save updates with `--save-profile`. Never fabricate placeholders (`"Course Instructor"`, `"University"`, `"TBD"`); leave omitted fields `""`.

## 2. Grounding in OS Temp (`course.json`)

1. `TEMP=$(python scripts/scribe.py --init-temp <Slug>)`
2. If uploads exist: `python scripts/scribe.py --ingest "$TEMP" --sources <paths...> --priority instructor_notes`
3. Write `"$TEMP/course.json"` (`meta`, noun-phrase `chapters`, locked `terms` + `avoid_aliases`; see [references/formats-and-ir.md](./references/formats-and-ir.md)).

## 3. Single-Agent Batched Authoring

**Do NOT spawn subagents by default** (each subagent re-pays the full system prompt and breaks caching). Follow `academic-prose` in this session:
- Batch 2 to 3 `write_file` chapter calls per turn into `"$TEMP/chNN.md"`; verify batch math in ONE `python -c` call.
- Never echo full chapter prose in chat; update `course.json` or `--merge-terms` for new terms.
- Only spawn subagents if the user explicitly requests parallel speed or for 12+ chapter books.

## 4. Verify and Build Clean Outputs

```bash
python scripts/scribe.py --build "$TEMP" --out . --formats <csv>
```
Built-in checks fail fast on em dashes, placeholders, outcome-verb titles, term conflicts, `avoid_aliases`, or broken math. Fix reported lines and re-run; temp auto-deletes on success.
