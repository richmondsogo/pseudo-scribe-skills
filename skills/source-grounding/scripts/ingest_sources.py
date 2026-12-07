#!/usr/bin/env python3
"""Ingest uploaded course documents and manage canonical terminology locking."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".pptx", ".md", ".txt", ".json", ".csv"}
VALID_PRIORITIES = ("instructor_notes", "textbook", "reference")


def _atomic_write_text(path: Path, text: str) -> None:
    """Write UTF-8 text atomically using a temporary file in the target directory."""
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
    """Serialize JSON atomically with stable formatting."""
    _atomic_write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def _slugify(value: str) -> str:
    """Convert filename stem into a filesystem-safe slug."""
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip()).strip("_").lower()
    return cleaned or "source"


def _extract_pdf(path: Path) -> tuple[str, int]:
    """Extract text page by page using pypdf or PyPDF2."""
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
    pages: list[str] = []
    for idx, page in enumerate(reader.pages, start=1):
        try:
            text = (page.extract_text() or "").strip()
        except Exception:
            text = ""
        pages.append(f"--- Page {idx} ---\n{text}")
    return "\n\n".join(pages).strip(), len(reader.pages)


def _extract_docx_stdlib(path: Path) -> tuple[str, int]:
    """Fallback stdlib DOCX extractor reading word/document.xml paragraphs and tables."""
    with zipfile.ZipFile(path, "r") as zf:
        if "word/document.xml" not in zf.namelist():
            return "", 0
        xml_bytes = zf.read("word/document.xml")

    root = ET.fromstring(xml_bytes)
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    lines: list[str] = []
    body = root.find("w:body", ns)
    if body is None:
        return "", 0

    for child in body:
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            texts = [t.text for t in child.findall(".//w:t", ns) if t.text]
            para = "".join(texts).strip()
            if para:
                lines.append(para)
        elif tag == "tbl":
            for row in child.findall(".//w:tr", ns):
                cells: list[str] = []
                for cell in row.findall("./w:tc", ns):
                    cell_text = "".join(t.text for t in cell.findall(".//w:t", ns) if t.text).strip()
                    cells.append(cell_text)
                if any(cells):
                    lines.append(" | ".join(cells))
    return "\n\n".join(lines).strip(), 1


def _extract_docx(path: Path) -> tuple[str, int]:
    """Extract text and tables from DOCX using python-docx with stdlib ZIP/XML fallback."""
    try:
        import docx  # type: ignore

        document = docx.Document(str(path))
        blocks: list[str] = []
        for para in document.paragraphs:
            text = para.text.strip()
            if text:
                blocks.append(text)
        for table in document.tables:
            for row in table.rows:
                row_cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                if any(row_cells):
                    blocks.append(" | ".join(row_cells))
        return "\n\n".join(blocks).strip(), 1
    except ImportError:
        return _extract_docx_stdlib(path)


def _extract_pptx_stdlib(path: Path) -> tuple[str, int]:
    """Fallback stdlib PPTX extractor reading ppt/slides/slide*.xml in slide order."""
    slide_re = re.compile(r"^ppt/slides/slide(\d+)\.xml$")
    with zipfile.ZipFile(path, "r") as zf:
        slide_entries: list[tuple[int, str]] = []
        for name in zf.namelist():
            match = slide_re.match(name)
            if match:
                slide_entries.append((int(match.group(1)), name))
        slide_entries.sort(key=lambda item: item[0])

        slides_out: list[str] = []
        for slide_num, entry in slide_entries:
            root = ET.fromstring(zf.read(entry))
            texts = [elem.text.strip() for elem in root.iter() if elem.tag.endswith("}t") and elem.text]
            body = "\n".join(t for t in texts if t)
            slides_out.append(f"--- Slide {slide_num} ---\n{body}")
        return "\n\n".join(slides_out).strip(), len(slide_entries)


def _extract_pptx(path: Path) -> tuple[str, int]:
    """Extract text per slide from PPTX using python-pptx with stdlib ZIP/XML fallback."""
    try:
        from pptx import Presentation  # type: ignore

        prs = Presentation(str(path))
        slides_out: list[str] = []
        for idx, slide in enumerate(prs.slides, start=1):
            parts: list[str] = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    text = "\n".join(p.text.strip() for p in shape.text_frame.paragraphs if p.text.strip())
                    if text:
                        parts.append(text)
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
        return _extract_pptx_stdlib(path)


def extract_document(path: Path) -> tuple[str, int, str]:
    """Extract text, unit count, and normalized source_type from a supported file."""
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
    lines = max(1, len(text.splitlines())) if text else 0
    return text, lines, ext.lstrip(".") or "txt"


def collect_source_files(raw_paths: list[str]) -> list[Path]:
    """Expand files and directories into sorted, deduplicated supported source paths."""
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


def ingest_sources(
    course_dir: Path,
    source_paths: list[str],
    outline_path: str | None = None,
    priority: str = "instructor_notes",
) -> dict[str, Any]:
    """Ingest source documents and optional outline into <course_dir>/sources/."""
    if priority not in VALID_PRIORITIES:
        raise ValueError(f"Invalid priority '{priority}'. Expected one of {VALID_PRIORITIES}.")

    sources_dir = course_dir / "sources"
    extracted_dir = sources_dir / "extracted"
    extracted_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = sources_dir / "manifest.json"

    existing_manifest: dict[str, Any] = {"sources": []}
    if manifest_path.exists():
        try:
            existing_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            existing_manifest = {"sources": []}

    existing_by_sha: dict[str, dict[str, Any]] = {
        entry["sha256"]: entry
        for entry in existing_manifest.get("sources", [])
        if isinstance(entry, dict) and "sha256" in entry
    }

    if outline_path:
        outline_file = Path(outline_path).expanduser().resolve()
        if not outline_file.exists():
            raise FileNotFoundError(f"Outline file not found: {outline_path}")
        outline_text, _, _ = extract_document(outline_file)
        _atomic_write_text(sources_dir / "raw_outline.txt", outline_text + "\n")

    files = collect_source_files(source_paths) if source_paths else []
    records_by_id: dict[str, dict[str, Any]] = {
        entry["id"]: entry
        for entry in existing_manifest.get("sources", [])
        if isinstance(entry, dict) and "id" in entry
    }

    for idx, src_path in enumerate(files, start=1):
        sha256 = hashlib.sha256(src_path.read_bytes()).hexdigest()
        text, unit_count, src_type = extract_document(src_path)
        slug = _slugify(src_path.stem)
        extracted_file = extracted_dir / f"{slug}_{sha256[:8]}.txt"
        _atomic_write_text(extracted_file, text + "\n")

        source_id = existing_by_sha.get(sha256, {}).get("id") or f"src_{len(records_by_id) + idx:02d}_{slug}"
        preview = re.sub(r"\s+", " ", text)[:240].strip()
        records_by_id[source_id] = {
            "id": source_id,
            "filename": src_path.name,
            "original_path": str(src_path),
            "source_type": src_type,
            "priority": priority,
            "char_count": len(text),
            "page_or_slide_count": unit_count,
            "extracted_path": str(extracted_file.relative_to(course_dir)).replace("\\", "/"),
            "sha256": sha256,
            "preview": preview,
            "ingested_at": datetime.now(UTC).isoformat(),
        }

    manifest = {
        "course_dir": str(course_dir.resolve()),
        "updated_at": datetime.now(UTC).isoformat(),
        "sources": sorted(records_by_id.values(), key=lambda item: item["id"]),
    }
    _atomic_write_json(manifest_path, manifest)
    return manifest


def _normalize_term_key(key: str) -> str:
    """Normalize a term lookup key."""
    return re.sub(r"\s+", " ", key.strip().lower())


def _normalize_term_entry(key: str, raw: Any) -> dict[str, Any]:
    """Normalize a term entry dict into the canonical terminology schema."""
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
    status = "defined" if definition_clean else "undefined"
    return {
        "preferred_term": preferred,
        "definition": definition_clean,
        "definition_status": status,
        "introduced_in": raw.get("introduced_in"),
    }


def merge_terminology(course_dir: Path, proposed_path: Path) -> dict[str, Any]:
    """Atomically merge proposed terms into terminology.json without overwriting defined terms."""
    if not proposed_path.exists():
        raise FileNotFoundError(f"Proposed terminology file not found: {proposed_path}")

    proposed_raw = json.loads(proposed_path.read_text(encoding="utf-8"))
    if isinstance(proposed_raw, dict) and "terms" in proposed_raw and isinstance(proposed_raw["terms"], dict):
        proposed_terms = proposed_raw["terms"]
    elif isinstance(proposed_raw, dict):
        proposed_terms = proposed_raw
    else:
        raise ValueError("Proposed terminology JSON must be an object or contain a 'terms' object.")

    term_path = course_dir / "terminology.json"
    if term_path.exists():
        registry = json.loads(term_path.read_text(encoding="utf-8"))
        if not isinstance(registry, dict):
            registry = {"terms": {}, "conflicts": []}
    else:
        registry = {"terms": {}, "conflicts": []}

    terms: dict[str, dict[str, Any]] = registry.setdefault("terms", {})
    conflicts: list[dict[str, Any]] = registry.setdefault("conflicts", [])

    existing_by_norm = {_normalize_term_key(k): k for k in terms}
    added = 0
    upgraded = 0
    conflict_count = 0

    for raw_key, raw_entry in proposed_terms.items():
        candidate = _normalize_term_entry(str(raw_key), raw_entry)
        norm = _normalize_term_key(candidate["preferred_term"] or str(raw_key))
        if not norm:
            continue

        if norm not in existing_by_norm:
            canonical_key = candidate["preferred_term"]
            terms[canonical_key] = candidate
            existing_by_norm[norm] = canonical_key
            added += 1
            continue

        canonical_key = existing_by_norm[norm]
        existing = terms[canonical_key]
        existing_def = existing.get("definition")
        candidate_def = candidate.get("definition")

        if existing.get("definition_status") != "defined" and candidate_def:
            existing["definition"] = candidate_def
            existing["definition_status"] = "defined"
            if existing.get("introduced_in") is None and candidate.get("introduced_in") is not None:
                existing["introduced_in"] = candidate["introduced_in"]
            upgraded += 1
        elif existing_def and candidate_def and existing_def.strip() != candidate_def.strip():
            conflicts.append(
                {
                    "term": canonical_key,
                    "kept_definition": existing_def,
                    "rejected_definition": candidate_def,
                    "source": str(proposed_path.name),
                    "recorded_at": datetime.now(UTC).isoformat(),
                }
            )
            conflict_count += 1

    _atomic_write_json(term_path, registry)
    return {
        "terminology_path": str(term_path),
        "total_terms": len(terms),
        "added": added,
        "upgraded": upgraded,
        "conflicts_recorded": conflict_count,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ingest uploaded course documents and lock terminology.")
    parser.add_argument("--course", required=False, help="Path to the course workspace directory.")
    parser.add_argument("--sources", nargs="*", default=[], help="Files or directories to ingest.")
    parser.add_argument("--outline", default=None, help="Optional outline file (.md, .txt, .docx, .pdf, .json).")
    parser.add_argument(
        "--priority",
        default="instructor_notes",
        choices=VALID_PRIORITIES,
        help="Source precedence tier for uploaded materials.",
    )
    parser.add_argument(
        "--merge-terminology",
        nargs="+",
        default=None,
        metavar="ARG",
        help="Merge proposed terminology JSON: either <proposed.json> (with --course) or <course_dir> <proposed.json>.",
    )

    args = parser.parse_args(argv)

    if args.merge_terminology:
        if len(args.merge_terminology) == 1:
            if not args.course:
                parser.error("--course is required when passing a single path to --merge-terminology")
            course_dir = Path(args.course)
            proposed_path = Path(args.merge_terminology[0])
        elif len(args.merge_terminology) == 2:
            course_dir = Path(args.merge_terminology[0])
            proposed_path = Path(args.merge_terminology[1])
        else:
            parser.error("--merge-terminology accepts 1 or 2 arguments")
        result = merge_terminology(course_dir, proposed_path)
        print(json.dumps(result, indent=2))
        return 0

    if not args.course:
        parser.error("--course is required")

    course_dir = Path(args.course)
    manifest = ingest_sources(course_dir, args.sources, outline_path=args.outline, priority=args.priority)
    print(f"Ingested {len(manifest['sources'])} source(s) into {course_dir / 'sources'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
