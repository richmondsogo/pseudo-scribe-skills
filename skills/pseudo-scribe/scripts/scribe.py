#!/usr/bin/env python3
"""Agent-native Pseudo-Scribe CLI: profile defaults, temp workspaces, grounding, verification, and export."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from exporters import (  # noqa: E402
    export_docx,
    export_html,
    export_markdown,
    export_pdf,
    export_pptx,
    export_study_guide,
)
from ir_parser import CourseData, load_course_json, make_slug  # noqa: E402

EM_DASH = "\u2014"
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".pptx", ".md", ".txt", ".json", ".csv"}
VALID_PRIORITIES = ("instructor_notes", "textbook", "reference")
DEFAULT_PROFILE_PATH = Path.home() / ".pseudo-scribe" / "profile.json"
PROFILE_FIELDS = ("prepared_by", "university", "department", "academic_session", "level", "default_formats")
_STOPWORDS = {"the", "and", "for", "with", "from", "into", "that", "this", "are", "was", "were", "have", "has"}

ALL_FORMATS = ("pdf", "markdown", "docx", "html", "pptx", "study-guide")
FORMAT_ALIASES = {
    "anki": "study-guide",
    "flashcards": "study-guide",
    "slides": "pptx",
    "md": "markdown",
}

LEARNING_OUTCOME_VERBS = {
    "discuss",
    "analyse",
    "analyze",
    "differentiate",
    "enumerate",
    "describe",
    "explain",
    "understand",
    "evaluate",
    "apply",
    "implement",
    "identify",
    "list",
}
FILLER_PATTERNS = (
    re.compile(r"\bin this section\b", re.IGNORECASE),
    re.compile(r"\bwe shall now\b", re.IGNORECASE),
    re.compile(r"\blet'?s dive into\b", re.IGNORECASE),
    re.compile(r"\bit is worth noting\b", re.IGNORECASE),
    re.compile(r"\bin today'?s fast-paced\b", re.IGNORECASE),
)
REFUSAL_MARKERS = (
    "user safety:",
    "i can't help",
    "i cannot help",
    "i am unable",
    "i'm unable",
    "as an ai",
    "cannot assist",
    "can't assist",
)
FORBIDDEN_RAW_TAGS = (
    "[CHAPTER]",
    "[/CHAPTER]",
    "[TERMINOLOGY]",
    "[/TERMINOLOGY]",
    "\\documentclass",
    "\\begin{document}",
)
FORBIDDEN_PLACEHOLDERS = {
    "course instructor",
    "your name",
    "author name",
    "instructor name",
    "university",
    "university name",
    "department name",
    "tbd",
    "todo",
    "placeholder",
    "insert name",
    "n/a",
    "example university",
}


# ---------------------------------------------------------------------------
# Atomic I/O & Persistent User Profile
# ---------------------------------------------------------------------------


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp_", suffix=path.suffix, dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        tmp_path.replace(path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


def _atomic_write_json(path: Path, data: Any) -> None:
    _atomic_write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def load_user_profile(profile_path: Path = DEFAULT_PROFILE_PATH) -> dict[str, Any]:
    if not profile_path.exists():
        return {}
    try:
        data = json.loads(profile_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_user_profile(updates: dict[str, Any], profile_path: Path = DEFAULT_PROFILE_PATH) -> dict[str, Any]:
    current = load_user_profile(profile_path)
    for field in PROFILE_FIELDS:
        if field in updates and updates[field] is not None:
            current[field] = str(updates[field]).strip()
    current["updated_at"] = datetime.now(UTC).isoformat()
    _atomic_write_json(profile_path, current)
    return current


def init_temp_workspace(slug: str) -> Path:
    """Create an isolated OS temporary workspace prefixed with ps_ for safe auto-cleanup."""
    safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", slug.strip()).strip("_") or "course"
    return Path(tempfile.mkdtemp(prefix=f"ps_{safe}_"))


def _is_safe_temp_dir(work_dir: Path) -> bool:
    try:
        resolved = work_dir.resolve()
        temp_root = Path(tempfile.gettempdir()).resolve()
        return resolved.name.startswith("ps_") and temp_root in resolved.parents
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Multi-Format Source Extraction & Token-Lean Excerpt Search
# ---------------------------------------------------------------------------


def _slugify(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "_", value.strip()).strip("_").lower() or "source"


def _extract_pdf(path: Path) -> tuple[str, int]:
    reader_cls = None
    try:
        from pypdf import PdfReader  # type: ignore

        reader_cls = PdfReader
    except ImportError:
        try:
            from PyPDF2 import PdfReader  # type: ignore

            reader_cls = PdfReader
        except ImportError as exc:
            raise RuntimeError(f"Cannot read PDF '{path.name}': install pypdf (`pip install pypdf`).") from exc

    reader = reader_cls(str(path))
    pages = []
    for idx, page in enumerate(reader.pages, start=1):
        try:
            text = (page.extract_text() or "").strip()
        except Exception:
            text = ""
        pages.append(f"--- Page {idx} ---\n{text}")
    return "\n\n".join(pages).strip(), len(reader.pages)


def _extract_docx(path: Path) -> tuple[str, int]:
    try:
        import docx  # type: ignore

        document = docx.Document(str(path))
        blocks: list[str] = [p.text.strip() for p in document.paragraphs if p.text.strip()]
        for table in document.tables:
            for row in table.rows:
                cells = [c.text.strip().replace("\n", " ") for c in row.cells]
                if any(cells):
                    blocks.append(" | ".join(cells))
        return "\n\n".join(blocks).strip(), 1
    except ImportError:
        with zipfile.ZipFile(path, "r") as zf:
            if "word/document.xml" not in zf.namelist():
                return "", 0
            root = ET.fromstring(zf.read("word/document.xml"))
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        body = root.find("w:body", ns)
        if body is None:
            return "", 0
        lines: list[str] = []
        for child in body:
            tag = child.tag.rsplit("}", 1)[-1]
            if tag == "p":
                para = "".join(t.text for t in child.findall(".//w:t", ns) if t.text).strip()
                if para:
                    lines.append(para)
            elif tag == "tbl":
                for row in child.findall(".//w:tr", ns):
                    cells = [
                        "".join(t.text for t in c.findall(".//w:t", ns) if t.text).strip()
                        for c in row.findall("./w:tc", ns)
                    ]
                    if any(cells):
                        lines.append(" | ".join(cells))
        return "\n\n".join(lines).strip(), 1


def _extract_pptx(path: Path) -> tuple[str, int]:
    try:
        from pptx import Presentation  # type: ignore

        prs = Presentation(str(path))
        slides_out: list[str] = []
        for idx, slide in enumerate(prs.slides, start=1):
            parts: list[str] = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    txt = "\n".join(p.text.strip() for p in shape.text_frame.paragraphs if p.text.strip())
                    if txt:
                        parts.append(txt)
                elif shape.has_table:
                    for row in shape.table.rows:
                        cells = [c.text.strip().replace("\n", " ") for c in row.cells]
                        if any(cells):
                            parts.append(" | ".join(cells))
            if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
                notes = slide.notes_slide.notes_text_frame.text.strip()
                if notes:
                    parts.append(f"[Speaker Notes] {notes}")
            slides_out.append(f"--- Slide {idx} ---\n" + "\n".join(parts))
        return "\n\n".join(slides_out).strip(), len(prs.slides)
    except ImportError:
        slide_re = re.compile(r"^ppt/slides/slide(\d+)\.xml$")
        with zipfile.ZipFile(path, "r") as zf:
            entries = sorted(
                ((int(m.group(1)), name) for name in zf.namelist() if (m := slide_re.match(name))),
                key=lambda x: x[0],
            )
            slides_out = []
            for num, entry in entries:
                root = ET.fromstring(zf.read(entry))
                texts = [el.text.strip() for el in root.iter() if el.tag.endswith("}t") and el.text]
                slides_out.append(f"--- Slide {num} ---\n" + "\n".join(t for t in texts if t))
            return "\n\n".join(slides_out).strip(), len(entries)


def extract_document(path: Path) -> tuple[str, int, str]:
    ext = path.suffix.lower()
    if ext == ".pdf":
        text, count = _extract_pdf(path)
        return text, count, "pdf"
    if ext == ".docx":
        text, count = _extract_docx(path)
        return text, count, "docx"
    if ext == ".pptx":
        text, count = _extract_pptx(path)
        return text, count, "pptx"
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    return text, (max(1, len(text.splitlines())) if text else 0), (ext.lstrip(".") or "txt")


def _collect_files(raw_paths: list[str]) -> list[Path]:
    collected: list[Path] = []
    seen: set[Path] = set()
    for raw in raw_paths:
        target = Path(raw).expanduser().resolve()
        if not target.exists():
            raise FileNotFoundError(f"Source path not found: {raw}")
        if target.is_dir():
            for child in sorted(target.rglob("*")):
                if child.is_file() and child.suffix.lower() in SUPPORTED_EXTENSIONS and child not in seen:
                    seen.add(child)
                    collected.append(child)
        elif target.is_file():
            if target.suffix.lower() not in SUPPORTED_EXTENSIONS:
                raise ValueError(f"Unsupported source extension '{target.suffix}' for {target}")
            if target not in seen:
                seen.add(target)
                collected.append(target)
    return collected


def _load_or_init_course_json(work_dir: Path) -> dict[str, Any]:
    course_path = work_dir / "course.json"
    if course_path.exists():
        data = json.loads(course_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    return {"meta": {}, "chapters": [], "terms": {}, "conflicts": [], "sources": []}


def ingest_sources(
    work_dir: Path,
    source_paths: list[str],
    outline_path: str | None = None,
    priority: str = "instructor_notes",
) -> dict[str, Any]:
    """Extract source uploads into <work_dir>/sources/ and record them in course.json."""
    if priority not in VALID_PRIORITIES:
        raise ValueError(f"Invalid priority '{priority}'. Expected one of {VALID_PRIORITIES}.")

    extracted_dir = work_dir / "sources" / "extracted"
    extracted_dir.mkdir(parents=True, exist_ok=True)
    course = _load_or_init_course_json(work_dir)
    sources_list: list[dict[str, Any]] = list(course.get("sources") or [])
    by_id = {entry["id"]: entry for entry in sources_list if isinstance(entry, dict) and "id" in entry}
    by_sha = {entry["sha256"]: entry for entry in sources_list if isinstance(entry, dict) and "sha256" in entry}

    if outline_path:
        outline_file = Path(outline_path).expanduser().resolve()
        if not outline_file.exists():
            raise FileNotFoundError(f"Outline file not found: {outline_path}")
        outline_text, _, _ = extract_document(outline_file)
        _atomic_write_text(work_dir / "sources" / "raw_outline.txt", outline_text + "\n")

    files = _collect_files(source_paths) if source_paths else []
    for idx, src_path in enumerate(files, start=1):
        sha256 = hashlib.sha256(src_path.read_bytes()).hexdigest()
        text, unit_count, src_type = extract_document(src_path)
        slug = _slugify(src_path.stem)
        extracted_file = extracted_dir / f"{slug}_{sha256[:8]}.txt"
        _atomic_write_text(extracted_file, text + "\n")

        src_id = by_sha.get(sha256, {}).get("id") or f"src_{len(by_id) + idx:02d}_{slug}"
        by_id[src_id] = {
            "id": src_id,
            "filename": src_path.name,
            "source_type": src_type,
            "priority": priority,
            "char_count": len(text),
            "page_or_slide_count": unit_count,
            "extracted_path": str(extracted_file.relative_to(work_dir)).replace("\\", "/"),
            "sha256": sha256,
            "preview": re.sub(r"\s+", " ", text)[:220].strip(),
        }

    course["sources"] = sorted(by_id.values(), key=lambda item: item["id"])
    _atomic_write_json(work_dir / "course.json", course)
    return course


def _chunk_source_text(text: str, max_chunk_chars: int = 900) -> list[str]:
    section_re = re.compile(r"(?=^---\s+(?:Page|Slide)\s+\d+\s+---$)", flags=re.MULTILINE)
    raw_sections = [s.strip() for s in section_re.split(text) if s.strip()]
    if not raw_sections:
        raw_sections = [text.strip()] if text.strip() else []

    chunks: list[str] = []
    for sec in raw_sections:
        lines = sec.splitlines()
        marker = lines[0] if lines and re.match(r"^---\s+(?:Page|Slide)\s+\d+\s+---$", lines[0].strip()) else ""
        if len(sec) <= max_chunk_chars:
            chunks.append(sec)
            continue
        paras = [p.strip() for p in re.split(r"\n\s*\n", sec) if p.strip()]
        buf: list[str] = []
        buf_len = 0
        for para in paras:
            if len(para) > max_chunk_chars:
                if buf:
                    chunks.append("\n\n".join(buf))
                    buf, buf_len = [], 0
                for start in range(0, len(para), max_chunk_chars):
                    piece = para[start : start + max_chunk_chars]
                    chunks.append(f"{marker}\n{piece}".strip() if marker and start > 0 else piece)
                continue
            if buf and buf_len + len(para) + 2 > max_chunk_chars:
                chunks.append("\n\n".join(buf))
                buf = [marker, para] if marker else [para]
                buf_len = sum(len(x) + 2 for x in buf)
            else:
                buf.append(para)
                buf_len += len(para) + 2
        if buf:
            chunks.append("\n\n".join(buf))
    return chunks


def search_sources(work_dir: Path, query: str, max_chars: int = 3500) -> str:
    """Return priority-ranked matching source excerpts bounded by max_chars."""
    course = _load_or_init_course_json(work_dir)
    sources = course.get("sources") or []
    if not sources:
        return "No ingested sources found."

    tokens = [tok for tok in re.findall(r"[a-zA-Z0-9_]+", query.lower()) if len(tok) >= 2 and tok not in _STOPWORDS]
    priority_bonus = {"instructor_notes": 3, "textbook": 1, "reference": 0}
    scored: list[tuple[int, int, int, str, str]] = []

    for src in sources:
        rel_path = src.get("extracted_path")
        if not rel_path:
            continue
        extracted_file = work_dir / rel_path
        if not extracted_file.exists():
            continue
        text = extracted_file.read_text(encoding="utf-8", errors="replace")
        prio = str(src.get("priority") or "reference")
        bonus = priority_bonus.get(prio, 0)
        fname = str(src.get("filename") or extracted_file.name)
        for c_idx, chunk in enumerate(_chunk_source_text(text)):
            low = chunk.lower()
            hits = sum(min(3, low.count(tok)) for tok in tokens) if tokens else 0
            scored.append((hits, bonus, -c_idx, f"[{fname} | {prio}]", chunk))

    if not scored:
        return "No extracted source text available."

    matched = [item for item in scored if item[0] > 0]
    ranked = (
        sorted(matched, key=lambda x: (x[0] + x[1], x[1], x[2]), reverse=True)
        if matched
        else sorted(scored, key=lambda x: (x[1], x[2]), reverse=True)
    )

    out_parts: list[str] = []
    total = 0
    for _, _, _, header, chunk in ranked:
        block = f"{header}\n{chunk}"
        if total and total + len(block) + 2 > max_chars:
            break
        if len(block) > max_chars and not out_parts:
            out_parts.append(block[:max_chars])
            break
        out_parts.append(block)
        total += len(block) + 2
    return "\n\n".join(out_parts)


# ---------------------------------------------------------------------------
# Terminology Merge (Inside course.json)
# ---------------------------------------------------------------------------


def _normalize_aliases(raw_aliases: Any) -> list[str]:
    if not isinstance(raw_aliases, list):
        return []
    seen: set[str] = set()
    cleaned: list[str] = []
    for item in raw_aliases:
        alias = str(item or "").strip()
        if alias and alias.lower() not in seen:
            seen.add(alias.lower())
            cleaned.append(alias)
    return cleaned


def _normalize_term_entry(key: str, raw: Any) -> dict[str, Any]:
    if isinstance(raw, str):
        return {
            "preferred_term": key.strip(),
            "definition": raw.strip() or None,
            "definition_status": "defined" if raw.strip() else "undefined",
            "introduced_in": None,
        }
    if not isinstance(raw, dict):
        return {
            "preferred_term": key.strip(),
            "definition": None,
            "definition_status": "undefined",
            "introduced_in": None,
        }
    preferred = str(raw.get("preferred_term") or key).strip()
    definition = raw.get("definition")
    definition_clean = str(definition).strip() if definition is not None and str(definition).strip() else None
    entry: dict[str, Any] = {
        "preferred_term": preferred,
        "definition": definition_clean,
        "definition_status": "defined" if definition_clean else "undefined",
        "introduced_in": raw.get("introduced_in"),
    }
    aliases = _normalize_aliases(raw.get("avoid_aliases"))
    if aliases:
        entry["avoid_aliases"] = aliases
    return entry


def merge_terms(work_dir: Path, terms_file: Path) -> dict[str, Any]:
    """Atomically merge proposed terms into course.json while locking existing defined terms."""
    if not terms_file.exists():
        raise FileNotFoundError(f"Proposed terms file not found: {terms_file}")

    raw_prop = json.loads(terms_file.read_text(encoding="utf-8"))
    proposed = raw_prop["terms"] if isinstance(raw_prop, dict) and isinstance(raw_prop.get("terms"), dict) else raw_prop
    if not isinstance(proposed, dict):
        raise ValueError("Terms JSON must be an object or contain a 'terms' object.")

    course = _load_or_init_course_json(work_dir)
    terms: dict[str, dict[str, Any]] = course.setdefault("terms", {})
    conflicts: list[dict[str, Any]] = course.setdefault("conflicts", [])
    existing_norm = {re.sub(r"\s+", " ", k.strip().lower()): k for k in terms}

    added = upgraded = conflict_count = 0
    for raw_key, raw_entry in proposed.items():
        cand = _normalize_term_entry(str(raw_key), raw_entry)
        norm = re.sub(r"\s+", " ", (cand["preferred_term"] or str(raw_key)).strip().lower())
        if not norm:
            continue
        if norm not in existing_norm:
            canonical = cand["preferred_term"]
            terms[canonical] = cand
            existing_norm[norm] = canonical
            added += 1
            continue

        canonical = existing_norm[norm]
        existing = terms[canonical]
        merged_aliases = _normalize_aliases(
            list(existing.get("avoid_aliases") or []) + list(cand.get("avoid_aliases") or [])
        )
        if merged_aliases:
            existing["avoid_aliases"] = merged_aliases

        ex_def = existing.get("definition")
        ca_def = cand.get("definition")
        if existing.get("definition_status") != "defined" and ca_def:
            existing["definition"] = ca_def
            existing["definition_status"] = "defined"
            if existing.get("introduced_in") is None and cand.get("introduced_in") is not None:
                existing["introduced_in"] = cand["introduced_in"]
            upgraded += 1
        elif ex_def and ca_def and str(ex_def).strip() != ca_def.strip():
            conflicts.append(
                {
                    "term": canonical,
                    "kept_definition": ex_def,
                    "rejected_definition": ca_def,
                    "source": terms_file.name,
                    "recorded_at": datetime.now(UTC).isoformat(),
                }
            )
            conflict_count += 1

    _atomic_write_json(work_dir / "course.json", course)
    return {"total_terms": len(terms), "added": added, "upgraded": upgraded, "conflicts_recorded": conflict_count}


# ---------------------------------------------------------------------------
# Compile-Time Verification Gate (Zero LLM Tokens)
# ---------------------------------------------------------------------------


def _strip_frontmatter(text: str) -> str:
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                return "\n".join(lines[idx + 1 :]).lstrip("\n")
    return text


def _split_fenced(text: str) -> list[tuple[bool, int, str]]:
    out: list[tuple[bool, int, str]] = []
    in_fence = False
    for line_no, line in enumerate(text.splitlines(), start=1):
        if line.strip().startswith("```"):
            out.append((True, line_no, line))
            in_fence = not in_fence
            continue
        out.append((in_fence, line_no, line))
    return out


def _collect_alias_rules(terms: dict[str, Any]) -> list[tuple[str, str, re.Pattern[str] | None]]:
    rules: list[tuple[str, str, re.Pattern[str] | None]] = []
    for key, entry in terms.items():
        if not isinstance(entry, dict):
            continue
        preferred = str(entry.get("preferred_term") or key).strip()
        for raw_alias in entry.get("avoid_aliases") or []:
            alias = str(raw_alias or "").strip()
            if not alias:
                continue
            pat = (
                re.compile(r"\b" + re.escape(alias) + r"\b", re.IGNORECASE)
                if re.match(r"^\w(?:.*\w)?$", alias)
                else None
            )
            rules.append((preferred, alias, pat))
    return rules


def _scan_json_strings(obj: Any) -> list[str]:
    if isinstance(obj, str):
        return [obj]
    if isinstance(obj, list):
        return [s for item in obj for s in _scan_json_strings(item)]
    if isinstance(obj, dict):
        return [s for v in obj.values() for s in _scan_json_strings(v)]
    return []


def verify_workspace(
    work_dir: Path,
    formats: list[str],
    min_words: int = 250,
    strict: bool = False,
) -> tuple[list[str], list[str]]:
    """Run deterministic compile-time verification across course.json and source artifacts."""
    critical: list[str] = []
    warnings: list[str] = []

    course_path = work_dir / "course.json"
    if not course_path.exists():
        return [f"Missing course.json in {work_dir}"], []

    course_raw = course_path.read_text(encoding="utf-8")
    if EM_DASH in course_raw:
        critical.append("course.json: Contains forbidden em dash character.")
    course = json.loads(course_raw)

    meta = course.get("meta") if isinstance(course.get("meta"), dict) else {}
    for key in ("prepared_by", "university", "department", "academic_session", "course_title", "course_code"):
        val = str(meta.get(key) or "").strip()
        if val and val.lower() in FORBIDDEN_PLACEHOLDERS:
            critical.append(
                f"course.json: Fabricated placeholder '{val}' in meta.{key}. Ask the user or leave blank ''."
            )

    chapters = course.get("chapters") or []
    for ch in chapters:
        title = str(ch.get("title") or "").strip()
        first_word = title.split()[0].lower() if title else ""
        if first_word in LEARNING_OUTCOME_VERBS:
            critical.append(
                f"course.json: Chapter {ch.get('number')} title '{title}' starts with learning-outcome verb."
            )

    conflicts = course.get("conflicts") or []
    if conflicts:
        critical.append(
            f"course.json: {len(conflicts)} unresolved terminology conflict(s) recorded. Resolve before build."
        )

    alias_rules = _collect_alias_rules(course.get("terms") or {})
    needs_chapters = any(f in ("pdf", "markdown", "docx", "html") for f in formats)

    if needs_chapters:
        if not chapters:
            critical.append("course.json: No chapters defined for book format export.")
        for ch in chapters:
            num = int(ch["number"])
            draft_path = work_dir / f"ch{num:02d}.md"
            if not draft_path.exists():
                draft_path = work_dir / "drafts" / f"ch{num:02d}.md"
            if not draft_path.exists():
                critical.append(f"Missing chapter file: ch{num:02d}.md")
                continue

            raw = draft_path.read_text(encoding="utf-8")
            for in_fence, ln_no, line in _split_fenced(raw):
                if not in_fence and EM_DASH in line:
                    critical.append(f"{draft_path.name}:{ln_no}: Em dash character found in prose.")

            body = _strip_frontmatter(raw).strip()
            if not body:
                critical.append(f"{draft_path.name}: Chapter body is empty.")
                continue
            for marker in FORBIDDEN_RAW_TAGS:
                if marker in body:
                    critical.append(f"{draft_path.name}: Forbidden raw delimiter/LaTeX '{marker}'.")
            low = body.lower()
            for refusal in REFUSAL_MARKERS:
                if refusal in low:
                    critical.append(f"{draft_path.name}: Refusal marker '{refusal}' detected.")

            first_line = next((ln.strip() for ln in body.splitlines() if ln.strip()), "")
            if not first_line.startswith("## "):
                critical.append(f"{draft_path.name}: Must begin directly with unnumbered '##' heading.")

            in_fence = False
            fence_lang = ""
            d_dollars = i_dollars = 0
            prose_lines: list[str] = []
            for ln_no, line in enumerate(body.splitlines(), start=1):
                stripped = line.strip()
                if stripped.startswith("```"):
                    if not in_fence:
                        in_fence = True
                        fence_lang = stripped[3:].strip().lower()
                    else:
                        in_fence = False
                        fence_lang = ""
                    continue
                if in_fence:
                    if fence_lang in {"", "ascii", "text", "diagram"} and len(line) > 78:
                        msg = f"{draft_path.name}:{ln_no}: Diagram line {len(line)} chars (> 78 limit)."
                        (critical if strict else warnings).append(msg)
                    continue
                prose_lines.append(line)
                for pref, alias, pat in alias_rules:
                    if pat.search(line) if pat else alias in line:
                        critical.append(
                            f"{draft_path.name}:{ln_no}: Forbidden alias '{alias}' used instead of '{pref}'."
                        )
                cleaned = re.sub(r"`[^`]*`", "", line).replace(r"\$", "")
                d_dollars += cleaned.count("$$")
                i_dollars += cleaned.replace("$$", "").count("$")
                for fp in FILLER_PATTERNS:
                    if fp.search(line):
                        warnings.append(f"{draft_path.name}:{ln_no}: Conversational filler matched.")
                if re.match(r"^#{2,4}\s+\d+(?:\.\d+)*[\.\s]", stripped):
                    warnings.append(f"{draft_path.name}:{ln_no}: Manual section number in heading '{stripped[:40]}'.")

            if in_fence:
                critical.append(f"{draft_path.name}: Unclosed code fence.")
            if d_dollars % 2 != 0:
                critical.append(f"{draft_path.name}: Unbalanced display math '$$'.")
            if i_dollars % 2 != 0:
                critical.append(f"{draft_path.name}: Unbalanced inline math '$'.")
            words = len(re.findall(r"\b\w+\b", "\n".join(prose_lines)))
            if words < min_words:
                critical.append(f"{draft_path.name}: Too short ({words} words < {min_words}).")
            tq_match = re.search(r"^##\s+Tutorial Questions\s*$([\s\S]*)$", body, flags=re.MULTILINE)
            if not tq_match:
                critical.append(f"{draft_path.name}: Missing '## Tutorial Questions' section.")
            else:
                q_count = len(re.findall(r"^\d+\.\s+", tq_match.group(1), flags=re.MULTILINE))
                if q_count < 4:
                    critical.append(f"{draft_path.name}: Only {q_count} tutorial questions (expected 6 to 8).")
                elif q_count < 6 or q_count > 8:
                    warnings.append(f"{draft_path.name}: {q_count} tutorial questions (recommended 6 to 8).")

    slides_path = work_dir / "slides.json"
    if "pptx" in formats and slides_path.exists():
        sraw = slides_path.read_text(encoding="utf-8")
        if EM_DASH in sraw:
            critical.append("slides.json: Contains forbidden em dash.")
        sdata = json.loads(sraw)
        slides = sdata.get("slides") or []
        if not slides:
            critical.append("slides.json: Empty 'slides' array.")
        for idx, s in enumerate(slides, start=1):
            if not str(s.get("title") or "").strip():
                critical.append(f"slides.json: Slide {idx} missing title.")
            bullets = s.get("bullets") or []
            if isinstance(bullets, list) and len(bullets) > 6:
                (critical if strict else warnings).append(
                    f"slides.json: Slide {idx} has {len(bullets)} bullets (max 6)."
                )
        for text_val in _scan_json_strings(sdata):
            for pref, alias, pat in alias_rules:
                if pat.search(text_val) if pat else alias in text_val:
                    critical.append(f"slides.json: Forbidden alias '{alias}' used instead of '{pref}'.")

    sg_path = work_dir / "study_pack.json"
    if "study-guide" in formats and sg_path.exists():
        graw = sg_path.read_text(encoding="utf-8")
        if EM_DASH in graw:
            critical.append("study_pack.json: Contains forbidden em dash.")
        gdata = json.loads(graw)
        cards = gdata.get("flashcards") or []
        if not cards:
            critical.append("study_pack.json: Empty 'flashcards' array.")
        for idx, c in enumerate(cards, start=1):
            for req in ("front", "back", "tags"):
                if not c.get(req) or (isinstance(c.get(req), str) and not str(c.get(req)).strip()):
                    critical.append(f"study_pack.json: Card {idx} missing '{req}'.")
        for text_val in _scan_json_strings(gdata):
            for pref, alias, pat in alias_rules:
                if pat.search(text_val) if pat else alias in text_val:
                    critical.append(f"study_pack.json: Forbidden alias '{alias}' used instead of '{pref}'.")

    if strict and warnings:
        critical.extend(f"[strict] {w}" for w in warnings)

    return critical, warnings


def _parse_formats(raw: str) -> list[str]:
    tokens = [FORMAT_ALIASES.get(t.strip().lower(), t.strip().lower()) for t in raw.split(",") if t.strip()]
    if not tokens:
        raise ValueError("No output formats specified.")
    if "all" in tokens:
        return list(ALL_FORMATS)
    invalid = [t for t in tokens if t not in ALL_FORMATS]
    if invalid:
        raise ValueError(f"Unsupported format(s): {', '.join(invalid)}. Valid: {', '.join(ALL_FORMATS)}")
    seen: set[str] = set()
    return [t for t in tokens if not (t in seen or seen.add(t))]


def build_course(
    work_dir: Path,
    out_dir: Path,
    formats: list[str],
    min_words: int = 250,
    tex_only: bool = False,
    obsidian_vault: bool = False,
    include_glossary: bool = False,
    study_html: bool = False,
    strict: bool = False,
    keep_temp: bool = False,
) -> list[Path]:
    """Verify workspace, write clean top-level deliverables to out_dir, and clean safe temp dir."""
    critical, warnings = verify_workspace(work_dir, formats, min_words=min_words, strict=strict)
    for w in warnings:
        print(f"WARNING: {w}", file=sys.stderr)
    if critical:
        for err in critical:
            print(f"ERROR: {err}", file=sys.stderr)
        raise RuntimeError(f"Verification failed with {len(critical)} issue(s). Temp workspace retained at {work_dir}")

    data: CourseData = load_course_json(work_dir)
    if not data.slug or data.slug == "Course_Notes":
        data.slug = make_slug(data.meta.get("course_code", ""), data.meta.get("course_title", ""))

    outputs: list[Path] = []
    for fmt in formats:
        if fmt == "pdf":
            outputs.append(export_pdf(data, out_dir, tex_only=tex_only, include_glossary=include_glossary))
        elif fmt == "markdown":
            outputs.append(export_markdown(data, out_dir, obsidian_vault=obsidian_vault))
        elif fmt == "docx":
            outputs.append(export_docx(data, out_dir))
        elif fmt == "html":
            outputs.append(export_html(data, out_dir))
        elif fmt == "pptx":
            outputs.append(export_pptx(data, out_dir))
        elif fmt == "study-guide":
            outputs.extend(export_study_guide(data, out_dir, include_html=study_html or ("html" in formats)))

    if not keep_temp and _is_safe_temp_dir(work_dir):
        shutil.rmtree(work_dir, ignore_errors=True)

    return outputs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pseudo-Scribe agent-native builder.")
    parser.add_argument("--load-profile", action="store_true")
    parser.add_argument("--save-profile", action="store_true")
    parser.add_argument("--profile-path", default=None)
    parser.add_argument("--prepared-by", default=None)
    parser.add_argument("--university", default=None)
    parser.add_argument("--department", default=None)
    parser.add_argument("--academic-session", default=None)
    parser.add_argument("--level", default=None)
    parser.add_argument("--default-formats", default=None)

    parser.add_argument("--init-temp", default=None, metavar="SLUG", help="Create OS temp dir and print path.")
    parser.add_argument("--ingest", default=None, metavar="WORK_DIR", help="Ingest sources into work_dir.")
    parser.add_argument("--sources", nargs="*", default=[])
    parser.add_argument("--outline", default=None)
    parser.add_argument("--priority", default="instructor_notes", choices=VALID_PRIORITIES)
    parser.add_argument("--search", default=None, metavar="WORK_DIR", help="Search extracted sources.")
    parser.add_argument("--query", default="")
    parser.add_argument("--max-chars", type=int, default=3500)
    parser.add_argument("--merge-terms", default=None, metavar="WORK_DIR", help="Merge terms into course.json.")
    parser.add_argument("--terms-file", default=None)

    parser.add_argument("--build", default=None, metavar="WORK_DIR", help="Verify and export deliverables.")
    parser.add_argument("--out", default=".", help="Output directory (default: current directory).")
    parser.add_argument("--formats", default="pdf", help="Comma-separated formats or 'all'.")
    parser.add_argument("--min-words", type=int, default=250)
    parser.add_argument("--tex-only", action="store_true")
    parser.add_argument("--obsidian-vault", action="store_true")
    parser.add_argument("--include-glossary", action="store_true")
    parser.add_argument("--study-html", action="store_true")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--keep-temp", action="store_true")

    args = parser.parse_args(argv)
    prof_path = Path(args.profile_path) if args.profile_path else DEFAULT_PROFILE_PATH

    if args.load_profile:
        print(json.dumps(load_user_profile(prof_path), indent=2, ensure_ascii=False))
        return 0
    if args.save_profile:
        saved = save_user_profile(
            {
                "prepared_by": args.prepared_by,
                "university": args.university,
                "department": args.department,
                "academic_session": args.academic_session,
                "level": args.level,
                "default_formats": args.default_formats,
            },
            prof_path,
        )
        print(json.dumps(saved, indent=2, ensure_ascii=False))
        return 0
    if args.init_temp is not None:
        print(init_temp_workspace(args.init_temp))
        return 0
    if args.ingest is not None:
        course = ingest_sources(Path(args.ingest), args.sources, outline_path=args.outline, priority=args.priority)
        print(f"Ingested {len(course['sources'])} source(s) into {args.ingest}")
        return 0
    if args.search is not None:
        print(search_sources(Path(args.search), args.query, max_chars=args.max_chars))
        return 0
    if args.merge_terms is not None:
        if not args.terms_file:
            parser.error("--terms-file is required with --merge-terms")
        res = merge_terms(Path(args.merge_terms), Path(args.terms_file))
        print(json.dumps(res, indent=2))
        return 0
    if args.build is not None:
        fmts = _parse_formats(args.formats)
        try:
            outputs = build_course(
                Path(args.build),
                Path(args.out),
                fmts,
                min_words=args.min_words,
                tex_only=args.tex_only,
                obsidian_vault=args.obsidian_vault,
                include_glossary=args.include_glossary,
                study_html=args.study_html,
                strict=args.strict,
                keep_temp=args.keep_temp,
            )
        except RuntimeError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        for p in outputs:
            print(f"{p.stat().st_size:>10} bytes  {p}")
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
