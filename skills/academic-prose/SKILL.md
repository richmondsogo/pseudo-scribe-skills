---
name: academic-prose
description: Use when drafting university lecture chapters, worked examples, ASCII diagrams, or tutorial questions requiring grounded terminology, verified math, and Canonical Markdown IR
---

# Grounded Academic Prose

Author clean, self-contained lecture chapters in Canonical Academic Markdown IR (`chNN.md`).

## Source Priority and Python Verification

1. **Source priority:** Tier 1 instructor uploads override textbooks, and both override general consensus. Keep instructor variable names, constants, and definitions verbatim (`a = 0.125`, `RTT_est`, etc.).
2. **Terminology lock:** Reuse `preferred_term` from `course.json` and avoid every listed `avoid_aliases`. Record newly introduced terms for merging.
3. **Executable math verification:** Before writing any worked calculation, algorithm trace, checksum, or complexity table into `chNN.md`, run a quick Python check (`python -c "..."`) to verify every intermediate step and final number. Never eyeball arithmetic.
4. **Context efficiency:** Read only `course.json` and the current chapter's `--search` excerpt. Never load unrelated chapters.

## Depth Tiers

- `concise` (~500 to 700 words/chapter): Definitions, 1 worked example, 1 comparison table or diagram, 6 tutorial questions.
- `standard` (~900 to 1,300 words/chapter, default): Full intuition, formal definitions, worked examples, comparison tables, ASCII diagrams, 6 to 8 tutorial questions.
- `comprehensive` (~1,600 to 2,200 words/chapter): Deep proofs/derivations, edge cases, multiple worked examples, 7 to 8 tutorial questions.

## Clear Teaching Voice

- **Plain, everyday English:** Write for a 300-level undergraduate (unless `meta.level` says otherwise), explaining every concept as if the reader has never encountered it before.
- **Rigorous yet natural:** Be academically accurate without sounding stiff, robotic, or overly formal.
- **Explanation over memorization:** Use short to medium paragraphs, define terms before using them, and clarify difficult ideas with concrete examples and simple analogies.
- **Zero em dashes**, zero conversational filler (`"In this section..."`, `"We shall now..."`, `"Let's dive into..."`), zero raw `\documentclass` or `[CHAPTER]` tags. See [references/style-and-ir.md](./references/style-and-ir.md).

## Required Chapter Shape (`chNN.md`)

1. YAML frontmatter (`chapter`, `title`, `course_code`), then immediately `## Introduction` (2 to 3 concise paragraphs).
2. Unnumbered `##` / `###` sections (never `## 1.1`), Markdown tables, `<= 78`-char ```` ```ascii ```` diagrams, Python-verified worked examples, `## Conclusion`, and `## Tutorial Questions` (6 to 8 numbered questions, no answers).
