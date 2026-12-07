# Contributing to Pseudo-Scribe Skills

Thank you for helping improve `pseudo-scribe-skills`.

## Repository Rules

1. **Zero em dashes (`\u2014`)**: Never commit raw em-dash characters anywhere in skills, tools, tests, or docs. Use commas, colons, parentheses, or separate sentences.
2. **Pure-Markdown single-file skills**: Every folder under `skills/<name>/` must contain **only `SKILL.md`** (zero executable scripts, zero `references/`, zero `README.md`, zero `.pyc` files). Never reference sibling skill internals or external script files inside `SKILL.md`.
3. **Token budget**: Keep `skills/pseudo-scribe/SKILL.md` at or below **750 words** (including the verbatim LaTeX template) and every other `SKILL.md` at or below **450 words**.
4. **Optional offline CLI lives in `tools/`**: Deterministic Python batch converters belong in [`tools/`](./tools/), kept strictly decoupled from `skills/`.
5. **Frontmatter format**: Every `SKILL.md` requires `name` (matching folder name), `description` (starting with `"Use when "`, <= 450 chars, no XML tags), and `metadata.version`.

## Local Checks

Run linting, formatting, and the full test suite before opening a pull request:
```bash
pip install -r requirements.txt -r requirements-dev.txt
ruff check .
ruff format --check .
python -B -m pytest -v
```
