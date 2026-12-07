# Changelog

All notable changes to `pseudo-scribe-skills` are documented in this file.

## [2.0.0] - 2026-12-07

### Changed
- Converted all 4 skills (`pseudo-scribe`, `lecture-slides`, `study-pack`, and `academic-prose`) into 100% pure-Markdown single-file `SKILL.md` skills so they install and run natively across Gemini App, Claude App, ChatGPT, Claude Code, Codex, Gemini CLI, Cursor, and Antigravity without executable script rejections.
- Embedded the exact verbatim original Pseudo-Scribe LaTeX preamble, title page, `tabularx`/`longtable` table rules, `verbatim` ASCII diagram rules, and `\section*{Tutorial Questions}` contract directly inside `skills/pseudo-scribe/SKILL.md`, with an HTML/CSS print-to-PDF fallback when `pdflatex` is unavailable.
- Moved the deterministic Python converters (`scribe.py`, `ir_parser.py`, `exporters.py`, `build_slides.py`, `build_study_pack.py`) out of `skills/` into an optional root `tools/` directory for offline local batch rendering.
- Updated repository hygiene tests to enforce pure single-file `SKILL.md` directories, word budgets, verbatim LaTeX markers, and zero em dashes across the repository.

## [1.0.0] - 2026-12-07

### Added
- Intent-based 4-skill architecture: `pseudo-scribe`, `lecture-slides`, `study-pack`, and `academic-prose`.
- Clean top-level deliverables written directly to `--out` (`<Slug>.pdf`, `.docx`, `.html`, `.md`, `_Slides.pptx`, `_Anki.tsv`, `_Study_Guide.md`).
- Automatic OS temp workspace management (`ps_*`) with safe auto-cleanup on clean builds and retention on failure or `--keep-temp`.
- Original Pseudo-Scribe LaTeX PDF typography (`lmodern`, `booktabs`, `tabularx`/`longtable`, `\section*{Tutorial Questions}`).
- Remembered user defaults (`~/.pseudo-scribe/profile.json`) and zero-fabrication metadata checks.
- Priority-ranked source extraction and `--search` retrieval for `.pdf`, `.docx`, `.pptx`, `.md`, `.txt`, `.json`, and `.csv`.
- Hard compile-time verification gate for terminology conflicts, `avoid_aliases` drift, em dashes, placeholder metadata, learning-outcome chapter titles, math delimiters, and slide/flashcard schemas.
- Single-agent batched authoring and Python-verified worked calculations for lower token usage and higher numerical accuracy.
