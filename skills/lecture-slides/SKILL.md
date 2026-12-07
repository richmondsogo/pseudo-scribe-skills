---
name: lecture-slides
description: Use when the user wants ONLY a lecture presentation deck (.pptx) from a course outline, topic list, lecture notes, or uploaded PDF/DOCX/Markdown documents, without full textbook chapters. Not for full written lecture books or flashcard-only study packs.
metadata:
  version: 2.0.0
---

# Lecture Slides Builder (Standalone PPTX)

Distill a course outline or uploaded notes directly into `./<Slug>_Slides.pptx` in the user's working directory. Skip full prose chapters completely.

## 1. Compact One-Turn Intake

If inputs are missing, ask **once** in one compact message and wait (never invent a syllabus):
- Course outline, topic list, or uploaded files (`.pdf`, `.docx`, `.pptx`, `.md`, `.txt`).
- `Course Code`, `Course Title`, slide count target (default: 10 to 15 slides), and optional cover metadata (`Prepared by`, `Department`, `University`).

**Never fabricate placeholder metadata** (`"Course Instructor"`, `"University"`, `"Your Name"`, `"TBD"`). Leave omitted fields blank cleanly.

## 2. Grounding and Terminology Lock

1. **Source priority**: Uploaded instructor slides and handouts override textbooks and general knowledge. Keep instructor symbols, formulas, and constants verbatim.
2. **Terminology lock**: Before building slides, lock canonical terms and forbidden aliases internally so every slide title, table, and note uses identical wording.
3. **Verify worked numbers**: Check numerical examples or algorithm traces in one batched Python/code-interpreter call (when available) or explicit step-by-step arithmetic before authoring slides.

## 3. Widescreen Slide Craft (16:9)

Use plain, direct, easy-to-understand English across every slide:
- **Concise bullets**: Maximum 6 bullets per slide, maximum 20 words per bullet. Explain hard ideas simply rather than dumping dense paragraphs.
- **Varied slide layouts**: Start with a clean **title slide**, divide topics with **section header slides**, and mix **bullet slides**, **two-column comparison slides**, **compact tables**, **monospace ASCII diagrams** (`<= 72` chars/line), and **tutorial review question slides**.
- **Speaker notes on every slide**: Add concise, practical talking points and extra intuition in the slide notes pane so the slide canvas stays clean.
- **Zero em dashes** anywhere in titles, bullets, table cells, diagrams, or speaker notes.

## 4. Clean Output and Audit

Build `./<Slug>_Slides.pptx` using the environment's PPTX capability (or `python-pptx` in local coding agents), clean up any temporary build files, and verify: (1) `./<Slug>_Slides.pptx` opens cleanly in 16:9 widescreen, (2) zero placeholder cover metadata, (3) zero em dashes, (4) locked terminology and verified numbers throughout. If `python-pptx` is missing locally and no native PPTX tool exists, tell the user to run `pip install python-pptx`.
