---
name: study-pack
description: Use when the user wants ONLY Anki flashcards (.tsv), active-recall Q&A, or a condensed exam study guide from a course outline, syllabus, or uploaded notes (.pdf, .docx, .pptx, .md). Not for full written lecture books or PowerPoint decks.
metadata:
  version: 2.0.0
---

# Study Pack Builder (Anki TSV + Revision Guide)

Distill an outline or uploaded notes directly into `./<Slug>_Anki.tsv` and `./<Slug>_Study_Guide.md` (plus printable `.html` if requested). Skip full textbook prose completely.

## 1. Compact One-Turn Intake

If inputs are missing, ask **once** in one compact message and wait (never invent a syllabus):
- Course outline, topic list, or uploaded materials (`.pdf`, `.docx`, `.pptx`, `.md`, `.txt`).
- `Course Code`, `Course Title`, and optional card target (default: 8 to 12 atomic cards per chapter or module).

**Never fabricate placeholder metadata**. Leave omitted fields blank cleanly.

## 2. Grounding and Verification

1. **Source priority**: Instructor notes and handouts override textbooks and general knowledge. Keep instructor formulas, constants, and terminology verbatim.
2. **Terminology lock**: Lock canonical terms and forbidden aliases before drafting cards so questions and answers stay consistent across every chapter.
3. **Verify calculations**: Check numerical answers in one batched Python/code-interpreter call (when available) or explicit step-by-step arithmetic.
4. **Plain everyday English**: Keep every card and takeaway clear, beginner-friendly, and free of em dashes (`\u2014`).

## 3. Exact Deliverable Contracts

### `<Slug>_Anki.tsv` (UTF-8, NO Header Row)
Write one card per line with exactly **3 tab-separated columns**:
```text
Front<TAB>Back<TAB>Tags
```
- Make each card **atomic**: one testable concept, definition, formula, or contrast per card.
- Use hierarchical Anki tags (`<CourseCode>::Ch01`, `<CourseCode>::Ch02`).
- Never leave literal tabs or raw newlines inside fields; use `<br>` for line breaks inside a card's back.

### `<Slug>_Study_Guide.md`
For each chapter or module, include:
1. **Core Takeaways**: 3 to 6 crisp, easy-to-read bullet points.
2. **Key Formulas and Definitions**: Exact instructor symbols and plain-English meanings.
3. **Active-Recall Self-Test**: Numbered practice questions paired with concise answers.

## 4. Pre-Delivery Audit

Confirm before finishing: (1) exact `<Slug>_Anki.tsv` format (UTF-8, no header row, exactly 3 tab-separated columns per line, non-empty hierarchical tags), (2) verified numerical answers, (3) locked terminology, (4) zero em dashes anywhere, (5) no leftover temp clutter in `./`.
