# Pseudo-Scribe Skills

[![CI](https://github.com/richmondsogo/pseudo-scribe-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/richmondsogo/pseudo-scribe-skills/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](./LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent_Skills-Compatible-1b365d.svg)](https://agentskills.io)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776ab.svg)](./requirements.txt)

100% pure-Markdown, zero-executable agent skills that turn a course outline (with optional uploaded handouts, slides, or textbooks) into publication-ready lecture notes, 16:9 slide decks, and Anki study packs directly in your working directory or web chat.

## Table of Contents

- [Why Pure-Markdown Single-File Skills](#why-pure-markdown-single-file-skills)
- [How It Works](#how-it-works)
- [Example Prompts](#example-prompts)
- [Installation](#installation)
  - [Universal Skills CLI (`npx skills`)](#universal-skills-cli-npx-skills)
  - [Claude Code](#claude-code)
  - [Antigravity](#antigravity)
  - [Gemini CLI](#gemini-cli)
  - [Web Apps (Gemini App, Claude App, ChatGPT)](#web-apps-gemini-app-claude-app-chatgpt)
  - [Manual Local Install](#manual-local-install)
- [What's Inside](#whats-inside)
- [Optional Offline Local CLI (`tools/`)](#optional-offline-local-cli-tools)
- [Philosophy](#philosophy)
- [Updating & Development](#updating--development)
- [Contributing & License](#contributing--license)

---

## Why Pure-Markdown Single-File Skills

Every skill folder under `skills/` contains **only one UTF-8 `SKILL.md` file** with zero Python scripts, zero auxiliary files, and zero binary bytecode:

* **Works everywhere out of the box**: Accepted natively by **Gemini App**, **Claude App**, and **ChatGPT** (which reject bundled `.py` scripts or strip external folders), as well as local coding agents (**Claude Code**, **Codex**, **Gemini CLI**, **Cursor**, **Antigravity**).
* **Zero executable trust friction**: Nothing opaque executes when loading a skill; every rule, template, and verification step is readable Markdown.
* **Exact original Pseudo-Scribe PDF fidelity**: `pseudo-scribe/SKILL.md` embeds the verbatim original LaTeX preamble (`12pt report`, `geometry`, `lmodern`, `microtype`, `booktabs`, `tabularx`/`longtable`, `parskip`, `hyperref`) and title page so local `pdflatex` agents compile the exact classic layout, while web chats without TeX produce a matching HTML/CSS PDF replica plus the `.tex` file for Overleaf or MiKTeX.

---

## How It Works

1. **One-Turn Intake**: Your agent checks `~/.pseudo-scribe/profile.json` for saved defaults when local storage is available (skipping silently in web chats) and asks once for only what is missing, without inventing placeholder cover names.
2. **Source Priority & Terminology Lock**: Uploaded instructor notes and slides override textbooks and general knowledge. Before Chapter 1, the agent locks canonical terms, symbols, forbidden aliases, and noun-phrase chapter titles.
3. **Single-Agent Batched Authoring**: Chapters are written in plain, beginner-friendly English (`concise`, `standard`, or `comprehensive` depth) inside one cached session (no wasteful parallel subagent fan-out), with worked math verified before prose is finalized.
4. **Pre-Delivery Audit & Clean Outputs**: The agent checks verbatim LaTeX layout, escaped special characters, zero em dashes, consistent terminology, and clean `pdflatex` logs, then drops clean outputs right in `./` and deletes intermediate build files.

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

### Web Apps (Gemini App, Claude App, ChatGPT)

Each folder under `skills/` is a single pure-Markdown `SKILL.md` file with zero scripts, so you can upload or paste any skill directly into Gemini App, Claude App, or ChatGPT with zero file-type or script rejections.

### Manual Local Install

Clone the repo and copy any skill folder under `skills/` into `~/.agents/skills/` (or `~/.claude/skills/`).

---

## What's Inside

| Skill | When It Triggers | Deliverable(s) Dropped in `./` |
| :--- | :--- | :--- |
| [`pseudo-scribe`](./skills/pseudo-scribe/SKILL.md) | Full lecture notes or multi-format bundles | `<Slug>.pdf` (original Pseudo-Scribe LaTeX book by default), `<Slug>.docx`, `<Slug>.html`, `<Slug>.md`, plus optional `_Slides.pptx`, `_Anki.tsv`, `_Study_Guide.md` |
| [`lecture-slides`](./skills/lecture-slides/SKILL.md) | User wants **only** a presentation deck | `<Slug>_Slides.pptx` (16:9 widescreen with speaker notes) |
| [`study-pack`](./skills/study-pack/SKILL.md) | User wants **only** Anki cards & exam revision | `<Slug>_Anki.tsv` + `<Slug>_Study_Guide.md` |
| [`academic-prose`](./skills/academic-prose/SKILL.md) | Grounded academic writing & math verification | Reusable authoring craft for chapters, worked examples, and diagrams |

---

## Optional Offline Local CLI (`tools/`)

If you want deterministic local Python batch conversion outside the skill system (kept cleanly separated under [`tools/`](./tools/README.md) so `skills/` stays script-free):

```bash
pip install -r requirements.txt
python -B tools/scribe.py --help
python -B tools/build_slides.py --help
python -B tools/build_study_pack.py --help
```

For compiled LaTeX PDFs locally, install [MiKTeX](https://miktex.org/) (Windows) or [TeX Live](https://www.tug.org/texlive/) (macOS/Linux) so `pdflatex` is on `PATH`.

---

## Philosophy

* **Plain English over stiffness**: Explain every concept as if the reader is seeing it for the first time, using short paragraphs, concrete examples, and zero em dashes or AI filler.
* **Verified math over guesswork**: Batch numerical checks in Python or step-by-step arithmetic before writing worked examples, checksums, or algorithm traces.
* **Zero clutter by default**: Deliverables land directly where you work; temporary LaTeX build files clean up automatically on pass.
* **Prompt caching over subagent bloat**: Batch 2 to 3 chapters per turn in one cached session rather than multiplying system-prompt overhead across parallel subagents.
* **Original Pseudo-Scribe PDF craft**: Default PDFs preserve the classic Latin Modern + `booktabs` + `tabularx`/`longtable` textbook layout unless you ask otherwise.

---

## Updating & Development

Update installed skills anytime with `npx skills update` (or re-run your harness's install command). To run the test suite locally:
```bash
pip install -r requirements.txt -r requirements-dev.txt
python -B -m pytest -v
ruff check .
ruff format --check .
```

## Contributing & License

See [CONTRIBUTING.md](./CONTRIBUTING.md) for skill authoring standards and [CHANGELOG.md](./CHANGELOG.md) for release notes. Licensed under [Apache-2.0](./LICENSE).
