"""Repository hygiene tests: 4 intent skills, <=350 word SKILL.md, self-containment, zero em dashes."""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"
EXPECTED_SKILLS = ("pseudo-scribe", "lecture-slides", "study-pack", "academic-prose")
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


def test_all_skills_conform_to_agent_skills_spec_and_word_budget() -> None:
    found = sorted(p.name for p in SKILLS_DIR.iterdir() if p.is_dir())
    assert found == sorted(EXPECTED_SKILLS)

    for skill_name in EXPECTED_SKILLS:
        skill_dir = SKILLS_DIR / skill_name
        skill_md = skill_dir / "SKILL.md"
        assert skill_md.exists(), f"Missing SKILL.md in {skill_dir}"

        content = skill_md.read_text(encoding="utf-8")
        fm_match = re.match(r"^---\r?\n(.*?)\r?\n---", content, flags=re.DOTALL)
        assert fm_match is not None, f"{skill_name}: missing YAML frontmatter"
        assert not re.search(r"<[^>]+>", fm_match.group(1)), f"{skill_name}: XML tags forbidden in frontmatter"

        fm = _parse_skill_frontmatter(content)
        assert fm.get("name") == skill_name
        assert fm.get("version"), f"{skill_name}: missing metadata.version in frontmatter"
        desc = fm.get("description", "")
        assert desc.startswith("Use when "), f"{skill_name}: description must start with 'Use when '"
        assert len(desc) <= 450, f"{skill_name}: description exceeds 450 chars"

        assert not (skill_dir / "README.md").exists(), f"{skill_name}: README.md inside skill folder is forbidden"

        if (skill_dir / "scripts").exists():
            assert "<skill-dir>/scripts/" in content, f"{skill_name}: must resolve scripts via <skill-dir>/scripts/"

        words = len(re.findall(r"\S+", content))
        assert words <= 350, f"{skill_name}/SKILL.md has {words} words (max 350 for token efficiency)"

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
        if em_dash in path.read_text(encoding="utf-8", errors="replace"):
            offenders.append(str(path.relative_to(REPO_ROOT)))
    assert offenders == [], f"Em dash found in files: {offenders}"


def test_skill_scripts_are_self_contained() -> None:
    for skill_name in EXPECTED_SKILLS:
        scripts_dir = SKILLS_DIR / skill_name / "scripts"
        if not scripts_dir.exists():
            continue
        for py_file in scripts_dir.glob("*.py"):
            src = py_file.read_text(encoding="utf-8")
            for other in EXPECTED_SKILLS:
                if other == skill_name:
                    continue
                assert f"skills/{other}" not in src, f"{py_file} references another skill: {other}"


def test_skills_contain_only_upload_safe_text_files() -> None:
    allowed = {".md", ".py", ".json", ".txt"}
    for path in SKILLS_DIR.rglob("*"):
        assert path.name != "__pycache__", f"Forbidden bytecode directory inside skills/: {path}"
        if path.is_file():
            assert path.suffix.lower() in allowed, f"Non-text / unsupported upload file inside skills/: {path}"
