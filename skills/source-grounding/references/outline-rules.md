# Outline Normalization Rules and Schema

## Separating Learning Outcomes from Teachable Chapters

Syllabi frequently mix **Learning Outcomes** (numbered action statements starting with verbs like *Discuss*, *Analyse*, *Differentiate*, *Enumerate*, *Describe*, *Explain*, *Implement*) with **Course Contents** (the actual topics taught).

1. Never use a learning-outcome verb phrase as a chapter title.
2. When an outline only provides learning outcomes, extract the core topic noun phrase:
   - `"1. Discuss TCP congestion control and flow control"` -> `"TCP Congestion Control and Flow Control"`
   - `"2. Analyse OSI layers, framing, and error detection"` -> `"OSI Layers, Framing, and Error Detection"`
   - `"3. Differentiate distance-vector and link-state routing algorithms"` -> `"Distance-Vector and Link-State Routing Algorithms"`
3. Strip trailing punctuation (`;`, `.`, `,`) and dangling conjunctions (`and`, `or`).
4. Group closely related micro-topics into one logical chapter; split overloaded topic lists into distinct chapters ordered from foundational concepts to advanced applications.

## Required `outline.json` Schema

```json
{
  "course_code": "CSC305",
  "course_title": "Computer Networks",
  "department": "Department of Computer Science",
  "university": "University of Lagos",
  "academic_session": "2025/2026",
  "level": "300 Level",
  "chapters": [
    {
      "number": 1,
      "title": "TCP Congestion Control and Flow Control",
      "topic": "flow control, rwnd, RTT estimation, congestion window, slow start, congestion avoidance, Tahoe vs Reno, goodput",
      "source_refs": ["src_01_handout"]
    }
  ]
}
```
