# Source Grounding and Conflict Resolution Policy

## Truth Priority Hierarchy

When multiple information sources exist, resolve every definition, formula, symbol name, and boundary condition strictly in this order:

1. **Tier 1 (`instructor_notes`)**: Lecture handouts, slide decks, lab sheets, and explicit user rules (highest authority). Preserve exact variable symbols, constants, and definitions verbatim (e.g., if the handout uses `a = 0.125` and `RTT_est`, do not substitute `\alpha` or `\widehat{RTT}`).
2. **Tier 2 (`textbook`)**: Uploaded reference textbooks or official standards documents.
3. **Tier 3 (`reference` / general consensus)**: Standard academic consensus used only to bridge gaps not covered by Tiers 1 and 2.

## Terminology Registry Contract (`terminology.json`)

```json
{
  "terms": {
    "Goodput": {
      "preferred_term": "Goodput",
      "definition": "Application-layer useful bits per second delivered, excluding protocol headers and retransmissions.",
      "definition_status": "defined",
      "introduced_in": 1,
      "avoid_aliases": ["effective throughput", "net bit rate"]
    }
  },
  "conflicts": []
}
```

### First-Definition Lock and Alias Rule

- Once a term has `"definition_status": "defined"`, subsequent chapters, slides, and flashcards MUST reuse that exact `preferred_term` and meaning.
- Any `avoid_aliases` listed on a term are strictly forbidden in prose, slides, and flashcards (`validate_course.py` hard-fails on any match).
- Running `python scripts/ingest_sources.py --course <dir> --merge-terminology <proposed.json>` never overwrites an existing defined term; any differing proposal is appended to `conflicts`, which blocks export until resolved.
- If an uploaded source introduces a different value or contradiction against general knowledge, follow the uploaded source and add a brief factual note rather than silently changing the instructor's convention.
