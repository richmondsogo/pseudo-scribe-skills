#!/usr/bin/env python3
"""Canonical Academic Markdown IR parser and single-file course.json loader."""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True


@dataclass
class Heading:
    level: int
    text: str


@dataclass
class Paragraph:
    text: str


@dataclass
class ListBlock:
    ordered: bool
    items: list[str]


@dataclass
class Table:
    headers: list[str]
    rows: list[list[str]]


@dataclass
class CodeBlock:
    lang: str
    content: str
    is_diagram: bool = False


@dataclass
class MathBlock:
    content: str


@dataclass
class Callout:
    kind: str
    content: str


Block = Heading | Paragraph | ListBlock | Table | CodeBlock | MathBlock | Callout


@dataclass
class ChapterDoc:
    number: int
    title: str
    topic: str
    metadata: dict[str, Any]
    blocks: list[Block]
    raw_body: str


@dataclass
class CourseData:
    work_dir: Path
    meta: dict[str, str]
    chapters_spec: list[dict[str, Any]]
    terms: dict[str, dict[str, Any]]
    conflicts: list[dict[str, Any]]
    sources: list[dict[str, Any]]
    chapters: list[ChapterDoc] = field(default_factory=list)
    slug: str = "Course_Notes"


def make_slug(course_code: str, course_title: str, fallback: str = "Course_Notes") -> str:
    """Build a clean, filesystem-safe filename stem such as CSC305_Computer_Networks."""
    code = re.sub(r"[^a-zA-Z0-9]+", "", str(course_code or ""))
    title_words = re.sub(r"[^a-zA-Z0-9\s]+", " ", str(course_title or "")).split()
    title_slug = "_".join(title_words[:6])
    if code and title_slug:
        return f"{code}_{title_slug}"
    return code or title_slug or fallback


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Extract simple YAML-style frontmatter from a markdown chapter."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, text

    meta: dict[str, Any] = {}
    for line in lines[1:end_idx]:
        if ":" not in line:
            continue
        key, _, raw_val = line.partition(":")
        k = key.strip().lower()
        v = raw_val.strip().strip('"').strip("'")
        meta[k] = int(v) if v.isdigit() else v

    body = "\n".join(lines[end_idx + 1 :]).lstrip("\n")
    return meta, body


def _is_table_separator(line: str) -> bool:
    stripped = line.strip()
    if "|" not in stripped:
        return False
    cells = [c.strip() for c in stripped.strip("|").split("|")]
    return bool(cells) and all(bool(re.match(r"^:?-{3,}:?$", c)) for c in cells)


def _split_table_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def parse_markdown_ir(text: str) -> tuple[dict[str, Any], list[Block]]:
    """Parse Canonical Academic Markdown IR into frontmatter and typed AST blocks."""
    meta, body = parse_frontmatter(text)
    lines = body.splitlines()
    blocks: list[Block] = []
    i = 0
    n = len(lines)

    while i < n:
        stripped = lines[i].strip()
        if not stripped or stripped == "---":
            i += 1
            continue

        if stripped.startswith("```"):
            lang = stripped[3:].strip().lower()
            i += 1
            buf: list[str] = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            if i < n:
                i += 1
            is_diagram = lang in {"", "ascii", "diagram", "text"}
            blocks.append(CodeBlock(lang=lang or "text", content="\n".join(buf), is_diagram=is_diagram))
            continue

        if stripped.startswith("$$"):
            if stripped.endswith("$$") and len(stripped) > 4:
                blocks.append(MathBlock(content=stripped[2:-2].strip()))
                i += 1
                continue
            i += 1
            math_lines: list[str] = []
            while i < n and not lines[i].strip().endswith("$$"):
                math_lines.append(lines[i])
                i += 1
            if i < n:
                last = lines[i].strip()
                if last != "$$":
                    math_lines.append(last[:-2].rstrip())
                i += 1
            blocks.append(MathBlock(content="\n".join(math_lines).strip()))
            continue

        heading_match = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if heading_match:
            blocks.append(Heading(level=len(heading_match.group(1)), text=heading_match.group(2).strip()))
            i += 1
            continue

        if "|" in stripped and i + 1 < n and _is_table_separator(lines[i + 1]):
            headers = _split_table_row(stripped)
            i += 2
            rows: list[list[str]] = []
            while i < n and "|" in lines[i].strip() and lines[i].strip():
                row = _split_table_row(lines[i])
                while len(row) < len(headers):
                    row.append("")
                rows.append(row[: len(headers)])
                i += 1
            blocks.append(Table(headers=headers, rows=rows))
            continue

        if stripped.startswith(">"):
            quote_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                quote_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            kind = "NOTE"
            if quote_lines:
                tag_match = re.match(r"^\[!([A-Za-z]+)\]\s*(.*)$", quote_lines[0])
                if tag_match:
                    kind = tag_match.group(1).upper()
                    remainder = tag_match.group(2).strip()
                    quote_lines = ([remainder] if remainder else []) + quote_lines[1:]
            blocks.append(Callout(kind=kind, content=" ".join(ln for ln in quote_lines if ln).strip()))
            continue

        bullet_match = re.match(r"^[-*+]\s+(.+)$", stripped)
        ordered_match = re.match(r"^(\d+)[\.\)]\s+(.+)$", stripped)
        if bullet_match or ordered_match:
            ordered = bool(ordered_match)
            items: list[str] = []
            while i < n:
                curr = lines[i].strip()
                if not curr:
                    break
                m_item = re.match(r"^\d+[\.\)]\s+(.+)$", curr) if ordered else re.match(r"^[-*+]\s+(.+)$", curr)
                if m_item:
                    items.append(m_item.group(1).strip())
                    i += 1
                elif items and (lines[i].startswith("  ") or lines[i].startswith("\t")):
                    items[-1] = items[-1] + " " + curr
                    i += 1
                else:
                    break
            blocks.append(ListBlock(ordered=ordered, items=items))
            continue

        para_lines: list[str] = []
        while i < n:
            curr_s = lines[i].strip()
            if not curr_s or curr_s == "---":
                break
            if (
                curr_s.startswith("```")
                or curr_s.startswith("$$")
                or curr_s.startswith(">")
                or re.match(r"^#{1,4}\s+", curr_s)
                or re.match(r"^[-*+]\s+", curr_s)
                or re.match(r"^\d+[\.\)]\s+", curr_s)
                or ("|" in curr_s and i + 1 < n and _is_table_separator(lines[i + 1]))
            ):
                break
            para_lines.append(curr_s)
            i += 1
        if para_lines:
            blocks.append(Paragraph(text=" ".join(para_lines)))

    return meta, blocks


def tokenize_inline(text: str) -> list[tuple[str, str]]:
    """Tokenize inline markdown into ('text'|'code'|'math'|'bold'|'italic', value) tuples."""
    tokens: list[tuple[str, str]] = []
    i = 0
    n = len(text)
    buf: list[str] = []

    def flush_text() -> None:
        if buf:
            tokens.append(("text", "".join(buf)))
            buf.clear()

    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n and text[i + 1] == "$":
            buf.append("\\$")
            i += 2
            continue
        if ch == "`":
            end = text.find("`", i + 1)
            if end != -1:
                flush_text()
                tokens.append(("code", text[i + 1 : end]))
                i = end + 1
                continue
        if ch == "$" and (i + 1 < n and text[i + 1] != "$"):
            end = i + 1
            found = -1
            while end < n:
                if text[end] == "\\" and end + 1 < n:
                    end += 2
                    continue
                if text[end] == "$":
                    found = end
                    break
                end += 1
            if found != -1 and found > i + 1:
                flush_text()
                tokens.append(("math", text[i + 1 : found]))
                i = found + 1
                continue
        if text.startswith("**", i):
            end = text.find("**", i + 2)
            if end != -1 and end > i + 2:
                flush_text()
                tokens.append(("bold", text[i + 2 : end]))
                i = end + 2
                continue
        if ch == "*" and i + 1 < n and text[i + 1] not in ("*", " "):
            end = text.find("*", i + 1)
            if end != -1 and end > i + 1 and text[end - 1] != " ":
                flush_text()
                tokens.append(("italic", text[i + 1 : end]))
                i = end + 1
                continue
        buf.append(ch)
        i += 1

    flush_text()
    return tokens


def load_course_json(work_dir: Path) -> CourseData:
    """Load unified course.json and parsed chapter markdown files from work_dir."""
    course_path = work_dir / "course.json"
    if not course_path.exists():
        raise FileNotFoundError(f"Missing course.json in {work_dir}")

    raw = json.loads(course_path.read_text(encoding="utf-8"))
    meta_raw = raw.get("meta") if isinstance(raw.get("meta"), dict) else {}
    meta = {str(k).lower(): str(v or "").strip() for k, v in meta_raw.items()}
    chapters_spec = list(raw.get("chapters") or [])
    terms = dict(raw.get("terms") or {})
    conflicts = list(raw.get("conflicts") or [])
    sources = list(raw.get("sources") or [])

    chapters: list[ChapterDoc] = []
    for ch in chapters_spec:
        num = int(ch["number"])
        title = str(ch.get("title") or f"Chapter {num}")
        topic = str(ch.get("topic") or "")
        draft_path = work_dir / f"ch{num:02d}.md"
        if not draft_path.exists():
            draft_path = work_dir / "drafts" / f"ch{num:02d}.md"
        if not draft_path.exists():
            continue
        raw_text = draft_path.read_text(encoding="utf-8")
        ch_meta, blocks = parse_markdown_ir(raw_text)
        _, body = parse_frontmatter(raw_text)
        chapters.append(
            ChapterDoc(
                number=num,
                title=str(ch_meta.get("title") or title),
                topic=topic,
                metadata=ch_meta,
                blocks=blocks,
                raw_body=body,
            )
        )

    slug = make_slug(meta.get("course_code", ""), meta.get("course_title", ""))
    return CourseData(
        work_dir=work_dir,
        meta=meta,
        chapters_spec=chapters_spec,
        terms=terms,
        conflicts=conflicts,
        sources=sources,
        chapters=chapters,
        slug=slug,
    )
