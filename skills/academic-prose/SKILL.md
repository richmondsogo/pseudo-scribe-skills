---
name: academic-prose
description: Use when drafting or revising university lecture chapters, technical handouts, worked examples, ASCII diagrams, or tutorial questions that require plain everyday English, locked course terminology, Python-verified math, and Canonical Markdown IR. Not for marketing copy or casual blog posts.
metadata:
  version: 1.0.0
---

# Grounded Academic Prose

Author clean, self-contained lecture chapters in Canonical Academic Markdown IR (`chNN.md`).

## Source Priority and Python Verification

1. **Source priority:** Tier 1 instructor notes override textbooks and general consensus. Keep instructor symbols, constants, and definitions verbatim (`a = 0.125`, `RTT_est`).
2. **Terminology lock:** Reuse `preferred_term` from `course.json` and avoid every `avoid_aliases`. Record new terms for merging.
3. **Batched math verification:** Verify worked calculations, traces, checksums, and complexity values for the current batch in ONE `python -c "..."` call before writing. Never eyeball math.
4. **Context efficiency:** Read only `course.json` and the chapter's `--search` excerpt.

## Depth Tiers

- `concise` (~500-700w): Definitions, 1 worked example, 1 table/diagram, 6 questions.
- `standard` (~900-1,300w, default): Intuition, definitions, worked examples, tables, diagrams, 6-8 questions.
- `comprehensive` (~1,600-2,200w): Proofs/derivations, edge cases, multiple examples, 7-8 questions.

## Clear Teaching Voice

- **Plain everyday English:** Write for a 300-level undergraduate (unless `meta.level` says otherwise), explaining every concept as if new to the reader.
- **Rigorous yet natural:** Stay accurate without sounding stiff or overly formal.
- **Explanation over memorization:** Use short-to-medium paragraphs, define terms before use, and clarify hard ideas with examples and simple analogies.
- **Zero em dashes**, zero filler (`"In this section..."`, `"We shall now..."`, `"Let's dive into..."`), zero raw `\documentclass` or `[CHAPTER]` tags. See [references/style-and-ir.md](./references/style-and-ir.md).

## Required Chapter Shape (`chNN.md`)

1. YAML frontmatter (`chapter`, `title`, `course_code`), then immediately `## Introduction` (2 to 3 concise paragraphs).
2. Unnumbered `##` / `###` sections (never `## 1.1`), Markdown tables, `<= 78`-char ```` ```ascii ```` diagrams, Python-verified worked examples, `## Conclusion`, and `## Tutorial Questions` (6 to 8 numbered questions, no answers).
