# Pseudo-Scribe Skills

[![CI](https://github.com/richmondsogo/pseudo-scribe-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/richmondsogo/pseudo-scribe-skills/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](./LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent_Skills-Compatible-1b365d.svg)](https://agentskills.io)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776ab.svg)](./requirements.txt)

An agent-native skill suite that turns a course outline (with optional uploaded handouts, slides, or textbooks) into publication-ready lecture notes, 16:9 slide decks, and Anki study packs directly inside your working directory.

## Table of Contents

- [How It Works](#how-it-works)
- [Example Prompts](#example-prompts)
- [Why Pseudo-Scribe (vs. Cloud Notebooks Like NotebookLM)](#why-pseudo-scribe-vs-cloud-notebooks-like-notebooklm)
- [Installation](#installation)
  - [Universal Skills CLI (`npx skills`)](#universal-skills-cli-npx-skills)
  - [Claude Code](#claude-code)
  - [Antigravity](#antigravity)
  - [Gemini CLI](#gemini-cli)
  - [Web UIs (Gemini Web, Claude.ai, ChatGPT)](#web-uis-gemini-web-claudeai-chatgpt)
  - [Manual Local Install](#manual-local-install)
  - [Optional Python & LaTeX Dependencies](#optional-python--latex-dependencies)
- [What's Inside](#whats-inside)
- [Philosophy](#philosophy)
- [Troubleshooting](#troubleshooting)
- [Updating & Development](#updating--development)
- [Contributing & License](#contributing--license)

---

## How It Works

1. **One-Turn Intake**: Your agent checks `~/.pseudo-scribe/profile.json` for saved defaults (cover name, university, department, academic session, level) and asks once for only what is missing, without inventing placeholder names.
2. **Source Grounding in OS Temp**: Uploaded `.pdf`, `.docx`, `.pptx`, `.md`, or `.txt` materials are extracted into an isolated OS temp directory and queried per topic via `--search` so prompt context stays small. Instructor notation and definitions are locked in `course.json` with optional `avoid_aliases`.
3. **Single-Agent Batched Authoring**: Chapters are written in plain, beginner-friendly English (`concise`, `standard`, or `comprehensive` depth) inside the same cached session, with worked calculations verified in Python before prose is written.
4. **Zero-Token Compile Gate & Clean Deliverables**: Every build deterministically blocks em dashes, placeholder metadata, learning-outcome verbs as chapter titles, terminology conflicts, alias drift, and broken math, then drops clean outputs right in `./` and deletes all temp build files automatically.

---

## Example Prompts

* **Full LaTeX PDF from a syllabus alone:**
  > "Generate standard-depth PDF lecture notes for CSC305 Computer Networks using this syllabus. Put `Dr. Ada Lovelace` as Prepared by."
* **Syllabus + instructor handout in PDF and Anki flashcards:**
  > "Use `outline.md` and `handout.pdf` (treat the handout formulas and notation as authoritative) to build a PDF book and Anki study pack."
* **Standalone slide deck (no prose chapters):**
  > "Build a 12-slide PPTX deck from `CSC301_outline.md` with comparison tables and speaker notes."
* **Standalone exam study pack:**
  > "Turn `lecture_notes.pdf` into Anki flashcards tagged by chapter plus a condensed Markdown study guide."

---

## Why Pseudo-Scribe (vs. Cloud Notebooks Like NotebookLM)

| Dimension | Cloud Notebooks (e.g. NotebookLM) | Pseudo-Scribe Skills |
| :--- | :--- | :--- |
| **Outputs on disk** | Chat answers and audio/slides locked in a web UI | Native typeset **LaTeX PDF** (`pdflatex` + Latin Modern + `booktabs`), editable **DOCX**, **16:9 PPTX**, **Anki TSV**, **Markdown**, and **HTML** right in `./` |
| **Works without uploads** | Needs source documents uploaded first | Works from a **bare syllabus or outline** alone, or fuses uploaded PDF/DOCX/PPTX/Markdown notes |
| **Instructor notation & exam fidelity** | Paraphrases or swaps symbols freely | **Source Priority + First-Definition Lock + `avoid_aliases`** enforces your lecturer's exact formulas, constants, and terms across every chapter, slide, and flashcard |
| **Numerical accuracy** | Unchecked LLM arithmetic | **Python-verified worked examples** execute calculations and traces before authoring prose |
| **Workspace hygiene & token cost** | Web-only | Builds in OS temp and **auto-deletes temp files on success**; single-agent batched authoring preserves prompt caching and `--search` retrieval avoids context bloat |

---

## Installation

### Universal Skills CLI (`npx skills`)

Install all 4 skills across Claude Code, Codex, Gemini CLI, Cursor, and Antigravity:
```bash
npx skills add richmondsogo/pseudo-scribe-skills
```

Or install a single standalone skill:
```bash
npx skills add richmondsogo/pseudo-scribe-skills --skill lecture-slides
npx skills add richmondsogo/pseudo-scribe-skills --skill study-pack
```

### Claude Code

```text
/plugin marketplace add richmondsogo/pseudo-scribe-skills
/plugin install pseudo-scribe@pseudo-scribe-skills
```

### Antigravity

```bash
agy plugin install https://github.com/richmondsogo/pseudo-scribe-skills
```

### Gemini CLI

```bash
gemini extensions install https://github.com/richmondsogo/pseudo-scribe-skills
```

### Web UIs (Gemini Web, Claude.ai, ChatGPT)

Every folder under `skills/` contains pure UTF-8 text files only (`.md` and `.py`, with zero binary `.pyc` or `__pycache__` artifacts), so you can upload any skill folder directly (or download a clean ZIP from GitHub) into Web Gemini, Claude.ai, or ChatGPT without file-type rejections.

### Manual Local Install

Clone the repo and copy any skill folder under `skills/` into `~/.agents/skills/` (or `~/.claude/skills/`).

### Optional Python & LaTeX Dependencies

Core verification, Markdown export, HTML export, and Study Guide / Anki TSV export use Python 3.11+ standard library. Install optional libraries for PDF/DOCX/PPTX extraction and rendering:
```bash
pip install -r requirements.txt
```
For compiled LaTeX PDFs, install [MiKTeX](https://miktex.org/) (Windows) or [TeX Live](https://www.tug.org/texlive/) (macOS/Linux) so `pdflatex` is on `PATH`.

---

## What's Inside

| Skill | When It Triggers | Deliverable(s) Dropped in `./` |
| :--- | :--- | :--- |
| [`pseudo-scribe`](./skills/pseudo-scribe/SKILL.md) | Full lecture notes or multi-format bundles | `<Slug>.pdf` (original Pseudo-Scribe LaTeX book by default), `<Slug>.docx`, `<Slug>.html`, `<Slug>.md`, plus optional `_Slides.pptx`, `_Anki.tsv`, `_Study_Guide.md` |
| [`lecture-slides`](./skills/lecture-slides/SKILL.md) | User wants **only** a presentation deck | `<Slug>_Slides.pptx` (16:9 widescreen with speaker notes) |
| [`study-pack`](./skills/study-pack/SKILL.md) | User wants **only** Anki cards & exam revision | `<Slug>_Anki.tsv` + `<Slug>_Study_Guide.md` |
| [`academic-prose`](./skills/academic-prose/SKILL.md) | Grounded academic writing & math verification | Reusable authoring craft for chapters, examples, and diagrams |

---

## Philosophy

* **Plain English over stiffness**: Explain every concept as if the reader is seeing it for the first time, using short paragraphs, concrete examples, and zero em dashes or AI filler.
* **Verified math over guesswork**: Batch numerical checks in Python before writing worked examples, checksums, or algorithm traces.
* **Zero clutter by default**: Deliverables land directly where you work; temporary build artifacts clean up automatically on pass.
* **Prompt caching over subagent bloat**: Batch 2 to 3 chapters per turn in one cached session rather than multiplying system-prompt overhead across parallel subagents.
* **Original Pseudo-Scribe PDF craft**: Default PDFs preserve the classic Latin Modern + `booktabs` + `tabularx`/`longtable` textbook layout unless you ask otherwise.

---

## Troubleshooting

| Symptom | Cause | Fix |
| :--- | :--- | :--- |
| `pdflatex` not found | LaTeX not installed or not on `PATH` | Install MiKTeX/TeX Live, or pass `--formats html` (and `--tex-only` for `.tex`) and print to PDF from a browser |
| `No module named 'docx'` / `'pptx'` | Optional Python packages missing | Run `pip install -r requirements.txt` |
| Build blocked by verification gate | Em dash, placeholder name, term conflict, or `avoid_aliases` hit | Check the exact `file:line` error printed to stderr; temp dir is preserved automatically for a quick fix |
| Want to inspect `.tex` or chapter drafts | Auto-cleanup removes OS temp on pass | Pass `--keep-temp` (or `--tex-only` for `<Slug>.tex`) |

---

## Updating & Development

Update installed skills anytime with `npx skills update` (or re-run your harness's install command). To run the test suite locally:
```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest -v
ruff check .
ruff format --check .
```

## Contributing & License

See [CONTRIBUTING.md](./CONTRIBUTING.md) for skill authoring standards and [CHANGELOG.md](./CHANGELOG.md) for release notes. Licensed under [Apache-2.0](./LICENSE).
