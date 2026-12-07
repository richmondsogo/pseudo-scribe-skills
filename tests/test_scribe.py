"""Tests for skills/pseudo-scribe/scripts/ (profile, grounding, gate, temp cleanup, 6-format export)."""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path

from docx import Document
from pptx import Presentation

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "skills" / "pseudo-scribe" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def _load_scribe():
    spec = importlib.util.spec_from_file_location("scribe", SCRIPTS_DIR / "scribe.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _seed_valid_workspace(work_dir: Path, extra_body: str = "", prepared_by: str = "Dr. Ada Lovelace") -> None:
    work_dir.mkdir(parents=True, exist_ok=True)
    (work_dir / "course.json").write_text(
        json.dumps(
            {
                "meta": {
                    "course_code": "CSC305",
                    "course_title": "Computer Networks",
                    "department": "Computer Science",
                    "university": "University of Lagos",
                    "academic_session": "2025/2026",
                    "prepared_by": prepared_by,
                },
                "chapters": [
                    {"number": 1, "title": "TCP Flow and Congestion Control", "topic": "rwnd, cwnd, RTT_est, Goodput"}
                ],
                "terms": {
                    "Goodput": {
                        "preferred_term": "Goodput",
                        "definition": "Application-layer useful bits per second delivered, excluding protocol headers and retransmissions.",
                        "definition_status": "defined",
                        "introduced_in": 1,
                        "avoid_aliases": ["net bit rate"],
                    }
                },
                "conflicts": [],
                "sources": [],
            }
        ),
        encoding="utf-8",
    )
    filler = " ".join(["Transport protocols bound unacknowledged packets using flow and congestion windows."] * 25)
    (work_dir / "ch01.md").write_text(
        f"""---
chapter: 1
title: "TCP Flow and Congestion Control"
course_code: "CSC305"
---

## Introduction

Reliable transport balances receiver buffer limits against shared router queues. Roughly 90% of internet traffic relies on TCP. {filler}

## Flow Control and Congestion Control

| Mechanism | Protected Resource | State Variable |
| :--- | :--- | :--- |
| Flow Control | Receiver buffer | `rwnd` |
| Congestion Control | Network routers | `cwnd` |

```ascii
Sender (cwnd) ---> [ Bottleneck Link ] ---> Receiver (rwnd)
```

Use $RTT_{{est}} = (1 - a) \\cdot RTT_{{est}} + a \\cdot RTT_{{sample}}$ with $a = 0.125$.

{extra_body}

## Conclusion

Transport rate regulation connects directly to network-layer routing in the next chapter.

## Tutorial Questions

1. Contrast Flow Control and Congestion Control.
2. Compute `RTT_est` after `RTT_sample = 120 ms` starting from `100 ms` with `a = 0.125`.
3. Define Goodput and explain why it is smaller than raw link throughput.
4. Compare TCP Tahoe and TCP Reno after three duplicate ACKs.
5. Describe Zero Window Probing when `rwnd = 0`.
6. Trace `cwnd` across four round trips starting from `1 MSS`.
""",
        encoding="utf-8",
    )


def test_profile_ingest_search_and_merge_terms(tmp_path: Path) -> None:
    scribe = _load_scribe()

    # Profile save/load/clear
    prof = tmp_path / "profile.json"
    assert scribe.load_user_profile(prof) == {}
    scribe.save_user_profile({"prepared_by": "Dr. Ada Lovelace", "university": "Unilag"}, prof)
    assert scribe.load_user_profile(prof)["prepared_by"] == "Dr. Ada Lovelace"
    scribe.save_user_profile({"university": ""}, prof)
    assert scribe.load_user_profile(prof)["university"] == ""

    # Multi-format ingestion + priority search
    work_dir = tmp_path / "work"
    docx_file = tmp_path / "textbook.docx"
    doc = Document()
    doc.add_paragraph("General textbook overview of TCP and network layers.")
    doc.save(str(docx_file))

    pptx_file = tmp_path / "slides.pptx"
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[1])
    s.shapes.title.text = "Instructor Rule"
    s.placeholders[1].text = "RTT_est uses a = 0.125 strictly."
    prs.save(str(pptx_file))

    scribe.ingest_sources(work_dir, [str(docx_file)], priority="textbook")
    scribe.ingest_sources(work_dir, [str(pptx_file)], priority="instructor_notes")
    excerpt = scribe.search_sources(work_dir, "RTT_est a = 0.125", max_chars=400)
    assert len(excerpt) <= 400
    assert "[slides.pptx | instructor_notes]" in excerpt
    assert "0.125" in excerpt

    # Merge terms: first-definition lock + avoid_aliases union + conflict logging
    t1 = tmp_path / "t1.json"
    t1.write_text(
        json.dumps(
            {"Goodput": {"preferred_term": "Goodput", "definition": "App bits/s.", "avoid_aliases": ["net rate"]}}
        ),
        encoding="utf-8",
    )
    scribe.merge_terms(work_dir, t1)
    t2 = tmp_path / "t2.json"
    t2.write_text(
        json.dumps(
            {
                "Goodput": {
                    "preferred_term": "Goodput",
                    "definition": "Raw bandwidth.",
                    "avoid_aliases": ["NET RATE", "raw rate"],
                }
            }
        ),
        encoding="utf-8",
    )
    res = scribe.merge_terms(work_dir, t2)
    assert res["conflicts_recorded"] == 1
    saved = json.loads((work_dir / "course.json").read_text(encoding="utf-8"))
    assert saved["terms"]["Goodput"]["definition"] == "App bits/s."
    assert saved["terms"]["Goodput"]["avoid_aliases"] == ["net rate", "raw rate"]


def test_build_all_six_formats_clean_top_level_and_temp_cleanup(tmp_path: Path) -> None:
    scribe = _load_scribe()
    temp_dir = scribe.init_temp_workspace("CSC305")
    _seed_valid_workspace(temp_dir)
    out_dir = tmp_path / "deliverables"

    has_pdflatex = shutil.which("pdflatex") is not None
    outputs = scribe.build_course(
        temp_dir,
        out_dir,
        ["pdf", "docx", "html", "markdown", "pptx", "study-guide"],
        min_words=120,
        tex_only=not has_pdflatex,
    )

    # Temp dir MUST be auto-deleted on clean build
    assert not temp_dir.exists()
    assert len(outputs) >= 6

    # Clean top-level deliverables directly inside out_dir (no subfolder digging!)
    expected_pdf_or_tex = out_dir / ("CSC305_Computer_Networks.pdf" if has_pdflatex else "CSC305_Computer_Networks.tex")
    assert expected_pdf_or_tex.exists()
    assert (out_dir / "CSC305_Computer_Networks.docx").exists()
    assert (out_dir / "CSC305_Computer_Networks.html").exists()
    assert (out_dir / "CSC305_Computer_Networks.md").exists()
    assert (out_dir / "CSC305_Computer_Networks_Slides.pptx").exists()
    assert (out_dir / "CSC305_Computer_Networks_Anki.tsv").exists()
    assert (out_dir / "CSC305_Computer_Networks_Study_Guide.md").exists()

    # Check exact original Pseudo-Scribe PDF format (via build_latex_book)
    from exporters import build_latex_book
    from ir_parser import load_course_json

    keep_dir = scribe.init_temp_workspace("CSC305_latex_check")
    try:
        _seed_valid_workspace(keep_dir)
        data = load_course_json(keep_dir)
        tex_default = build_latex_book(data, include_glossary=False)
        assert r"\usepackage{graphicx}" in tex_default
        assert r"\usepackage{float}" in tex_default
        assert r"2025/2026\\[2cm]" in tex_default
        assert "Prepared by\\\\\nDr. Ada Lovelace" in tex_default
        assert "Mechanism & Protected Resource & State Variable \\\\" in tex_default
        assert r"Glossary of Canonical Terms" not in tex_default

        tex_with_glossary = build_latex_book(data, include_glossary=True)
        assert r"\chapter*{Glossary of Canonical Terms}" in tex_with_glossary
    finally:
        shutil.rmtree(keep_dir, ignore_errors=True)


def test_verification_gate_fails_fast_and_preserves_temp_on_error(tmp_path: Path) -> None:
    scribe = _load_scribe()
    temp_dir = scribe.init_temp_workspace("CSC305_fail")
    try:
        _seed_valid_workspace(
            temp_dir,
            extra_body="Bad prose\u2014with em dash and net bit rate plus $broken",
            prepared_by="Course Instructor",
        )
        course = json.loads((temp_dir / "course.json").read_text(encoding="utf-8"))
        course["chapters"][0]["title"] = "Discuss TCP congestion control"
        course["conflicts"] = [{"term": "Goodput"}]
        (temp_dir / "course.json").write_text(json.dumps(course), encoding="utf-8")

        critical, _ = scribe.verify_workspace(temp_dir, ["pdf"], min_words=100)
        joined = "\n".join(critical)
        assert "Em dash" in joined
        assert "Forbidden alias 'net bit rate'" in joined
        assert "Fabricated placeholder 'Course Instructor'" in joined
        assert "learning-outcome verb" in joined
        assert "unresolved terminology conflict" in joined
        assert "Unbalanced inline math" in joined

        # build_course raises and preserves temp_dir on failure
        try:
            scribe.build_course(temp_dir, tmp_path / "out", ["markdown"], min_words=100)
            raise AssertionError("Expected RuntimeError on invalid workspace")
        except RuntimeError:
            assert temp_dir.exists()
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
