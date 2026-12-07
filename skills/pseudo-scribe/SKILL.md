---
name: pseudo-scribe
description: Use when the user provides a course outline, syllabus, curriculum, or uploaded materials (.pdf, .docx, .pptx, .md, .txt) to generate university lecture notes, a textbook, or multi-format course bundles (PDF, DOCX, HTML, Markdown, plus optional slides or Anki). Not for slide-only or flashcard-only requests.
metadata:
  version: 2.0.0
---

# Pseudo-Scribe Course Suite

Generate source-grounded course materials cleanly into `./` (`<Slug>.pdf` by default, plus `.docx`, `.html`, `.md`, `_Slides.pptx`, `_Anki.tsv`, `_Study_Guide.md` when requested). Remove intermediate build files (`.aux`, `.log`, `.toc`, `.out`, and `.tex` unless asked to keep it) once outputs are ready.

## Intent Routing

- **Slides only (`pptx`)**: Use `lecture-slides`.
- **Flashcards or study guide only**: Use `study-pack`.
- **Book or bundle**: Follow Steps 1 to 5.

## 1. One-Turn Intake and Saved Defaults

If local filesystem access exists, optionally check `~/.pseudo-scribe/profile.json` for saved defaults (`prepared_by`, `university`, `department`, `academic_session`, `level`) and update it only when the user gives new defaults; in web or stateless chats, skip silently.

If inputs are missing, ask **once** in one compact message and wait (never invent a syllabus):
1. Course outline (pasted or file) and optional uploaded materials.
2. Format(s): `pdf` (default), `docx`, `html`, `markdown`, `pptx`, `study-guide`, or `all`.
3. Depth: `concise` (~500-700w/ch, 6 questions), `standard` (default, ~900-1,300w/ch, 6-8 questions), `comprehensive` (~1,600-2,200w/ch, 7-8 questions).
4. Optional metadata: `Course Code`, `Course Title`, `Prepared by`, `University`, `Department`, `Academic Session`, `Level`.

**Never fabricate placeholders** (`"Course Instructor"`, `"University"`, `"Department"`, `"TBD"`, `"Your Name"`). Leave omitted fields blank and remove blank cover lines.

## 2. Source Priority and Upfront Terminology Lock

1. **Source priority**: Uploaded instructor notes and slides override textbooks and general knowledge. Keep instructor constants, notation, and definitions verbatim.
2. **Terminology lock**: Before drafting Chapter 1, establish an internal lock table (`Canonical Term | Symbol | Forbidden Aliases`) and convert any learning-outcome verb titles (`"Discuss..."`, `"Explain..."`) into clean noun-phrase chapter titles. Never drift across chapters.

## 3. Single-Agent Batched Authoring and Voice

- **Do NOT spawn parallel subagents by default** (multiplies system prompts and breaks prompt caching). Draft 2 to 3 chapters per turn in the same cached session, writing directly to files without echoing chapter prose in chat.
- **Verify math**: Check worked numerical examples, checksums, and traces in one batched Python or code-interpreter call (when available) or explicit step-by-step arithmetic before finalizing.
- **Plain, easy-to-read English**: Follow `academic-prose` standards: explain every concept as if new to a 300-level reader, rigorous yet natural, short-to-medium paragraphs, concrete examples and simple analogies, comparison tables, `<= 78`-char ASCII diagrams, zero AI filler (`"In this section..."`, `"Let's dive into..."`), and **zero em dashes**.

## 4. Exact Default PDF Format (Original Pseudo-Scribe LaTeX)

Unless the user directs otherwise, copy this preamble and title page **verbatim** without changing packages, margins, or spacing. Omit blank metadata lines cleanly (no empty `\\` lines; keep `\\[2cm]` before `Prepared by\\` if present):

```latex
\documentclass[12pt]{report}
\usepackage[top=2.3cm,bottom=2.5cm,left=2.5cm,right=2.5cm]{geometry}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage{microtype}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{enumitem}
\setlist{itemsep=0.15em,topsep=0.35em,parsep=0pt}
\usepackage{array}
\usepackage{float}
\usepackage{longtable}
\usepackage{tabularx}
\usepackage{amsmath}
\usepackage{amssymb}
\usepackage{parskip}
\usepackage[hidelinks]{hyperref}

\begin{document}
\begin{titlepage}
\thispagestyle{empty}
\centering
\vspace*{2cm}
{\LARGE <Course Title>}\\[1cm]
{\Large <Course Code>}\\[1cm]
{\Large Lecture Notes}\\[1.5cm]
<Department>\\
<University>\\
<Academic Session>\\[2cm]
Prepared by\\
<Prepared by>
\end{titlepage}

\tableofcontents
\newpage
```

Body contract:
- Per chapter: `\setcounter{chapter}{N-1}\chapter{<Title>}`, start with `\section{Introduction}`, use unnumbered headings mapped to `\section`, `\subsection`, `\subsubsection` (never `1.1` inside heading titles), end with `\section{Conclusion}` then `\section*{Tutorial Questions}` with `\begin{enumerate}...\end{enumerate}` (no answers). Finish the book with `\end{document}`. Do **not** append a Glossary chapter in PDF unless requested.
- Tables: `\begin{center}\begin{tabularx}{\textwidth}{@{} l X ... @{}}\toprule ... \midrule ... \bottomrule\end{tabularx}\end{center}` (or `longtable` if > 12 rows). Keep column header cells plain text, not bold.
- ASCII diagrams: `\begin{verbatim}...\end{verbatim}` (`<= 78` chars/line).
- Compilation: If `pdflatex` is available, compile 3 passes (`pdflatex -interaction=nonstopmode`) in an OS temp folder, check the `.log` for `!` errors or undefined references, fix any issue, copy `<Slug>.pdf` into `./`, and delete the temp folder. If `pdflatex` is unavailable (e.g., web apps), render a matching HTML/CSS replica (`@page { margin: 2.3cm 2.5cm 2.5cm 2.5cm; }`, Latin Modern/Georgia serif, matching title page, `booktabs`-style rules) to PDF via the platform's PDF export and offer the `.tex` file for Overleaf or MiKTeX.

## 5. Pre-Delivery Audit

Verify before finishing: (1) verbatim LaTeX preamble and title page preserved with zero placeholders, (2) `% & _ # $` escaped outside math/verbatim and math delimiters balanced, (3) zero em dashes anywhere, (4) noun-phrase titles and locked terminology consistent, (5) worked numbers verified, (6) clean `pdflatex` log (if compiled) and zero leftover clutter in `./`.
