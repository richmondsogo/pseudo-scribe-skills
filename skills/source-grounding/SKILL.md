---
name: source-grounding
description: Use when parsing a messy course outline, ingesting uploaded PDF/DOCX/PPTX/Markdown documents, or building and locking a canonical course terminology registry before writing content
---

# Source Grounding and Terminology Locking

## Overview

Transform raw syllabi and uploaded documents into structured, deterministic course ground truth (`course_profile.md`, `outline.json`, `sources/manifest.json`, and `terminology.json`) before any chapter, slide, or flashcard is drafted.

**Core principle:** Uploaded instructor materials override textbook phrasing, and both override general LLM consensus. Lock canonical definitions first so later chapters never drift.

## Mandatory Steps

1. **Load or save reusable defaults (optional):**
   ```bash
   python scripts/ingest_sources.py --load-profile
   python scripts/ingest_sources.py --save-profile --prepared-by "<Name>" --university "<School>" --department "<Dept>" --academic-session "<Session>" --level "<Level>"
   ```

2. **Ingest uploaded documents (if any):**
   Run the bundled extractor script via interpreter:
   ```bash
   python scripts/ingest_sources.py --course courses/<COURSE_ID> --sources <path1> [<path2> ...] --priority instructor_notes
   ```
   Pass `--outline <outline_path>` if the outline itself is a `.pdf`, `.docx`, `.md`, or `.txt` file. Read `sources/manifest.json`, and query targeted excerpts per chapter with `--search "<keywords>" --max-chars 6000` to save tokens on large files.

3. **Normalize outline into `outline.json`:**
   Apply [references/outline-rules.md](./references/outline-rules.md). Every chapter `title` MUST be a concise noun phrase (e.g., `"TCP Congestion Control"`), never a learning-outcome verb phrase (never `"Discuss TCP congestion control"`).

4. **Write `course_profile.md` (Never Fabricate):**
   Record `Course Code`, `Course Title`, `University`, `Department`, `Academic Session`, `Level`, `Prepared by`, plus `## Style Rules` (zero em dashes, clear academic prose, consistent terminology). Use values supplied by the user or saved profile; leave omitted optional fields blank `""` and NEVER write placeholders like `"Course Instructor"`, `"University"`, or `"TBD"`.

5. **Seed and lock `terminology.json`:**
   Follow [references/grounding-policy.md](./references/grounding-policy.md). Extract technical terms, symbols, instructor equations verbatim, and optional `avoid_aliases` into `terminology.json`. To merge new terms later without overwriting locked definitions:
   ```bash
   python scripts/ingest_sources.py --course courses/<COURSE_ID> --merge-terminology <proposed_terms.json>
   ```

## Rationalizations to Reject

| Excuse | Reality |
| :--- | :--- |
| "I can read the DOCX/PDF/PPTX mentally or rewrite its notation cleanly." | Rewriting `a = 0.125` to `alpha` or paraphrasing a strict instructor definition breaks exam fidelity. Use `ingest_sources.py` and preserve exact notation. |
| "Keep 'Discuss X' as the chapter title because that's what the syllabus says." | Learning outcomes are goals, not chapter titles. Strip outcome verbs into clean noun phrases. |
| "Skip terminology.json for a single chapter or slide deck." | Even one chapter plus flashcards drifts between prose and cards without a locked registry. |
