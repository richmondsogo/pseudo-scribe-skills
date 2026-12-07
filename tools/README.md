# Optional Offline CLI Tools

`tools/` provides an optional deterministic Python CLI for local offline batch rendering. The 4 skills in [`../skills/`](../skills/) are 100% pure-Markdown single files (`SKILL.md` only) and do **not** require `tools/` to run.

## Commands

Install optional dependencies once from the repository root:

```bash
pip install -r requirements.txt
```

- **Full Course Bundle (`scribe.py`)**: Builds PDF (via `pdflatex`), DOCX, HTML, Markdown, PPTX, Study Guide, and Anki TSV from a `course.json` + `chNN.md` workspace.
- **Standalone Slide Deck (`build_slides.py`)**: Builds a 16:9 PowerPoint deck (`<Slug>_Slides.pptx`) from `slides.json`.
- **Standalone Study Pack (`build_study_pack.py`)**: Builds `<Slug>_Anki.tsv` and `<Slug>_Study_Guide.md` (with optional HTML) from `study_pack.json`.

Run `--help` on any script for subcommands:

```bash
python -B tools/scribe.py --help
python -B tools/build_slides.py --help
python -B tools/build_study_pack.py --help
```
