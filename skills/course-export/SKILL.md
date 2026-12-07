---
name: course-export
description: Use when rendering validated course drafts, slides.json, study_guide.json, or terminology registries into PDF, Markdown, DOCX, HTML, PPTX slides, or Anki study guides
---

# Course Multi-Format Exporter

## Overview

Deterministically compile validated course artifacts into any requested combination of 6 publication formats (`pdf`, `markdown`, `docx`, `html`, `pptx`, `study-guide`) via bundled Python scripts.

**Core principle:** Never hand-convert Markdown into raw `.tex`, `.docx`, `.pptx`, or `.tsv` in prose. Always run `export_course.py` (or the individual format exporter) and verify the generated artifacts exist and pass compilation checks.

## Format Execution Command

Run the unified dispatcher via Python interpreter:
```bash
python scripts/export_course.py --course courses/<COURSE_ID> --formats <comma_separated_formats>
```
Supported `--formats` values: `pdf`, `markdown`, `docx`, `html`, `pptx`, `study-guide` (use `study-guide` for Anki TSV + revision sheet), or `all`.

Consult [references/format-specs.md](./references/format-specs.md) for output paths and dependency behavior, and read [references/slide-and-flashcard-schemas.md](./references/slide-and-flashcard-schemas.md) BEFORE authoring `slides.json` (`title`, `slides[].notes`) or `study_guide.json` (`title`, `chapters[].chapter`, `takeaways`, `self_test`, `flashcards`).

## Verification Before Reporting Done

1. Confirm `final/final_qa.json` (or `final/validation_report.json`) has `"status": "PASS"`.
2. Confirm every requested output file exists with non-zero byte size in `courses/<COURSE_ID>/exports/`.
3. For `pdf`: if `pdflatex` is missing on `PATH`, run `html` automatically so the user still gets a print-ready book (`output.html` with `@media print` CSS) alongside `exports/latex/main.tex`, and report the fallback clearly. If `pdflatex` fails with a LaTeX `!` error, inspect `exports/latex/main.error.log`, fix the offending draft line, re-run QA, and re-export.

## Rationalizations to Reject

| Excuse | Reality |
| :--- | :--- |
| "Paste raw TSV flashcards or markdown in chat instead of running export_study_guide.py." | Chat blocks lack verified TSV escaping, tags, HTML self-test sheets, and deterministic file output. |
| "pdflatex failed, just ignore it and send the .tex." | Fix the offending IR line or provide compiled `output.html` fallback alongside the error log. |
