---
name: course-qa
description: Use when auditing generated course drafts, slide decks, study guides, terminology registries, or outline coverage before exporting final deliverables
---

# Course Quality Assurance Gate

## Overview

Verify structural hygiene, outline coverage, source-grounding fidelity, and cross-chapter consistency before any export runs. Combine zero-token deterministic checks with a targeted semantic audit.

**Core principle:** Run `validate_course.py` first to catch mechanical defects at zero token cost, then audit semantic alignment against `sources/` and `terminology.json`. Block export whenever status is `FAIL`.

## Mandatory Two-Stage Audit

### Stage 1: Deterministic Gate (Run First)
Execute via Python interpreter:
```bash
python scripts/validate_course.py --course courses/<COURSE_ID> --mode <book|slides|study-guide|all>
```
This writes `final/validation_report.json` and checks:
- Zero em dashes across all course files.
- Clean noun-phrase chapter titles in `outline.json`.
- Unnumbered `##` Canonical IR headings, balanced math `$` / `$$`, balanced code fences, and <= 78-char diagram lines.
- Minimum word substance, 6 to 8 tutorial questions per book chapter, zero conversational filler, and valid `slides.json` / `study_guide.json` schemas.

If `validate_course.py` exits non-zero, fix every `critical_issues` item and re-run before Stage 2.

### Stage 2: Semantic Audit & Verdict (`final/final_qa.json`)
Inspect [references/qa-checklist.md](./references/qa-checklist.md) and verify:
1. Uploaded Tier 1 instructor formulas, symbols, and definitions match verbatim across chapters, slides, and flashcards.
2. Every topic in `outline.json` is covered without cross-chapter contradictions.
3. Concepts are introduced before heavy use.

Write `courses/<COURSE_ID>/final/final_qa.json` with `status: "PASS" | "FAIL"`, `critical_issues`, `warnings`, `coverage`, `terminology_consistent`, and `source_grounded`.

## Rationalizations to Reject

| Excuse | Reality |
| :--- | :--- |
| "Skip validate_course.py, I proofread the draft myself." | Manual proofreading misses single-line >78-char diagram overflows, unbalanced `$`, or hidden em dashes. |
| "Export first and fix QA warnings afterward." | Exporting unvalidated artifacts ships broken LaTeX, untagged Anki cards, or wrong instructor formulas. |
