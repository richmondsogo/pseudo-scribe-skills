# Semantic QA Checklist and Verdict Schema

## Semantic Verification Criteria

1. **Source Grounding Fidelity**:
   - Check `sources/manifest.json`. Every Tier 1 (`instructor_notes`) definition, symbol, constant, and edge-case rule is preserved verbatim across chapters, slides, and flashcards.
   - Check `terminology.json` `conflicts` list: resolve any conflict in favor of Tier 1 priority before approving export.
2. **Outline Coverage**:
   - Every chapter and subtopic in `outline.json` is substantively taught (book mode) or distilled (slides/study-guide mode).
3. **Pedagogical Progression**:
   - Foundational terms are defined before equations or algorithms depend on them.
   - Worked examples contain concrete numbers and verified arithmetic.
4. **Cross-Artifact Consistency**:
   - If producing hybrid outputs (`pdf` + `pptx` + `study-guide`), definitions and formulas in `slides.json` and `study_guide.json` match `terminology.json` and `drafts/chNN.md` exactly.

## Required `final/final_qa.json` Schema

```json
{
  "status": "PASS",
  "critical_issues": [],
  "warnings": [],
  "coverage": {
    "complete": true,
    "missing": []
  },
  "terminology_consistent": true,
  "cross_chapter_consistent": true,
  "source_grounded": true
}
```

Set `"status": "FAIL"` and list exact filenames/chapters in `"critical_issues"` if any Tier 1 instructor rule is violated, arithmetic in a worked example is wrong, or an outline chapter is missing.
