# Pseudo-Scribe Skills

Official AI agent skill suite for generating accurate, source-grounded university lecture notes, slide decks, and study guides from a course outline and optional uploaded materials.

Instead of binding you to a fixed LLM API pipeline, **Pseudo-Scribe Skills** runs directly inside your coding or research agent (Claude Code, Gemini CLI, Codex, Antigravity, Cursor, or any [Agent Skills](https://agentskills.io) compatible harness). You supply a course outline, optionally attach handouts, slides, or textbooks, and choose any combination of 6 publication formats.

---

## Included Skills

| Skill | Responsibility |
| :--- | :--- |
| `pseudo-scribe` | Entry-point orchestrator that handles intake, format routing, and efficiency shortcuts |
| `source-grounding` | Extracts `.pdf`, `.docx`, `.pptx`, `.md`, `.txt` uploads, normalizes outlines, and locks canonical terminology |
| `academic-writing` | Authors pedagogical chapters in Canonical Academic Markdown IR with worked examples, tables, ASCII diagrams, and tutorial questions |
| `course-qa` | Runs deterministic validation (`validate_course.py`) plus semantic source-grounding and progression audits |
| `course-export` | Deterministically renders validated workspaces into PDF (LaTeX), Markdown, DOCX, HTML, PPTX slides, and Anki study guides |

---

## Supported Output Formats

1. **PDF (`pdf`)**: Publication-grade lecture book compiled via `pdflatex` (Latin Modern, `booktabs`, `tabularx`, `longtable`, `amsmath`, clickable ToC) with automatic HTML print fallback if LaTeX is absent.
2. **Markdown (`markdown`)**: Unified `book.md` plus modular per-chapter files (`chapters/chNN_*.md`), `INDEX.md` (with Obsidian wikilinks), and `GLOSSARY.md`.
3. **DOCX (`docx`)**: Styled Microsoft Word document with cover page, contents summary, formatted tables, and shaded diagram/code callouts.
4. **HTML (`html`)**: Single self-contained web book with responsive sidebar ToC, MathJax support, and `@media print` book styling.
5. **PPTX (`pptx`)**: 16:9 widescreen presentation deck with section dividers, two-column comparisons, data tables, ASCII diagram cards, and speaker notes.
6. **Study Guide (`study-guide`)**: Anki-ready 3-column TSV flashcards (`Front\tBack\tTags`), Markdown revision pack, and interactive HTML self-test sheet.

---

## Installation

### Via Skills CLI (`npx skills`)

Install the full suite:
```bash
npx skills add richmondsogo/pseudo-scribe-skills
```

Install an individual skill:
```bash
npx skills add richmondsogo/pseudo-scribe-skills --skill pseudo-scribe
```

### Claude Code Plugin Marketplace

```text
/plugin marketplace add richmondsogo/pseudo-scribe-skills
/plugin install pseudo-scribe@pseudo-scribe-skills
```

### Optional Python Dependencies (for PDF, DOCX, and PPTX extraction/export)

```bash
pip install -r requirements.txt
```

Core validation, Markdown export, HTML export, and Study Guide / Anki TSV export run on Python 3.11+ standard library with zero external packages. For compiled LaTeX PDF output, install MiKTeX (Windows) or TeX Live (macOS/Linux) so `pdflatex` is on your `PATH`.

---

## Efficiency and Accuracy Architecture

* **Remembered User Defaults**: Optional persistent defaults (`~/.pseudo-scribe/profile.json`) store your cover name (`Prepared by`), university, department, session, and preferred formats so you never retype them across courses. Missing fields are asked once and never fabricated.
* **Zero Redundant Authoring**: When you ask only for `pptx` or `study-guide`, `pseudo-scribe` routes straight from `source-grounding` to compact JSON distillation without wasting tokens writing full prose chapters. Adding new export formats to a validated course runs `export_course.py` directly without re-authoring.
* **Targeted Source Retrieval**: Large uploaded PDFs, DOCX, and PPTX files are indexed once and queried per chapter (`ingest_sources.py --search`), keeping prompt context lean while preserving Tier 1 instructor notation verbatim.
* **Strict Terminology Lock**: Canonical terms in `terminology.json` cannot be silently redefined by later chapters. Unresolved conflicts and forbidden `avoid_aliases` drift fail `validate_course.py` automatically.
* **Deterministic Quality Gate**: `validate_course.py` checks em dashes, placeholder cover metadata, outline noun-phrase titles, balanced math delimiters, ASCII diagram line widths (<= 78 chars), tutorial question counts, and slide conciseness before any export runs.

---

## Development and Testing

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest -v
ruff check .
ruff format --check .
```

## License

Apache-2.0. See [LICENSE](./LICENSE).
