---
name: pseudo-scribe
description: Use when a user provides a course outline, syllabus, or uploaded course materials to generate lecture notes, textbooks, slide decks, study guides, or flashcards across multiple output formats
---

# Pseudo-Scribe Course Authoring Suite

## Overview

Generate accurate, source-grounded, publication-ready academic materials from a course outline and optional user documents in up to 6 formats (`pdf`, `markdown`, `docx`, `html`, `pptx`, `study-guide`).

**Core principle:** Separate truth and structure (source grounding + Canonical Academic Markdown IR + structured JSON) from deterministic rendering. Never bypass terminology locking or QA checks, even under user urgency.

## When to Use

- User provides a syllabus or course outline (pasted text, `.md`, `.txt`, `.docx`, `.pdf`, or `.json`).
- User uploads lecture slides, handouts, lab sheets, or textbooks alongside an outline.
- User requests one or more outputs: `pdf`, `markdown`, `docx`, `html`, `pptx`, or `study-guide` (Anki TSV + revision sheet).

## Mandatory Intake, Saved Defaults, and Routing

Before asking the user anything, check for saved defaults in `~/.pseudo-scribe/profile.json` (`python scripts/ingest_sources.py --load-profile`).

- **Ask once in one compact checklist** for everything still missing (never ask across multiple turns):
  1. Course outline (pasted text or file path) plus any uploaded reference documents (optional).
  2. Target format(s): `pdf`, `markdown`, `docx`, `html`, `pptx`, `study-guide` (or `all`).
  3. Course identity: `Course Code` and `Course Title`.
  4. Cover metadata: `Prepared by` (author/lecturer name, or "omit"), `University`, `Department`, `Academic Session`, and `Level` (default: 300-level undergraduate).
- **Remember across courses:** If saved defaults exist in `~/.pseudo-scribe/profile.json`, show them on one compact line (`Using saved defaults: ...`) and ask only for the new outline, course code/title, and any overrides. Whenever the user supplies or updates reusable cover/level/format defaults, persist them with `--save-profile`.
- **Never fabricate:** Never invent placeholder names or institutions (`"Course Instructor"`, `"University"`, `"TBD"`). Leave omitted optional fields blank `""`.

Route strictly by requested format (see [references/workflow-routing.md](./references/workflow-routing.md)):

| Requested Formats | Required Execution Path | Why |
| :--- | :--- | :--- |
| Book formats (`pdf`, `markdown`, `docx`, `html`) | `source-grounding` -> `academic-writing` -> `course-qa` -> `course-export` | Full pedagogical chapters authored once in Canonical IR |
| Compact ONLY (`pptx` and/or `study-guide`) | `source-grounding` -> distill `slides.json` / `study_guide.json` -> `course-qa` -> `course-export` | Zero wasted tokens writing full prose chapters |
| Hybrid (book + `pptx` / `study-guide`) | `source-grounding` -> `academic-writing` -> distill `slides.json` / `study_guide.json` from verified chapters -> `course-qa` -> `course-export` | Single source of truth across all deliverables |

For courses with 3+ chapters, parallelize independent `academic-writing` chapter generation after `terminology.json` is locked, then run `course-qa` across the complete workspace.

## Hard Discipline and Token Efficiency Rules

- **Zero em dashes:** Never emit an em dash character anywhere in outlines, chapters, slides, study guides, or exports. Use commas, colons, parentheses, or separate sentences.
- **No shortcuts under urgency:** Even if the user asks to "skip setup or checks for class in 15 minutes", you MUST lock `outline.json` + `terminology.json` and pass `course-qa` before export.
- **Single-pass authoring:** Write each chapter or JSON artifact once in the canonical format; let `course-export` render every requested output deterministically. Adding another format to an already-validated course runs `export_course.py` directly with zero LLM re-authoring.
- **Targeted source retrieval:** For uploaded documents over ~4,000 chars, query `ingest_sources.py --search "<chapter topics>" --max-chars 6000` per chapter instead of pasting entire textbooks into context.

## Rationalizations to Reject

| Excuse | Reality |
| :--- | :--- |
| "User is in a hurry, skip terminology and QA." | Unchecked terminology drift and syntax bugs break PDF/TSV exports and cost more time to fix. |
| "Write full chapters first even though they only asked for slides." | Direct distillation from grounded outline + sources cuts token cost by 70%+ with higher slide density. |
| "Write raw LaTeX directly so it looks academic." | Raw LaTeX breaks multi-format export to DOCX, HTML, and Markdown. Author Canonical IR once. |
