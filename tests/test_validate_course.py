"""Tests for skills/course-qa/scripts/validate_course.py."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "skills" / "course-qa" / "scripts" / "validate_course.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("validate_course", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write_valid_course(course_dir: Path, extra_body: str = "", title: str = "TCP Congestion Control") -> None:
    (course_dir / "drafts").mkdir(parents=True, exist_ok=True)
    (course_dir / "outline.json").write_text(
        json.dumps(
            {
                "course_code": "CSC305",
                "course_title": "Computer Networks",
                "chapters": [{"number": 1, "title": title, "topic": "flow control, congestion control"}],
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
                        "definition": "Application-layer useful bits per second delivered.",
                        "definition_status": "defined",
                        "introduced_in": 1,
                    }
                },
                "conflicts": [],
            }
        ),
        encoding="utf-8",
    )
    filler_prose = " ".join(["Packet transmission relies on window bounds and timer accuracy."] * 45)
    body = f"""---
chapter: 1
title: "{title}"
course_code: "CSC305"
---

## Introduction

Transport protocols coordinate reliable end-to-end delivery across shared networks. {filler_prose}

## Flow Control and Congestion Control

| Mechanism | Goal | Window |
| :--- | :--- | :--- |
| Flow Control | Protect receiver buffer | `rwnd` |
| Congestion Control | Protect network links | `cwnd` |

```ascii
Sender ---> [ Bottleneck Router ] ---> Receiver
```

The estimator uses $RTT_{{est}} = (1 - a) \\cdot RTT_{{est}} + a \\cdot RTT_{{sample}}$ with $a = 0.125$.

{extra_body}

## Conclusion

Reliable transport links directly to network-layer routing policies in the next chapter.

## Tutorial Questions

1. Distinguish between flow control and congestion control.
2. Calculate the effective window when `cwnd = 12 KB` and `rwnd = 8 KB`.
3. Explain why `a = 0.125` smooths transient RTT spikes.
4. Contrast TCP Tahoe and TCP Reno after three duplicate ACKs.
5. Define Goodput and explain why it is less than raw link capacity.
6. Trace `cwnd` growth across four round trips starting from `1 MSS`.
"""
    (course_dir / "drafts" / "ch01.md").write_text(body, encoding="utf-8")


def test_validate_course_passes_clean_workspace(tmp_path: Path) -> None:
    mod = _load_module()
    course_dir = tmp_path / "clean_course"
    _write_valid_course(course_dir)

    report = mod.validate_course(course_dir, mode="book", min_words=150)
    assert report["status"] == "PASS"
    assert report["critical_issues"] == []
    assert (course_dir / "final" / "validation_report.json").exists()


def test_validate_course_catches_em_dash_verb_title_and_wide_diagram(tmp_path: Path) -> None:
    mod = _load_module()
    course_dir = tmp_path / "bad_course"
    wide_line = "X" * 85
    bad_extra = (
        f"Network delay\u2014especially queuing\u2014reduces throughput.\n\n"
        f"In this section we examine $x + 1.\n\n"
        f"```ascii\n{wide_line}\n```\n"
    )
    _write_valid_course(course_dir, extra_body=bad_extra, title="Discuss TCP congestion control")

    report = mod.validate_course(course_dir, mode="book", min_words=150)
    assert report["status"] == "FAIL"
    joined_crit = "\n".join(report["critical_issues"])
    joined_warn = "\n".join(report["warnings"])
    assert "Em dash" in joined_crit
    assert "learning-outcome verb" in joined_crit
    assert "Unbalanced inline math" in joined_crit
    assert "> 78 limit" in joined_warn
    assert "Conversational filler" in joined_warn


def test_validate_slides_and_study_guide(tmp_path: Path) -> None:
    mod = _load_module()
    course_dir = tmp_path / "compact_course"
    _write_valid_course(course_dir)
    (course_dir / "slides.json").write_text(
        json.dumps(
            {
                "title": "CSC305 Slides",
                "slides": [
                    {
                        "type": "bullets",
                        "title": "TCP Basics",
                        "bullets": [
                            "Flow control protects the receiver buffer.",
                            "Congestion control protects shared links.",
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    (course_dir / "study_guide.json").write_text(
        json.dumps(
            {
                "title": "CSC305 Study Guide",
                "flashcards": [
                    {
                        "front": "Define Goodput.",
                        "back": "Application-layer useful bits per second.",
                        "tags": "CSC305::Ch01",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    report = mod.validate_course(course_dir, mode="all", min_words=150)
    assert report["status"] == "PASS"


def test_validate_course_hard_fails_on_conflicts_aliases_and_placeholders(tmp_path: Path) -> None:
    mod = _load_module()
    course_dir = tmp_path / "strict_consistency"
    _write_valid_course(course_dir, extra_body="We measure net bit rate across the socket.")

    # Inject unresolved conflict + avoid_aliases into terminology.json
    (course_dir / "terminology.json").write_text(
        json.dumps(
            {
                "terms": {
                    "Goodput": {
                        "preferred_term": "Goodput",
                        "definition": "Application-layer useful bits per second delivered.",
                        "definition_status": "defined",
                        "introduced_in": 1,
                        "avoid_aliases": ["net bit rate"],
                    }
                },
                "conflicts": [{"term": "Goodput", "kept_definition": "A", "rejected_definition": "B"}],
            }
        ),
        encoding="utf-8",
    )
    # Inject fabricated placeholder in course_profile.md
    (course_dir / "course_profile.md").write_text(
        "# Course Profile\n\nPrepared by: Course Instructor\nUniversity: University\n",
        encoding="utf-8",
    )

    report = mod.validate_course(course_dir, mode="book", min_words=150, strict=False)
    assert report["status"] == "FAIL"
    crit = "\n".join(report["critical_issues"])
    assert "unresolved terminology conflict" in crit
    assert "Forbidden alias 'net bit rate'" in crit
    assert "Fabricated placeholder 'Course Instructor'" in crit
    assert "Fabricated placeholder 'University'" in crit

    # Blank cover metadata is valid once conflicts and aliases are fixed
    (course_dir / "course_profile.md").write_text(
        "# Course Profile\n\nPrepared by: \nUniversity: \n",
        encoding="utf-8",
    )
    _write_valid_course(course_dir)
    (course_dir / "terminology.json").write_text(
        json.dumps(
            {
                "terms": {
                    "Goodput": {
                        "preferred_term": "Goodput",
                        "definition": "Application-layer useful bits per second delivered.",
                        "definition_status": "defined",
                        "introduced_in": 1,
                        "avoid_aliases": ["net bit rate"],
                    }
                },
                "conflicts": [],
            }
        ),
        encoding="utf-8",
    )
    clean_report = mod.validate_course(course_dir, mode="book", min_words=150)
    assert clean_report["status"] == "PASS"
