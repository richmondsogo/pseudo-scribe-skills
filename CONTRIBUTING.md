# Contributing to Pseudo-Scribe Skills

Thank you for helping improve `pseudo-scribe-skills`.

## Repository Rules

1. **Zero em dashes (`\u2014`)**: Never commit raw em-dash characters anywhere in skills, references, scripts, or docs. Use commas, colons, parentheses, or separate sentences.
2. **Self-contained skills**: Each skill folder under `skills/<name>/` must run standalone when installed individually via `npx skills add ... --skill <name>`. Never import code across sibling skills.
3. **Token budget**: Every `SKILL.md` must stay at or below **350 words**. Put detailed schemas, reference tables, and examples inside `references/`.
4. **No `README.md` inside skill folders**: Keep human documentation at the repository root; inside `skills/<name>/`, use `SKILL.md`, `references/`, and `scripts/` only.
5. **Frontmatter format**: Every `SKILL.md` requires `name` (matching folder name), `description` (starting with `"Use when "`, <= 450 chars, no XML tags), and `metadata.version`.

## Local Checks

Run linting, formatting, and the full test suite before opening a pull request:
```bash
pip install -r requirements.txt -r requirements-dev.txt
ruff check .
ruff format --check .
pytest -v
```
