# Workflow Routing and Workspace Layout

## Course Workspace Structure

Create an isolated directory `courses/<COURSE_ID>/` (for example `courses/CSC301_Data_Structures/`) holding all canonical artifacts:

```text
courses/<COURSE_ID>/
├── course_profile.md           # Course metadata and pedagogical style rules
├── outline.json                # Normalized chapter list (noun-phrase titles + topics)
├── terminology.json            # Canonical definitions + conflict log
├── sources/
│   ├── manifest.json           # Uploaded source inventory with priority tiers
│   └── extracted/*.txt         # Clean extracted text from PDF, DOCX, PPTX, MD, TXT
├── drafts/
│   └── ch01.md, ch02.md, ...   # Canonical Academic Markdown IR (book/hybrid flows)
├── slides.json                 # Structured deck data (when pptx requested)
├── study_guide.json            # Structured takeaways & flashcards (when study-guide requested)
├── final/
│   ├── validation_report.json  # Deterministic output from validate_course.py
│   └── final_qa.json           # Combined QA verdict (PASS/FAIL)
└── exports/
    ├── output.pdf              # Compiled LaTeX PDF (plus latex/main.tex)
    ├── output.html             # Self-contained printable web book
    ├── output.docx             # Styled Word document
    ├── markdown/               # book.md, INDEX.md, GLOSSARY.md, chapters/*.md
    ├── slides.pptx             # 16:9 presentation deck
    └── study_guide/            # anki_flashcards.tsv, study_guide.md, study_guide.html
```

## Format Capabilities Matrix

| Format Flag | Output Artifact(s) | Primary Input | Fallback |
| :--- | :--- | :--- | :--- |
| `pdf` | `exports/output.pdf`, `exports/latex/main.tex` | `drafts/chNN.md` | If `pdflatex` is missing, generate `output.html` (`@media print`) |
| `markdown` | `exports/markdown/book.md`, `chapters/*.md`, `INDEX.md`, `GLOSSARY.md` | `drafts/chNN.md` | Always available (pure stdlib) |
| `docx` | `exports/output.docx` | `drafts/chNN.md` | Requires `python-docx` |
| `html` | `exports/output.html` | `drafts/chNN.md` | Always available (pure stdlib) |
| `pptx` | `exports/slides.pptx` | `slides.json` | Synthesizes slides from `drafts/chNN.md` if `slides.json` absent |
| `study-guide` | `exports/study_guide/anki_flashcards.tsv`, `study_guide.md`, `study_guide.html` | `study_guide.json` + `terminology.json` | Synthesizes from `drafts/chNN.md` + `terminology.json` |

## Subagent Parallelization Guidance

When authoring 3 or more book chapters:
1. Complete `source-grounding` in the main thread so `course_profile.md`, `outline.json`, `terminology.json`, and `sources/manifest.json` are finalized and locked.
2. Dispatch parallel `academic-writing` tasks (each owning 1 or 2 chapters) passing the locked `terminology.json`, `outline.json`, and relevant extracted source excerpts.
3. After all drafts land, merge any proposed new terms via `ingest_sources.py --merge-terminology` and run `course-qa` across the entire course.
