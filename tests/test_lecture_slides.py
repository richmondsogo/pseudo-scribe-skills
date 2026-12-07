"""Tests for standalone skills/lecture-slides/scripts/build_slides.py."""

from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path

from pptx import Presentation

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "skills" / "lecture-slides" / "scripts" / "build_slides.py"


def _load_mod():
    spec = importlib.util.spec_from_file_location("build_slides", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_standalone_build_slides_and_auto_cleanup(tmp_path: Path) -> None:
    mod = _load_mod()
    temp_dir = mod.init_temp_workspace("CSC301")
    (temp_dir / "slides.json").write_text(
        json.dumps(
            {
                "meta": {"course_code": "CSC301", "course_title": "Data Structures", "prepared_by": "Dr. Ada"},
                "terms": {"Dynamic Array": {"preferred_term": "Dynamic Array", "avoid_aliases": ["auto-array"]}},
                "title": "Data Structures",
                "subtitle": "CSC301 Lecture Deck",
                "slides": [
                    {"type": "section", "title": "Chapter 1: Arrays and Linked Lists", "notes": "Intro"},
                    {
                        "type": "two_column",
                        "title": "Arrays vs Linked Lists",
                        "left": {"heading": "Dynamic Array", "bullets": ["Contiguous memory", "O(1) access"]},
                        "right": {"heading": "Linked List", "bullets": ["Pointer nodes", "O(1) head insert"]},
                        "notes": "Contrast locality.",
                    },
                    {
                        "type": "table",
                        "title": "Complexities",
                        "headers": ["Op", "Array", "List"],
                        "rows": [["Index", "O(1)", "O(n)"]],
                        "notes": "Walk through table.",
                    },
                    {
                        "type": "diagram",
                        "title": "Node Layout",
                        "diagram": "[Head] -> [Data|Next] -> NULL",
                        "notes": "Trace",
                    },
                ],
            }
        ),
        encoding="utf-8",
    )

    out_dir = tmp_path / "out"
    pptx_path = mod.build_pptx(temp_dir, out_dir)
    assert not temp_dir.exists()
    assert pptx_path == out_dir / "CSC301_Data_Structures_Slides.pptx"
    assert pptx_path.exists()

    prs = Presentation(str(pptx_path))
    assert len(prs.slides) == 5
    assert prs.slides[1].notes_slide.notes_text_frame.text == "Intro"


def test_build_slides_rejects_alias_and_em_dash(tmp_path: Path) -> None:
    mod = _load_mod()
    temp_dir = mod.init_temp_workspace("CSC301_bad")
    try:
        (temp_dir / "slides.json").write_text(
            json.dumps(
                {
                    "meta": {"course_code": "CSC301", "course_title": "Data Structures", "prepared_by": "Your Name"},
                    "terms": {"Dynamic Array": {"preferred_term": "Dynamic Array", "avoid_aliases": ["auto-array"]}},
                    "slides": [{"type": "bullets", "title": "Bad\u2014Slide", "bullets": ["Use auto-array here"]}],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        _, critical, _ = mod.verify_slides(temp_dir / "slides.json")
        joined = "\n".join(critical)
        assert "em dash" in joined
        assert "Fabricated placeholder" in joined
        assert "Forbidden alias 'auto-array'" in joined
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
