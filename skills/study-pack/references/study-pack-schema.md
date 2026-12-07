# `study_pack.json` Schema

```json
{
  "meta": {
    "course_code": "CSC305",
    "course_title": "Computer Networks",
    "prepared_by": ""
  },
  "terms": {
    "Goodput": {
      "preferred_term": "Goodput",
      "avoid_aliases": ["net bit rate"]
    }
  },
  "title": "CSC305 Exam Study Guide",
  "chapters": [
    {
      "chapter": 1,
      "title": "TCP Flow and Congestion Control",
      "takeaways": [
        "Effective send window equals min(cwnd, rwnd).",
        "Smoothed RTT uses RTT_est = (1 - a)*RTT_est + a*RTT_sample with a = 0.125."
      ],
      "formulas": ["RTT_est = (1 - a)*RTT_est + a*RTT_sample (a = 0.125)"],
      "self_test": [
        {
          "question": "What happens to cwnd after an RTO timeout?",
          "answer": "ssthresh becomes max(cwnd/2, 2*MSS) and cwnd resets to 1 MSS (Slow Start)."
        }
      ]
    }
  ],
  "flashcards": [
    {
      "front": "Define Goodput in CSC305.",
      "back": "Application-layer useful bits per second delivered, excluding protocol headers and retransmissions.",
      "tags": "CSC305::Ch01"
    }
  ]
}
```
Every flashcard requires non-empty `front`, `back`, and `tags`.
