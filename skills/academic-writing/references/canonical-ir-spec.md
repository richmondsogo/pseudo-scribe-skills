# Canonical Academic Markdown IR Specification

`drafts/chNN.md` uses a strict subset of Markdown designed to parse cleanly into LaTeX PDF, DOCX, HTML, Markdown, PPTX, and Study Guides.

## 1. Required Frontmatter

```markdown
---
chapter: 1
title: "TCP Congestion Control and Flow Control"
course_code: "CSC305"
---
```

## 2. Headings (Unnumbered Only)

Start immediately after frontmatter with `## Introduction`. Never use `#` inside a chapter draft (exporters generate `# Chapter N: Title`), and never manually number headings (`## 1.1 Overview` is invalid; write `## Overview`).

- `## Section Title` -> LaTeX `\section{...}` / HTML `<h2>` / DOCX `Heading 2`
- `### Subsection Title` -> LaTeX `\subsection{...}` / HTML `<h3>` / DOCX `Heading 3`
- `#### Sub-subsection Title` -> LaTeX `\subsubsection{...}` / HTML `<h4>` / DOCX `Heading 4`

## 3. Math Notation

- Inline math: `$RTT_{est} = (1 - a) \cdot RTT_{est} + a \cdot RTT_{sample}$`
- Display math on its own lines:
  ```markdown
  $$
  \text{Effective Window} = \min(\text{cwnd}, \text{rwnd})
  $$
  ```
- Literal currency dollar signs in prose must be escaped as `\$`.
- Preserve exact variable names from `terminology.json` and Tier 1 instructor sources.

## 4. Tables

Use standard GitHub-flavored pipe tables with a header row and `---` separator row. Keep cell phrasing concise.

```markdown
| Mechanism | Primary Goal | Controlling Window |
| :--- | :--- | :--- |
| Flow Control | Protect receiver buffer | `rwnd` |
| Congestion Control | Protect shared network links | `cwnd` |
```

## 5. ASCII Diagrams and Code Blocks

- Wrap plain-text diagrams in ```` ```ascii ```` fences (max **78 characters per line** so LaTeX `verbatim` and mobile HTML never wrap or overflow).
- Wrap programming code in language-tagged fences (e.g., ```` ```python ````).

````markdown
```ascii
Sender ----> [ Network Bottleneck ] ----> Receiver
  cwnd        (Congestion Control)          rwnd
```
````

## 6. Callouts

Use standard blockquote callouts for instructor caveats, key rules, or warnings:

```markdown
> [!NOTE] Instructor Convention
> Keep `a = 0.125` in all RTT smoothing calculations for exams.
```

## 7. Tutorial Questions

End every chapter with `## Tutorial Questions` followed by a `1.` to `8.` numbered list (6 to 8 items). Do not include solutions in the chapter draft.
