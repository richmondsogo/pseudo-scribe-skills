---
name: academic-prose
description: Use when drafting or revising university lecture chapters, technical handouts, worked examples, ASCII diagrams, or tutorial questions that require plain everyday English, locked course terminology, verified math, and clean chapter structure. Not for marketing copy or casual blog posts.
metadata:
  version: 2.0.0
---

# Grounded Academic Prose

Draft clear, accurate, beginner-friendly university lecture chapters and technical handouts.

## 1. Grounding and Math Verification

1. **Source priority**: Instructor notes and uploaded handouts override textbooks and general consensus. Preserve instructor symbols, constants, and definitions verbatim (for example, `a = 0.125`, `RTT_est`).
2. **Upfront terminology lock**: Before drafting, define a canonical term table (`Preferred Term | Symbol | Forbidden Aliases`) and noun-phrase section titles (never learning-outcome verbs like `"Discuss..."`). Keep terms identical across every chapter.
3. **Batched math check**: Verify worked calculations, algorithm traces, checksums, and complexity bounds in one batched Python/code-interpreter check (when available) or explicit step-by-step arithmetic before finalizing prose. Never eyeball numbers.

## 2. Depth Tiers

- **`concise`** (~500-700 words/chapter): Definitions, intuition, 1 worked example, 1 comparison table or ASCII diagram, 6 tutorial questions.
- **`standard`** (~900-1,300 words/chapter, default): Intuition, definitions, worked examples, comparison tables, ASCII diagrams, 6 to 8 questions.
- **`comprehensive`** (~1,600-2,200 words/chapter): Deeper derivations/edge cases, multiple worked examples, tables, diagrams, 7 to 8 questions.

## 3. Plain Everyday English Voice

- **Accessible to newcomers**: Write for a 300-level undergraduate (unless told otherwise), explaining every concept as if the reader is seeing it for the first time.
- **Rigorous yet natural**: Keep technical facts exact without stiff, pompous phrasing.
- **Explanation over memorization**: Use short-to-medium paragraphs, define each term when first introduced, and clarify abstract ideas with concrete examples and simple analogies.
- **Zero em dashes** (`\u2014`) anywhere: use commas, colons, parentheses, or separate sentences instead.
- **Zero AI filler**: Never write `"In this section, we will..."`, `"We shall now examine..."`, `"Let's dive into..."`, or `"As discussed above..."`. Start directly with the substance.

## 4. Required Chapter Structure

1. **Introduction**: 2 to 3 concise paragraphs motivating why the topic matters.
2. **Unnumbered Topic Sections**: Clear prose headings without numbers (`1.1`, `2.1` omitted from title text). Use comparison tables (plain non-bold headers) and `<= 78`-character monospace ASCII diagrams inside fenced code/verbatim blocks.
3. **Worked Examples**: Step-by-step verified calculations or traces.
4. **Conclusion**: Crisp recap linking to the next topic.
5. **Tutorial Questions**: 6 to 8 numbered review or numerical questions without inline answers.
