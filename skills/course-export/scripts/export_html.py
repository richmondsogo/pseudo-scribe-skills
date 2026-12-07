#!/usr/bin/env python3
"""Export Canonical Academic Markdown IR to a self-contained printable HTML book."""

from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from ir_parser import (  # noqa: E402
    Block,
    Callout,
    CodeBlock,
    CourseContext,
    Heading,
    ListBlock,
    MathBlock,
    Paragraph,
    Table,
    load_course_context,
    tokenize_inline,
)


def _slug_id(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "section"


def _render_inline_html(text: str) -> str:
    parts: list[str] = []
    for kind, value in tokenize_inline(text):
        if kind == "text":
            parts.append(html.escape(value.replace(r"\$", "$")))
        elif kind == "code":
            parts.append(f"<code>{html.escape(value)}</code>")
        elif kind == "math":
            parts.append(f'<span class="math-inline">${html.escape(value)}$</span>')
        elif kind == "bold":
            parts.append(f"<strong>{_render_inline_html(value)}</strong>")
        elif kind == "italic":
            parts.append(f"<em>{_render_inline_html(value)}</em>")
    return "".join(parts)


def _render_blocks_html(blocks: list[Block], ch_num: int) -> str:
    out: list[str] = []
    for idx, block in enumerate(blocks):
        if isinstance(block, Heading):
            tag = f"h{min(4, max(2, block.level))}"
            sec_id = f"ch{ch_num}-{idx}-{_slug_id(block.text)}"
            out.append(f'<{tag} id="{sec_id}">{_render_inline_html(block.text)}</{tag}>')
        elif isinstance(block, Paragraph):
            out.append(f"<p>{_render_inline_html(block.text)}</p>")
        elif isinstance(block, ListBlock):
            tag = "ol" if block.ordered else "ul"
            items = "\n".join(f"  <li>{_render_inline_html(item)}</li>" for item in block.items)
            out.append(f"<{tag}>\n{items}\n</{tag}>")
        elif isinstance(block, Table):
            ths = "".join(f"<th>{_render_inline_html(h)}</th>" for h in block.headers)
            trs = "\n".join(
                "<tr>" + "".join(f"<td>{_render_inline_html(c)}</td>" for c in row) + "</tr>" for row in block.rows
            )
            out.append(
                f'<div class="table-wrap"><table><thead><tr>{ths}</tr></thead><tbody>\n{trs}\n</tbody></table></div>'
            )
        elif isinstance(block, CodeBlock):
            cls = "diagram-block" if block.is_diagram else "code-block"
            out.append(f'<pre class="{cls}"><code>{html.escape(block.content)}</code></pre>')
        elif isinstance(block, MathBlock):
            out.append(f'<div class="math-block">$${html.escape(block.content)}$$</div>')
        elif isinstance(block, Callout):
            out.append(
                f'<aside class="callout callout-{html.escape(block.kind.lower())}">'
                f'<div class="callout-title">{html.escape(block.kind.title())}</div>'
                f"<p>{_render_inline_html(block.content)}</p></aside>"
            )
    return "\n".join(out)


def build_html_book(ctx: CourseContext) -> str:
    """Build complete self-contained HTML lecture notes with responsive TOC and print CSS."""
    course_code = ctx.profile.get("course code", ctx.outline.get("course_code", ""))
    course_title = ctx.profile.get("course title", ctx.outline.get("course_title", "Course Lecture Notes"))
    department = ctx.profile.get("department", ctx.outline.get("department", ""))
    university = ctx.profile.get("university", ctx.outline.get("university", ""))
    session = ctx.profile.get("academic session", ctx.outline.get("academic_session", ""))
    prepared_by = ctx.profile.get("prepared by", ctx.outline.get("prepared_by", ""))

    toc_items: list[str] = []
    chapter_sections: list[str] = []
    for ch in ctx.chapters:
        ch_id = f"chapter-{ch.number}"
        toc_items.append(f'<li><a href="#{ch_id}">Chapter {ch.number}: {html.escape(ch.title)}</a></li>')
        body_html = _render_blocks_html(ch.blocks, ch.number)
        chapter_sections.append(
            f'<section class="chapter" id="{ch_id}">\n'
            f'<div class="chapter-kicker">Chapter {ch.number}</div>\n'
            f"<h1>{html.escape(ch.title)}</h1>\n"
            f"{body_html}\n"
            f"</section>"
        )

    terms = ctx.terminology.get("terms", {})
    defined = [
        (entry.get("preferred_term", key), entry.get("definition"))
        for key, entry in sorted(terms.items(), key=lambda kv: kv[0].lower())
        if entry.get("definition")
    ]
    glossary_html = ""
    if defined:
        toc_items.append('<li><a href="#glossary">Glossary of Canonical Terms</a></li>')
        items = "\n".join(f"<dt>{html.escape(str(t))}</dt><dd>{_render_inline_html(str(d))}</dd>" for t, d in defined)
        glossary_html = f'<section class="chapter" id="glossary"><h1>Glossary of Canonical Terms</h1><dl class="glossary">{items}</dl></section>'

    meta_parts = [p for p in (department, university, session) if p]
    meta_html = (
        '<p class="meta">' + " &middot; ".join(html.escape(m) for m in meta_parts) + "</p>" if meta_parts else ""
    )
    prep_html = f'<p class="prepared">Prepared by {html.escape(prepared_by)}</p>' if prepared_by else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(course_code + ": " if course_code else "")}{html.escape(course_title)}</title>
<style>
  :root {{
    --bg: #fcfcfa;
    --surface: #ffffff;
    --ink: #1e293b;
    --muted: #475569;
    --accent: #1b365d;
    --border: #e2e8f0;
    --code-bg: #f4f6f9;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--ink);
    font-family: Georgia, "Times New Roman", serif;
    line-height: 1.68;
    font-size: 16px;
  }}
  .layout {{
    display: grid;
    grid-template-columns: 270px minmax(0, 1fr);
    min-height: 100vh;
  }}
  nav.sidebar {{
    position: sticky;
    top: 0;
    height: 100vh;
    overflow-y: auto;
    padding: 1.75rem 1.25rem;
    background: var(--surface);
    border-right: 1px solid var(--border);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    font-size: 0.9rem;
  }}
  nav.sidebar .brand {{
    font-weight: 700;
    color: var(--accent);
    margin-bottom: 1rem;
    font-size: 0.95rem;
  }}
  nav.sidebar ul {{
    list-style: none;
    margin: 0;
    padding: 0;
  }}
  nav.sidebar li {{ margin-bottom: 0.55rem; }}
  nav.sidebar a {{
    color: var(--muted);
    text-decoration: none;
  }}
  nav.sidebar a:hover {{ color: var(--accent); text-decoration: underline; }}
  main {{
    max-width: 820px;
    width: 100%;
    margin: 0 auto;
    padding: 2.5rem 2.5rem 4rem;
  }}
  header.cover {{
    padding: 2.5rem 0 2rem;
    border-bottom: 2px solid var(--accent);
    margin-bottom: 2.5rem;
  }}
  header.cover .code {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    font-size: 0.88rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: var(--accent);
    text-transform: uppercase;
  }}
  header.cover h1 {{
    margin: 0.35rem 0 0.75rem;
    font-size: 2.2rem;
    line-height: 1.2;
    color: #0f172a;
  }}
  header.cover .meta, header.cover .prepared {{
    margin: 0.25rem 0;
    color: var(--muted);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    font-size: 0.92rem;
  }}
  .chapter {{
    margin-bottom: 3.5rem;
  }}
  .chapter-kicker {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    font-size: 0.82rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--accent);
  }}
  h1, h2, h3, h4 {{
    color: #0f172a;
    line-height: 1.3;
  }}
  .chapter > h1 {{
    margin-top: 0.2rem;
    font-size: 1.85rem;
    border-bottom: 1px solid var(--border);
    padding-bottom: 0.45rem;
  }}
  h2 {{ margin-top: 2rem; font-size: 1.32rem; }}
  h3 {{ margin-top: 1.4rem; font-size: 1.1rem; }}
  code, pre {{
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  }}
  code {{
    background: var(--code-bg);
    padding: 0.12em 0.32em;
    border-radius: 3px;
    font-size: 0.9em;
  }}
  pre.diagram-block, pre.code-block {{
    background: var(--code-bg);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 1rem 1.15rem;
    overflow-x: auto;
    font-size: 0.86rem;
    line-height: 1.45;
    break-inside: avoid;
  }}
  .table-wrap {{ overflow-x: auto; margin: 1.25rem 0; break-inside: avoid; }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    font-size: 0.92rem;
  }}
  th, td {{
    text-align: left;
    padding: 0.6rem 0.75rem;
    border-bottom: 1px solid var(--border);
    vertical-align: top;
  }}
  thead th {{
    border-top: 2px solid var(--accent);
    border-bottom: 2px solid var(--accent);
    color: var(--accent);
    font-weight: 700;
  }}
  .math-block {{
    margin: 1rem 0;
    padding: 0.75rem 1rem;
    background: #f8fafc;
    border-left: 3px solid var(--accent);
    overflow-x: auto;
    font-family: Cambria, Georgia, serif;
    break-inside: avoid;
  }}
  .callout {{
    margin: 1.25rem 0;
    padding: 0.85rem 1.1rem;
    background: #eff6ff;
    border-left: 4px solid var(--accent);
    border-radius: 0 6px 6px 0;
    break-inside: avoid;
  }}
  .callout-title {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    font-weight: 700;
    font-size: 0.85rem;
    text-transform: uppercase;
    color: var(--accent);
    margin-bottom: 0.25rem;
  }}
  .callout p {{ margin: 0; }}
  dl.glossary dt {{ font-weight: 700; margin-top: 0.9rem; }}
  dl.glossary dd {{ margin-left: 1.2rem; color: var(--muted); }}
  @media (max-width: 860px) {{
    .layout {{ grid-template-columns: 1fr; }}
    nav.sidebar {{ position: static; height: auto; border-right: none; border-bottom: 1px solid var(--border); }}
    main {{ padding: 1.5rem 1.25rem; }}
  }}
  @media print {{
    body {{ background: #ffffff; font-size: 11pt; }}
    .layout {{ display: block; }}
    nav.sidebar {{ display: none; }}
    main {{ max-width: none; padding: 0; }}
    .chapter {{ page-break-before: always; }}
    header.cover {{ page-break-after: always; border-bottom: none; padding-top: 3cm; }}
  }}
</style>
<script>
window.MathJax = {{
  tex: {{ inlineMath: [['$', '$']], displayMath: [['$$', '$$']] }}
}};
</script>
<script defer src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>
</head>
<body>
<div class="layout">
  <nav class="sidebar" aria-label="Course Table of Contents">
    <div class="brand">{html.escape(course_code or course_title)}</div>
    <ul>
      {"".join(toc_items)}
    </ul>
  </nav>
  <main>
    <header class="cover">
      <div class="code">{html.escape(course_code or "Lecture Notes")}</div>
      <h1>{html.escape(course_title)}</h1>
      {meta_html}
      {prep_html}
    </header>
    {"".join(chapter_sections)}
    {glossary_html}
  </main>
</div>
</body>
</html>
"""


def export_html(course_dir: Path) -> Path:
    """Export course drafts and terminology to <course_dir>/exports/output.html."""
    ctx = load_course_context(course_dir)
    if not ctx.chapters:
        raise RuntimeError(f"No chapter drafts found under {course_dir / 'drafts'}")

    out_path = course_dir / "exports" / "output.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(build_html_book(ctx), encoding="utf-8")
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export course drafts to printable standalone HTML.")
    parser.add_argument("--course", required=True, help="Path to course directory.")
    args = parser.parse_args(argv)

    out_path = export_html(Path(args.course))
    print(f"Wrote HTML: {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
