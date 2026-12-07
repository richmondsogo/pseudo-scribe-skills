# `slides.json` Schema

```json
{
  "meta": {
    "course_code": "CSC301",
    "course_title": "Data Structures",
    "prepared_by": "",
    "department": "",
    "university": ""
  },
  "terms": {
    "Dynamic Array": {
      "preferred_term": "Dynamic Array",
      "avoid_aliases": ["auto-array"]
    }
  },
  "title": "Data Structures",
  "subtitle": "CSC301 Lecture Deck",
  "slides": [
    {
      "type": "section",
      "title": "Chapter 1: Arrays and Linked Lists",
      "subtitle": "Memory layout and complexity trade-offs",
      "notes": "Contrast contiguous blocks with heap pointers."
    },
    {
      "type": "two_column",
      "title": "Arrays vs Linked Lists",
      "left": {
        "heading": "Dynamic Array",
        "bullets": ["Contiguous memory", "O(1) random access", "O(n) head insertion"]
      },
      "right": {
        "heading": "Singly Linked List",
        "bullets": ["Pointer-linked nodes", "O(n) indexed lookup", "O(1) head insertion"]
      },
      "notes": "Highlight CPU cache locality vs pointer flexibility."
    },
    {
      "type": "table",
      "title": "Operation Complexity",
      "headers": ["Operation", "Dynamic Array", "Linked List"],
      "rows": [["Index read", "O(1)", "O(n)"], ["Insert at head", "O(n)", "O(1)"]],
      "notes": "Explain why array shifting costs O(n)."
    },
    {
      "type": "diagram",
      "title": "Node Memory Layout",
      "diagram": "[Head] -> [ Data | Next ] -> [ Data | Next ] -> NULL",
      "notes": "Trace pointer updates on insertion."
    },
    {
      "type": "questions",
      "title": "Review Questions",
      "questions": ["Why is array indexing O(1)?", "When do linked lists win?"],
      "notes": "Ask students before moving to stacks."
    }
  ]
}
```
Supported `type` values: `"section"`, `"bullets"`, `"two_column"`, `"table"`, `"diagram"`, `"questions"`.
