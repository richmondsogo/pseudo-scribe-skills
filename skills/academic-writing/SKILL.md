---
name: academic-writing
description: Use when drafting university lecture-note chapters, textbook sections, worked examples, ASCII diagrams, or tutorial questions from a grounded outline and terminology registry
---

# Academic Writing (Canonical Academic Markdown IR)

## Overview

Author self-contained, academically rigorous lecture chapters in **Canonical Academic Markdown IR** (`drafts/chNN.md`). Writing clean format-neutral IR once lets `course-export` publish identical truth to LaTeX PDF, DOCX, HTML, Markdown, PPTX, and Study Guides without conversion bugs.

**Core principle:** Explain concepts before assuming familiarity, ground every formula and definition in `terminology.json` and `sources/`, and write directly in Canonical IR.

## Chapter Recipe (Required Shape)

Every `drafts/chNN.md` MUST follow this exact sequence (see [references/canonical-ir-spec.md](./references/canonical-ir-spec.md)):

1. **YAML Frontmatter** with `chapter`, `title`, and `course_code`.
2. **Introduction (`## Introduction`)**: 2 to 3 concise paragraphs covering what the chapter covers, why it matters, and how it connects to the course.
3. **Core Sections (`## <Unnumbered Heading>`, `### <Subheading>`)**:
   - No manual section numbers (`## 1.1` is forbidden; exporters number automatically).
   - Introduce formal definitions before using them.
   - Include at least one **worked example** whenever a process, algorithm, or equation is taught.
   - Include **comparison tables** (Markdown pipe tables) whenever contrasting two or more concepts.
   - Include **plain-text ASCII diagrams** (flowcharts, architectures, pipelines, memory layouts) inside ```` ```ascii ```` fences, **78 characters max per line**.
4. **Conclusion (`## Conclusion`)**: Brief synthesis connecting the chapter to the next topic.
5. **Tutorial Questions (`## Tutorial Questions`)**: 6 to 8 numbered questions mixing recall, conceptual comparison, and applied problem-solving (no answer key inside the chapter).

## Style and Hygiene Rules

Follow [references/style-rubric.md](./references/style-rubric.md) strictly:
- **Zero em dashes:** Never write an em dash character. Use commas, colons, parentheses, or split into two sentences.
- **Zero conversational filler:** Never write `"In this section..."`, `"We shall now..."`, `"Let's dive into..."`, or `"It is worth noting..."`.
- **No raw LaTeX scaffolding:** Never write `\documentclass`, `\begin{document}`, `\section{...}`, or `[CHAPTER]` tags in `drafts/chNN.md`. Use `$...$` / `$$...$$` for math and Markdown syntax for everything else.
- **Terminology lock:** Reuse `preferred_term` and instructor notation verbatim from `terminology.json`, and never use any listed `avoid_aliases`. Record any newly introduced technical terms separately for merging via `source-grounding`.
- **Context efficiency:** When drafting a chapter, load only `outline.json`, locked `terminology.json`, and targeted excerpts from `ingest_sources.py --search "<chapter topics>" --max-chars 6000` (never paste unrelated chapters or full raw documents into prompt context).
