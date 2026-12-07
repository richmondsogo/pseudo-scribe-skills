"""Repository hygiene tests: pure-Markdown single-file skills, word budgets, verbatim LaTeX contract, zero em dashes."""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"
EXPECTED_SKILLS = ("pseudo-scribe", "lecture-slides", "study-pack", "academic-prose")
TEXT_EXTENSIONS = {".md", ".py", ".json", ".yml", ".yaml", ".txt"}
FORBIDDEN_SCRIPT_REFS = ("scripts/", "references/", "scribe.py", "build_slides.py", "build_study_pack.py")
VERBATIM_LATEX_MARKERS = (
    r"\documentclass[12pt]{report}",
    r"\usepackage[top=2.3cm,bottom=2.5cm,left=2.5cm,right=2.5cm]{geometry}",
    r"\usepackage{lmodern}",
    r"\usepackage{microtype}",
    r"\usepackage{booktabs}",
    r"\setlist{itemsep=0.15em,topsep=0.35em,parsep=0pt}",
    r"\usepackage{tabularx}",
    r"\usepackage{longtable}",
    r"\usepackage{parskip}",
    r"\usepackage[hidelinks]{hyperref}",
    r"\begin{titlepage}",
    r"\section*{Tutorial Questions}",
)


def _parse_skill_frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"^---\r?\n(.*?)\r?\n---", text, flags=re.DOTALL)
    assert match is not None, "Missing YAML frontmatter"
    data: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            k, _, v = line.partition(":")
            data[k.strip()] = v.strip()
    return data


def test_all_skills_are_pure_markdown_single_files_within_word_budget() -> None:
    found = sorted(p.name for p in SKILLS_DIR.iterdir() if p.is_dir())
    assert found == sorted(EXPECTED_SKILLS)

    for skill_name in EXPECTED_SKILLS:
        skill_dir = SKILLS_DIR / skill_name
        entries = sorted(p.name for p in skill_dir.iterdir())
        assert entries == ["SKILL.md"], f"{skill_name} must contain ONLY SKILL.md (found {entries})"

        skill_md = skill_dir / "SKILL.md"
        content = skill_md.read_text(encoding="utf-8")
        fm_match = re.match(r"^---\r?\n(.*?)\r?\n---", content, flags=re.DOTALL)
        assert fm_match is not None, f"{skill_name}: missing YAML frontmatter"
        assert not re.search(r"<[^>]+>", fm_match.group(1)), f"{skill_name}: XML tags forbidden in frontmatter"

        fm = _parse_skill_frontmatter(content)
        assert fm.get("name") == skill_name
        assert fm.get("version") == "2.0.0", f"{skill_name}: expected metadata.version == 2.0.0"
        desc = fm.get("description", "")
        assert desc.startswith("Use when "), f"{skill_name}: description must start with 'Use when '"
        assert len(desc) <= 450, f"{skill_name}: description exceeds 450 chars"

        for forbidden in FORBIDDEN_SCRIPT_REFS:
            assert forbidden not in content, f"{skill_name}/SKILL.md must not reference '{forbidden}'"

        words = len(re.findall(r"\S+", content))
        max_words = 750 if skill_name == "pseudo-scribe" else 450
        assert words <= max_words, f"{skill_name}/SKILL.md has {words} words (max {max_words})"


def test_pseudo_scribe_contains_verbatim_original_latex_contract() -> None:
    content = (SKILLS_DIR / "pseudo-scribe" / "SKILL.md").read_text(encoding="utf-8")
    for marker in VERBATIM_LATEX_MARKERS:
        assert marker in content, f"Missing verbatim original Pseudo-Scribe LaTeX marker: {marker}"


def test_zero_em_dashes_across_entire_repository() -> None:
    em_dash = "\u2014"
    offenders: list[str] = []
    for path in REPO_ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in {".git", ".pytest_cache", ".ruff_cache", "__pycache__", ".venv"} for part in path.parts):
            continue
        if path.suffix.lower() not in TEXT_EXTENSIONS:
            continue
        if em_dash in path.read_text(encoding="utf-8", errors="replace"):
            offenders.append(str(path.relative_to(REPO_ROOT)))
    assert offenders == [], f"Em dash found in files: {offenders}"


def test_skills_contain_no_executables_or_bytecode() -> None:
    for path in SKILLS_DIR.rglob("*"):
        assert path.name != "__pycache__", f"Forbidden bytecode directory inside skills/: {path}"
        if path.is_file():
            assert path.name == "SKILL.md", f"Only SKILL.md is allowed inside skills/: {path}"
