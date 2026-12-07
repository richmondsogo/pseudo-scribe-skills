# Multi-Format Exporter Specifications

## Output Matrix

| Flag | Script | Generated Artifacts | Notes |
| :--- | :--- | :--- | :--- |
| `pdf` | `scripts/export_latex_pdf.py` | `exports/output.pdf`, `exports/latex/main.tex` | Runs `pdflatex -interaction=nonstopmode` 3 passes with `lmodern`, `booktabs`, `tabularx`, `longtable`, `amsmath`, `hyperref`. Pass `--tex-only` to generate LaTeX without compiling. |
| `markdown` | `scripts/export_markdown.py` | `exports/markdown/book.md`, `INDEX.md`, `GLOSSARY.md`, `chapters/chNN_*.md` | Includes YAML frontmatter, anchor ToC, and Obsidian wikilinks. |
| `docx` | `scripts/export_docx.py` | `exports/output.docx` | Styled Word cover, ToC summary, headings, shaded code/diagram boxes, styled tables, and glossary. Requires `python-docx`. |
| `html` | `scripts/export_html.py` | `exports/output.html` | Zero external dependencies. Responsive sidebar ToC, MathJax progressive enhancement, and `@media print` book styling. |
| `pptx` | `scripts/export_pptx.py` | `exports/slides.pptx` | 16:9 widescreen deck with cover, section dividers, tables, two-column layouts, ASCII diagram cards, and speaker notes. Requires `python-pptx`. |
| `study-guide` | `scripts/export_study_guide.py` | `exports/study_guide/anki_flashcards.tsv`, `study_guide.md`, `study_guide.html` | 3-column UTF-8 Anki TSV (`Front\tBack\tTags`), Markdown revision pack, and interactive HTML self-test sheet. |
