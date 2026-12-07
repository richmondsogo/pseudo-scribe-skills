"""Repository hygiene tests: frontmatter spec, relative links, zero em dashes, self-containment."""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"
EXPECTED_SKILLS = ("pseudo-scribe", "source-grounding", "academic-writing", "course-qa", "course-export")
TEXT_EXTENSIONS = {".md", ".py", ".json", ".yml", ".yaml", ".txt"}


def _parse_skill_frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"^---\r?\n(.*?)\r?\n---", text, flags=re.DOTALL)
    assert match is not None, "Missing YAML frontmatter"
    data: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            k, _, v = line.partition(":")
            data[k.strip()] = v.strip()
    return data


def test_all_skills_conform_to_agent_skills_spec() -> None:
    found = sorted(p.name for p in SKILLS_DIR.iterdir() if p.is_dir())
    assert found == sorted(EXPECTED_SKILLS)

    for skill_name in EXPECTED_SKILLS:
        skill_dir = SKILLS_DIR / skill_name
        skill_md = skill_dir / "SKILL.md"
        assert skill_md.exists(), f"Missing SKILL.md in {skill_dir}"

        content = skill_md.read_text(encoding="utf-8")
        fm = _parse_skill_frontmatter(content)
        assert fm.get("name") == skill_name
        desc = fm.get("description", "")
        assert desc.startswith("Use when "), f"{skill_name}: description must start with 'Use when '"
        assert len(desc) <= 500, f"{skill_name}: description exceeds 500 chars"

        # Verify all relative markdown links inside SKILL.md resolve cleanly
        for rel_target in re.findall(r"\[[^\]]+\]\((\./[^)]+)\)", content):
            target_path = (skill_dir / rel_target).resolve()
            assert target_path.exists(), f"{skill_name}/SKILL.md broken relative link: {rel_target}"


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
        text = path.read_text(encoding="utf-8", errors="replace")
        if em_dash in text:
            offenders.append(str(path.relative_to(REPO_ROOT)))
    assert offenders == [], f"Em dash found in files: {offenders}"


def test_skill_scripts_are_self_contained() -> None:
    other_skill_refs = ("source-grounding", "academic-writing", "course-qa", "course-export", "pseudo-scribe")
    for skill_name in EXPECTED_SKILLS:
        scripts_dir = SKILLS_DIR / skill_name / "scripts"
        if not scripts_dir.exists():
            continue
        for py_file in scripts_dir.glob("*.py"):
            src = py_file.read_text(encoding="utf-8")
            for other in other_skill_refs:
                if other == skill_name:
                    continue
                assert f"skills/{other}" not in src, f"{py_file} imports/references another skill: {other}"
