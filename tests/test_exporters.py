"""End-to-end tests for all 6 output formats in skills/course-export/scripts/."""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path

from docx import Document
from pptx import Presentation

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "skills" / "course-export" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def _load_export_course():
    spec = importlib.util.spec_from_file_location("export_course", SCRIPTS_DIR / "export_course.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _build_fixture_course(course_dir: Path) -> None:
    (course_dir / "drafts").mkdir(parents=True, exist_ok=True)
    (course_dir / "course_profile.md").write_text(
        """# Course Profile

Course Code: CSC305
Course Title: Computer Networks & Communication
University: University of Lagos
Department: Department of Computer Science
Academic Session: 2025/2026
Level: 300 Level
Prepared by: Dr. Ada Lovelace
""",
        encoding="utf-8",
    )
    (course_dir / "outline.json").write_text(
        json.dumps(
            {
                "course_code": "CSC305",
                "course_title": "Computer Networks & Communication",
                "chapters": [
                    {"number": 1, "title": "TCP Flow and Congestion Control", "topic": "rwnd, cwnd, RTT_est, Goodput"},
                    {"number": 2, "title": "Network Layer Routing", "topic": "Distance-vector, Link-state"},
                ],
            }
        ),
        encoding="utf-8",
    )
    (course_dir / "terminology.json").write_text(
        json.dumps(
            {
                "terms": {
                    "Goodput": {
                        "preferred_term": "Goodput",
                        "definition": "Application-layer useful bits per second delivered, excluding protocol headers and retransmissions.",
                        "definition_status": "defined",
                        "introduced_in": 1,
                    },
                    "RTT_est": {
                        "preferred_term": "RTT_est",
                        "definition": "Smoothed round-trip time estimate updated via RTT_est = (1 - a)*RTT_est + a*RTT_sample with a = 0.125.",
                        "definition_status": "defined",
                        "introduced_in": 1,
                    },
                },
                "conflicts": [],
            }
        ),
        encoding="utf-8",
    )
    (course_dir / "drafts" / "ch01.md").write_text(
        """---
chapter: 1
title: "TCP Flow and Congestion Control"
course_code: "CSC305"
---

## Introduction

Reliable transport protocols balance sender speed against receiver buffer capacity and shared network bandwidth. Roughly 90% of internet traffic relies on TCP congestion control.

## Flow Control vs Congestion Control

| Mechanism | Primary Goal | State Variable |
| :--- | :--- | :--- |
| Flow Control | Protect receiver buffer | `rwnd` |
| Congestion Control | Protect network routers | `cwnd` |

```ascii
Sender (cwnd) ---> [ Bottleneck Link ] ---> Receiver (rwnd)
```

> [!NOTE] Instructor Notation
> Use $RTT_{est} = (1 - a) \\cdot RTT_{est} + a \\cdot RTT_{sample}$ with $a = 0.125$.

$$
\\text{Effective Window} = \\min(\\text{cwnd}, \\text{rwnd})
$$

## Tutorial Questions

1. Compare **Flow Control** and **Congestion Control**.
2. Compute `RTT_est` after one sample of `120 ms` starting from `100 ms` with `a = 0.125`.
3. Explain why Goodput is strictly smaller than raw link throughput.
4. Contrast TCP Tahoe and TCP Reno responses to three duplicate ACKs.
5. Describe what happens when a receiver advertises `rwnd = 0`.
6. Explain the role of Slow Start threshold (`ssthresh`).
""",
        encoding="utf-8",
    )
    (course_dir / "drafts" / "ch02.md").write_text(
        """---
chapter: 2
title: "Network Layer Routing"
course_code: "CSC305"
---

## Introduction

Routing protocols compute paths across interconnected autonomous networks.

## Routing Paradigms

- Distance-vector protocols exchange neighbor tables periodically.
- Link-state protocols flood topology graphs and run Dijkstra's algorithm.

## Tutorial Questions

1. Contrast Bellman-Ford and Dijkstra shortest-path algorithms.
2. Explain the count-to-infinity problem in distance-vector routing.
3. Describe how link-state advertisements keep routing tables consistent.
4. Compare convergence speed after a link failure.
5. Discuss memory and bandwidth overhead in large topologies.
6. Trace Dijkstra's algorithm on a four-node weighted graph.
""",
        encoding="utf-8",
    )
    (course_dir / "slides.json").write_text(
        json.dumps(
            {
                "title": "Computer Networks & Communication",
                "subtitle": "CSC305 Lecture Slides",
                "metadata": "Department of Computer Science | University of Lagos",
                "slides": [
                    {
                        "type": "section",
                        "title": "Chapter 1: TCP Flow and Congestion Control",
                        "subtitle": "rwnd, cwnd, RTT_est, and Goodput",
                        "notes": "Introduce transport layer control loops.",
                    },
                    {
                        "type": "two_column",
                        "title": "Flow Control vs Congestion Control",
                        "left": {
                            "heading": "Flow Control",
                            "bullets": ["Protects receiver buffer", "Controlled by rwnd"],
                        },
                        "right": {
                            "heading": "Congestion Control",
                            "bullets": ["Protects network routers", "Controlled by cwnd"],
                        },
                        "notes": "Highlight min(cwnd, rwnd).",
                    },
                    {
                        "type": "table",
                        "title": "Metrics Summary",
                        "headers": ["Metric", "Definition"],
                        "rows": [["Goodput", "Application-layer useful bits/s"]],
                        "notes": "Remind students about protocol headers.",
                    },
                    {
                        "type": "diagram",
                        "title": "Transport Pipeline",
                        "diagram": "Sender ---> [ Network ] ---> Receiver",
                        "notes": "Walk through ACK feedback.",
                    },
                    {
                        "type": "questions",
                        "title": "Discussion Questions",
                        "questions": ["Why use a = 0.125?", "Compare Tahoe and Reno."],
                        "notes": "In-class check.",
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    (course_dir / "study_guide.json").write_text(
        json.dumps(
            {
                "title": "CSC305 Exam Study Guide",
                "course_code": "CSC305",
                "chapters": [
                    {
                        "chapter": 1,
                        "title": "TCP Flow and Congestion Control",
                        "takeaways": ["Effective window equals min(cwnd, rwnd).", "a = 0.125 smooths RTT_est."],
                        "formulas": ["RTT_est = (1 - a)*RTT_est + a*RTT_sample"],
                        "self_test": [{"question": "Define Goodput.", "answer": "Application-layer useful bits/s."}],
                    }
                ],
                "flashcards": [
                    {
                        "front": "What is the exact smoothed RTT constant a?",
                        "back": "a = 0.125 in RTT_est = (1 - a)*RTT_est + a*RTT_sample.",
                        "tags": "CSC305::Ch01",
                    },
                    {
                        "front": "Define Goodput.",
                        "back": "Application-layer useful bits per second delivered, excluding headers and retransmissions.",
                        "tags": "CSC305::Ch01",
                    },
                ],
            }
        ),
        encoding="utf-8",
    )


def test_export_all_six_formats(tmp_path: Path) -> None:
    export_course = _load_export_course()
    course_dir = tmp_path / "CSC305_Networks"
    _build_fixture_course(course_dir)

    has_pdflatex = shutil.which("pdflatex") is not None
    formats = ["pdf", "markdown", "docx", "html", "pptx", "study-guide"]
    rows = export_course.run_exports(course_dir, formats, tex_only=not has_pdflatex)
    assert len(rows) == 6

    # 1. LaTeX / PDF
    tex_file = course_dir / "exports" / "latex" / "main.tex"
    assert tex_file.exists()
    tex_text = tex_file.read_text(encoding="utf-8")
    assert r"\usepackage{booktabs}" in tex_text
    assert r"90\%" in tex_text
    assert r"\&" in tex_text
    assert "\u2014" not in tex_text
    if has_pdflatex:
        pdf_file = course_dir / "exports" / "output.pdf"
        assert pdf_file.exists()
        assert pdf_file.read_bytes().startswith(b"%PDF-")

    # 2. Markdown
    md_dir = course_dir / "exports" / "markdown"
    assert (md_dir / "book.md").exists()
    book_md_text = (md_dir / "book.md").read_text(encoding="utf-8")
    assert "Prepared by: Dr. Ada Lovelace" in book_md_text
    assert (md_dir / "INDEX.md").exists()
    assert (md_dir / "GLOSSARY.md").exists()
    assert (md_dir / "chapters" / "ch01_tcp_flow_and_congestion_control.md").exists()
    assert "\u2014" not in book_md_text

    # 3. DOCX
    docx_file = course_dir / "exports" / "output.docx"
    assert docx_file.exists()
    word_doc = Document(str(docx_file))
    all_docx_text = "\n".join(p.text for p in word_doc.paragraphs)
    assert "TCP Flow and Congestion Control" in all_docx_text
    assert len(word_doc.tables) == 1

    # 4. HTML
    html_file = course_dir / "exports" / "output.html"
    assert html_file.exists()
    html_text = html_file.read_text(encoding="utf-8")
    assert "@media print" in html_text
    assert "Glossary of Canonical Terms" in html_text
    assert "\u2014" not in html_text

    # 5. PPTX
    pptx_file = course_dir / "exports" / "slides.pptx"
    assert pptx_file.exists()
    prs = Presentation(str(pptx_file))
    assert len(prs.slides) == 6  # 1 cover + 5 slides
    assert prs.slides[1].notes_slide.notes_text_frame.text == "Introduce transport layer control loops."

    # 6. Study Guide / Anki TSV
    sg_dir = course_dir / "exports" / "study_guide"
    tsv_lines = (sg_dir / "anki_flashcards.tsv").read_text(encoding="utf-8").strip().splitlines()
    assert len(tsv_lines) == 2
    for row in tsv_lines:
        cols = row.split("\t")
        assert len(cols) == 3
        assert cols[2] == "CSC305::Ch01"
    assert (sg_dir / "study_guide.md").exists()
    assert (sg_dir / "study_guide.html").exists()


def test_pptx_and_study_guide_fallback_from_chapters_only(tmp_path: Path) -> None:
    export_course = _load_export_course()
    course_dir = tmp_path / "fallback_course"
    _build_fixture_course(course_dir)
    (course_dir / "slides.json").unlink()
    (course_dir / "study_guide.json").unlink()

    rows = export_course.run_exports(course_dir, ["pptx", "study-guide"])
    assert len(rows) == 2
    prs = Presentation(str(course_dir / "exports" / "slides.pptx"))
    assert len(prs.slides) >= 4
    tsv_lines = (
        (course_dir / "exports" / "study_guide" / "anki_flashcards.tsv")
        .read_text(encoding="utf-8")
        .strip()
        .splitlines()
    )
    assert len(tsv_lines) == 2
