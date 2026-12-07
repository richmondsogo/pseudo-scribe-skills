# Academic Prose Style Rubric

## Audience and Tone

- Target a 300-level undergraduate unless `course_profile.md` specifies another level.
- Explain every concept as if the reader is encountering it for the first time, progressing from intuition and formal definition to worked example.
- Maintain formal academic clarity without stiff or bloated phrasing.

## Forbidden Patterns

| Pattern | Why Forbidden | Replacement |
| :--- | :--- | :--- |
| Em dashes (`\u2014`) or `--` prose dashes | Violates house typography and AI-slop rules | Commas, colons, parentheses, or separate sentences |
| `"In this section..."`, `"We shall now..."`, `"Let's explore..."` | Empty conversational meta-commentary | State the concept or claim directly |
| `"It is worth noting..."`, `"Importantly..."` | Filler padding | Lead with the substance |
| Undefined jargon | Breaks beginner-friendly rigor | Define each term at first use matching `terminology.json` |
| Prose walls without structure | Hard to study or scan | Short to medium paragraphs, tables for comparisons, worked steps |

## Worked Example Standard

Whenever a chapter introduces a formula, protocol rule, or algorithm:
1. State concrete input values.
2. Show each intermediate calculation or state transition explicitly.
3. State the final result with units and brief interpretation.

## Diagram Standard

Use ASCII diagrams only when spatial layout, flow, or state transitions clarify an idea better than prose:
- Flowcharts, block diagrams, trees, timelines, pipelines, memory layouts, packet headers, CPU datapaths.
- Every line MUST stay at or below 78 characters.
- Never draw decorative ASCII borders with no analytical value.
