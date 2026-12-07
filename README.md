# Pseudo-Scribe Skills

An agent-native skill suite that turns a course outline (with optional uploaded handouts, slides, or textbooks) into publication-ready lecture notes, 16:9 slide decks, and Anki study packs directly inside your working directory.

---

## Why Pseudo-Scribe Skills (vs. Cloud Notebooks Like NotebookLM)

| Dimension | Cloud Notebooks (e.g. NotebookLM) | Pseudo-Scribe Skills |
| :--- | :--- | :--- |
| **Outputs on disk** | Chat answers and audio/slides locked in a web UI | Native typeset **LaTeX PDF** (`pdflatex` + Latin Modern + `booktabs`), editable **DOCX**, **16:9 PPTX**, **Anki TSV**, **Markdown**, and **HTML** right in `./` |
| **Works without uploads** | Needs source documents uploaded first | Works from a **bare syllabus or outline** alone, or fuses uploaded PDF/DOCX/PPTX/Markdown notes |
| **Instructor notation & exam fidelity** | Paraphrases or swaps symbols freely | **Source Priority + First-Definition Lock + `avoid_aliases`** enforces your lecturer's exact formulas, constants, and terms across every chapter, slide, and flashcard |
| **Numerical accuracy** | Unchecked LLM arithmetic | **Python-verified worked examples** execute calculations and traces before authoring prose |
| **Workspace hygiene & token cost** | Web-only | Builds in OS temp and **auto-deletes temp files on success**; single-agent batched authoring preserves prompt caching and targeted `--search` retrieval avoids context bloat |

---

## 4 Intent-Based Skills

| Skill | When It Loads | Deliverable(s) Dropped in `./` |
| :--- | :--- | :--- |
| `pseudo-scribe` | Full lecture notes or multi-format course bundles | `<Slug>.pdf` (original Pseudo-Scribe LaTeX book by default), `<Slug>.docx`, `<Slug>.html`, `<Slug>.md`, plus optional `_Slides.pptx` & `_Anki.tsv` |
| `lecture-slides` | User wants **only** a presentation deck | `<Slug>_Slides.pptx` (16:9 widescreen with speaker notes) |
| `study-pack` | User wants **only** Anki cards & exam revision | `<Slug>_Anki.tsv` + `<Slug>_Study_Guide.md` |
| `academic-prose` | Grounded academic writing & math verification craft | Used by `pseudo-scribe` batched authoring or standalone academic drafting |

---

## Key Design Principles

* **Zero Folder Digging**: Outputs write straight to your current directory (`./CSC305_Computer_Networks.pdf`), while all intermediate state (`course.json`, drafts, `.tex`/`.aux`/`.log`) stays in OS temp and auto-deletes once the build passes.
* **Remembered Profile Defaults**: `~/.pseudo-scribe/profile.json` remembers your cover name (`Prepared by`), university, department, session, and preferred formats so you never retype them. Blank optional fields omit cleanly; placeholders are never fabricated.
* **Zero-Token Compile Gate**: Every `--build` deterministically rejects em dashes, placeholder metadata, learning-outcome verbs as chapter titles, terminology conflicts, `avoid_aliases` drift, unbalanced math, and invalid slide/flashcard schemas before exporting.

---

## Installation

### Via Skills CLI (`npx skills`)

```bash
npx skills add richmondsogo/pseudo-scribe-skills
```

Install a single standalone skill:
```bash
npx skills add richmondsogo/pseudo-scribe-skills --skill lecture-slides
npx skills add richmondsogo/pseudo-scribe-skills --skill study-pack
```

### Claude Code Plugin Marketplace

```text
/plugin marketplace add richmondsogo/pseudo-scribe-skills
/plugin install pseudo-scribe@pseudo-scribe-skills
```

### Optional Dependencies (for PDF, DOCX, and PPTX)

```bash
pip install -r requirements.txt
```

For compiled LaTeX PDFs, install MiKTeX (Windows) or TeX Live (macOS/Linux) so `pdflatex` is on `PATH`. Without LaTeX, `html` exports a self-contained web book with `@media print` styling.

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
