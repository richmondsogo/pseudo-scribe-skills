# Schemas for Direct Slide and Study-Guide Distillation

When the user requests ONLY `pptx` or `study-guide`, author these JSON files directly from `outline.json`, `terminology.json`, and `sources/` (skipping full textbook chapters).

## `slides.json` Schema

Keep bullets concise (max 6 bullets per slide, <= 22 words per bullet) and include speaker `notes` on every slide.

```json
{
  "title": "Data Structures and Algorithms",
  "subtitle": "CSC301 Lecture Slides",
  "metadata": "Department of Computer Science | University of Lagos",
  "slides": [
    {
      "type": "section",
      "title": "Chapter 1: Arrays and Linked Lists",
      "subtitle": "Memory layout, indexing, and insertion trade-offs",
      "notes": "Introduce contiguous vs node-based memory."
    },
    {
      "type": "two_column",
      "title": "Arrays vs Linked Lists",
      "left": {
        "heading": "Dynamic Arrays",
        "bullets": ["Contiguous memory block", "O(1) random indexing", "O(n) front insertion"]
      },
      "right": {
        "heading": "Singly Linked Lists",
        "bullets": ["Heap-allocated pointer nodes", "O(n) index lookup", "O(1) head insertion"]
      },
      "notes": "Contrast cache locality against pointer flexibility."
    },
    {
      "type": "table",
      "title": "Time Complexity Comparison",
      "headers": ["Operation", "Dynamic Array", "Singly Linked List"],
      "rows": [
        ["Access by index", "O(1)", "O(n)"],
        ["Insert at head", "O(n)", "O(1)"]
      ],
      "notes": "Walk through why shifting costs O(n)."
    }
  ]
}
```

Supported `type` values: `"section"`, `"bullets"`, `"two_column"`, `"table"`, `"diagram"` (uses `"diagram"` string), `"questions"` (uses `"questions"` array).

## `study_guide.json` Schema

Every flashcard MUST have non-empty `front`, `back`, and `tags`.

```json
{
  "title": "CSC301 Exam Study Guide",
  "course_code": "CSC301",
  "chapters": [
    {
      "chapter": 1,
      "title": "Arrays and Linked Lists",
      "takeaways": [
        "Dynamic arrays double capacity on overflow, yielding O(1) amortized append."
      ],
      "formulas": ["Index address = base + i * element_size"],
      "self_test": [
        {
          "question": "Why is head insertion O(1) in a singly linked list?",
          "answer": "Only the new node next pointer and head pointer are updated; no elements shift."
        }
      ]
    }
  ],
  "flashcards": [
    {
      "front": "What is the time complexity of random access in a dynamic array vs a singly linked list?",
      "back": "Dynamic array: O(1). Singly linked list: O(n).",
      "tags": "CSC301::Ch01"
    }
  ]
}
```
