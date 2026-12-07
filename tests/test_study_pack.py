"""Tests for standalone skills/study-pack/scripts/build_study_pack.py."""

from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "skills" / "study-pack" / "scripts" / "build_study_pack.py"


def _load_mod():
    spec = importlib.util.spec_from_file_location("build_study_pack", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_standalone_study_pack_and_auto_cleanup(tmp_path: Path) -> None:
    mod = _load_mod()
    temp_dir = mod.init_temp_workspace("CSC305")
    (temp_dir / "study_pack.json").write_text(
        json.dumps(
            {
                "meta": {"course_code": "CSC305", "course_title": "Computer Networks"},
                "terms": {"Goodput": {"preferred_term": "Goodput", "avoid_aliases": ["net bit rate"]}},
                "title": "CSC305 Exam Study Guide",
                "chapters": [
                    {
                        "chapter": 1,
                        "title": "TCP Flow and Congestion Control",
                        "takeaways": ["Effective window equals min(cwnd, rwnd)."],
                        "formulas": ["RTT_est = (1 - a)*RTT_est + a*RTT_sample"],
                        "self_test": [{"question": "Define Goodput.", "answer": "Application-layer useful bits/s."}],
                    }
                ],
                "flashcards": [
                    {"front": "Define Goodput.", "back": "Application-layer useful bits/s.", "tags": "CSC305::Ch01"}
                ],
            }
        ),
        encoding="utf-8",
    )
    out_dir = tmp_path / "out"
    outs = mod.build_study_pack(temp_dir, out_dir, include_html=True)
    assert not temp_dir.exists()
    assert len(outs) == 3
    tsv = out_dir / "CSC305_Computer_Networks_Anki.tsv"
    md = out_dir / "CSC305_Computer_Networks_Study_Guide.md"
    html_file = out_dir / "CSC305_Computer_Networks_Study_Guide.html"
    assert tsv.exists() and md.exists() and html_file.exists()
    cols = tsv.read_text(encoding="utf-8").strip().split("\t")
    assert len(cols) == 3 and cols[2] == "CSC305::Ch01"


def test_study_pack_rejects_missing_tags_and_alias_drift(tmp_path: Path) -> None:
    mod = _load_mod()
    temp_dir = mod.init_temp_workspace("CSC305_bad")
    try:
        (temp_dir / "study_pack.json").write_text(
            json.dumps(
                {
                    "meta": {"course_code": "CSC305", "course_title": "Computer Networks"},
                    "terms": {"Goodput": {"preferred_term": "Goodput", "avoid_aliases": ["net bit rate"]}},
                    "flashcards": [{"front": "What is net bit rate\u2014really?", "back": "A metric.", "tags": ""}],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        _, critical = mod.verify_study_pack(temp_dir / "study_pack.json")
        joined = "\n".join(critical)
        assert "em dash" in joined
        assert "missing 'tags'" in joined
        assert "Forbidden alias 'net bit rate'" in joined
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
