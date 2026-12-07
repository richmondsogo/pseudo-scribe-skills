# `course.json` Schema, Outputs, and Flags

## Single-File State (`$TEMP/course.json`)

```json
{
  "meta": {
    "course_code": "CSC305",
    "course_title": "Computer Networks",
    "prepared_by": "",
    "university": "",
    "department": "",
    "academic_session": "",
    "level": "300 Level",
    "depth": "standard"
  },
  "chapters": [
    {
      "number": 1,
      "title": "TCP Flow and Congestion Control",
      "topic": "rwnd, cwnd, RTT_est, Slow Start, AIMD, Goodput"
    }
  ],
  "terms": {
    "Goodput": {
      "preferred_term": "Goodput",
      "definition": "Application-layer useful bits per second delivered, excluding protocol headers and retransmissions.",
      "definition_status": "defined",
      "introduced_in": 1,
      "avoid_aliases": ["net bit rate", "effective throughput"]
    }
  },
  "conflicts": [],
  "sources": []
}
```

### Normalization Rules
- Never use learning-outcome verbs (`Discuss`, `Analyse`, `Differentiate`, `Enumerate`, `Describe`, `Explain`, `Evaluate`, `Implement`) as chapter titles. Extract clean noun phrases.
- Preserve Tier 1 uploaded instructor formulas, constants, and symbols verbatim.

## Output Deliverables (`--out .`)

| `--formats` Token | Output Written to `--out` | Notes |
| :--- | :--- | :--- |
| `pdf` | `<Slug>.pdf` | Original Pseudo-Scribe LaTeX book (Latin Modern, title page, `\tableofcontents`, `booktabs`, `tabularx`/`longtable`, `\section*{Tutorial Questions}`). Add `--include-glossary` only if user asks for a PDF glossary; pass `--tex-only` to output `<Slug>.tex`. |
| `docx` | `<Slug>.docx` | Styled Word cover, ToC, tables, shaded diagram/code boxes, glossary. |
| `html` | `<Slug>.html` | Self-contained web book with sidebar ToC, MathJax, `@media print`. |
| `markdown` | `<Slug>.md` | Clean unified Markdown book. Add `--obsidian-vault` for `<Slug>_Vault/` folder. |
| `pptx` | `<Slug>_Slides.pptx` | Rendered from `$TEMP/slides.json` or synthesized from chapters. |
| `study-guide` | `<Slug>_Anki.tsv`, `<Slug>_Study_Guide.md` | 3-column Anki TSV (`Front\tBack\tTags`) + revision sheet (`--study-html` adds HTML). |
