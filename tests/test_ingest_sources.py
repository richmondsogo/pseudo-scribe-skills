"""Tests for skills/source-grounding/scripts/ingest_sources.py."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from docx import Document
from pptx import Presentation

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "skills" / "source-grounding" / "scripts" / "ingest_sources.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("ingest_sources", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_ingest_sources_multi_format_and_manifest(tmp_path: Path) -> None:
    mod = _load_module()

    # Create Markdown, DOCX, and PPTX sources
    md_file = tmp_path / "handout.md"
    md_file.write_text("# Handout\n\nGoodput excludes headers.\n", encoding="utf-8")

    docx_file = tmp_path / "notes.docx"
    doc = Document()
    doc.add_paragraph("RTT_est uses a = 0.125.")
    tbl = doc.add_table(rows=2, cols=2)
    tbl.rows[0].cells[0].text = "Metric"
    tbl.rows[0].cells[1].text = "Scope"
    tbl.rows[1].cells[0].text = "Goodput"
    tbl.rows[1].cells[1].text = "Application layer"
    doc.save(str(docx_file))

    pptx_file = tmp_path / "deck.pptx"
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "TCP Congestion Control"
    slide.placeholders[1].text = "Slow start doubles cwnd each RTT."
    prs.save(str(pptx_file))

    course_dir = tmp_path / "course"
    outline_file = REPO_ROOT / "tests" / "fixtures" / "sample_outline.md"

    manifest = mod.ingest_sources(
        course_dir,
        [str(md_file), str(docx_file), str(pptx_file)],
        outline_path=str(outline_file),
        priority="instructor_notes",
    )

    assert len(manifest["sources"]) == 3
    assert (course_dir / "sources" / "raw_outline.txt").exists()
    assert (course_dir / "sources" / "manifest.json").exists()

    extracted_texts = [
        (course_dir / item["extracted_path"]).read_text(encoding="utf-8") for item in manifest["sources"]
    ]
    joined = "\n".join(extracted_texts)
    assert "Goodput excludes headers." in joined
    assert "RTT_est uses a = 0.125." in joined
    assert "TCP Congestion Control" in joined

    # Also verify stdlib fallbacks directly
    docx_text, _ = mod._extract_docx_stdlib(docx_file)
    pptx_text, slide_count = mod._extract_pptx_stdlib(pptx_file)
    assert "RTT_est uses a = 0.125." in docx_text
    assert "TCP Congestion Control" in pptx_text
    assert slide_count == 1


def test_merge_terminology_preserves_first_definition_and_logs_conflict(tmp_path: Path) -> None:
    mod = _load_module()
    course_dir = tmp_path / "course"
    course_dir.mkdir(parents=True)

    seed = tmp_path / "seed.json"
    seed.write_text(
        json.dumps(
            {
                "terms": {
                    "Goodput": {
                        "preferred_term": "Goodput",
                        "definition": "Application-layer useful bits per second delivered.",
                        "definition_status": "defined",
                        "introduced_in": 1,
                    },
                    "Cwnd": {
                        "preferred_term": "Congestion Window",
                        "definition": None,
                        "definition_status": "undefined",
                        "introduced_in": 1,
                    },
                }
            }
        ),
        encoding="utf-8",
    )
    res1 = mod.merge_terminology(course_dir, seed)
    assert res1["added"] == 2

    update = tmp_path / "update.json"
    update.write_text(
        json.dumps(
            {
                "terms": {
                    "Goodput": {
                        "preferred_term": "Goodput",
                        "definition": "Total raw link bandwidth.",
                        "definition_status": "defined",
                    },
                    "Congestion Window": {
                        "preferred_term": "Congestion Window",
                        "definition": "Sender-side limit on unacknowledged bytes in flight.",
                        "definition_status": "defined",
                    },
                    "Slow Start": {
                        "preferred_term": "Slow Start",
                        "definition": "Exponential cwnd growth phase.",
                        "definition_status": "defined",
                    },
                }
            }
        ),
        encoding="utf-8",
    )
    res2 = mod.merge_terminology(course_dir, update)
    assert res2["added"] == 1
    assert res2["upgraded"] == 1
    assert res2["conflicts_recorded"] == 1

    saved = json.loads((course_dir / "terminology.json").read_text(encoding="utf-8"))
    assert saved["terms"]["Goodput"]["definition"] == "Application-layer useful bits per second delivered."
    assert saved["terms"]["Congestion Window"]["definition_status"] == "defined"
    assert len(saved["conflicts"]) == 1
