#!/usr/bin/env python3
"""Standalone Anki flashcard and study guide builder with verification gate and temp cleanup."""

from __future__ import annotations

import argparse
import hashlib
import html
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

sys.dont_write_bytecode = True

EM_DASH = "\u2014"
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".pptx", ".md", ".txt", ".json", ".csv"}
VALID_PRIORITIES = ("instructor_notes", "textbook", "reference")
DEFAULT_PROFILE_PATH = Path.home() / ".pseudo-scribe" / "profile.json"
PROFILE_FIELDS = ("prepared_by", "university", "department", "academic_session", "level", "default_formats")
_STOPWORDS = {"the", "and", "for", "with", "from", "into", "that", "this", "are", "was", "were", "have", "has"}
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
    safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", slug.strip()).strip("_") or "studypack"
    return Path(tempfile.mkdtemp(prefix=f"ps_{safe}_"))


def _is_safe_temp_dir(work_dir: Path) -> bool:
    try:
        resolved = work_dir.resolve()
        temp_root = Path(tempfile.gettempdir()).resolve()
        return resolved.name.startswith("ps_") and temp_root in resolved.parents
    except Exception:
        return False


def _make_slug(course_code: str, title: str) -> str:
    code = re.sub(r"[^a-zA-Z0-9]+", "", str(course_code or ""))
    words = re.sub(r"[^a-zA-Z0-9\s]+", " ", str(title or "")).split()
    t_slug = "_".join(words[:6])
    if code and t_slug:
        return f"{code}_{t_slug}"
    return code or t_slug or "Course"


def _extract_document(path: Path) -> tuple[str, int, str]:
    ext = path.suffix.lower()
    if ext == ".pdf":
        try:
            from pypdf import PdfReader  # type: ignore
        except ImportError:
            from PyPDF2 import PdfReader  # type: ignore

        reader = PdfReader(str(path))
        pages = [f"--- Page {i} ---\n{(p.extract_text() or '').strip()}" for i, p in enumerate(reader.pages, 1)]
        return "\n\n".join(pages).strip(), len(reader.pages), "pdf"
    if ext == ".docx":
        try:
            import docx  # type: ignore

            doc = docx.Document(str(path))
            parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            return "\n\n".join(parts), 1, "docx"
        except ImportError:
            with zipfile.ZipFile(path, "r") as zf:
                root = ET.fromstring(zf.read("word/document.xml"))
            ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
            parts = [
                "".join(t.text for t in p.findall(".//w:t", ns) if t.text).strip() for p in root.findall(".//w:p", ns)
            ]
            return "\n\n".join(p for p in parts if p), 1, "docx"
    if ext == ".pptx":
        slide_re = re.compile(r"^ppt/slides/slide(\d+)\.xml$")
        with zipfile.ZipFile(path, "r") as zf:
            entries = sorted(
                ((int(m.group(1)), name) for name in zf.namelist() if (m := slide_re.match(name))),
                key=lambda x: x[0],
            )
            out = []
            for num, entry in entries:
                root = ET.fromstring(zf.read(entry))
                texts = [el.text.strip() for el in root.iter() if el.tag.endswith("}t") and el.text]
                out.append(f"--- Slide {num} ---\n" + "\n".join(t for t in texts if t))
            return "\n\n".join(out), len(entries), "pptx"
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    return text, max(1, len(text.splitlines())), ext.lstrip(".") or "txt"


def ingest_sources(work_dir: Path, source_paths: list[str], priority: str = "instructor_notes") -> dict[str, Any]:
    extracted_dir = work_dir / "sources" / "extracted"
    extracted_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = work_dir / "sources" / "manifest.json"
    records: list[dict[str, Any]] = (
        json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else []
    )
    by_id = {r["id"]: r for r in records if isinstance(r, dict) and "id" in r}

    files: list[Path] = []
    for raw in source_paths:
        p = Path(raw).expanduser().resolve()
        if not p.exists():
            raise FileNotFoundError(f"Source path not found: {raw}")
        if p.is_dir():
            files.extend(c for c in sorted(p.rglob("*")) if c.is_file() and c.suffix.lower() in SUPPORTED_EXTENSIONS)
        elif p.suffix.lower() in SUPPORTED_EXTENSIONS:
            files.append(p)

    for idx, src in enumerate(files, 1):
        sha = hashlib.sha256(src.read_bytes()).hexdigest()
        text, count, stype = _extract_document(src)
        slug = re.sub(r"[^a-zA-Z0-9]+", "_", src.stem).strip("_").lower() or "source"
        out_txt = extracted_dir / f"{slug}_{sha[:8]}.txt"
        _atomic_write_text(out_txt, text + "\n")
        sid = f"src_{len(by_id) + idx:02d}_{slug}"
        by_id[sid] = {
            "id": sid,
            "filename": src.name,
            "source_type": stype,
            "priority": priority,
            "page_or_slide_count": count,
            "extracted_path": str(out_txt.relative_to(work_dir)).replace("\\", "/"),
        }
    out_list = sorted(by_id.values(), key=lambda x: x["id"])
    _atomic_write_json(manifest_path, out_list)
    return {"sources": out_list}


def search_sources(work_dir: Path, query: str, max_chars: int = 3500) -> str:
    manifest_path = work_dir / "sources" / "manifest.json"
    if not manifest_path.exists():
        return "No ingested sources found."
    records = json.loads(manifest_path.read_text(encoding="utf-8"))
    tokens = [t for t in re.findall(r"[a-zA-Z0-9_]+", query.lower()) if len(t) >= 2 and t not in _STOPWORDS]
    bonus_map = {"instructor_notes": 3, "textbook": 1, "reference": 0}
    scored: list[tuple[int, int, str, str]] = []
    for rec in records:
        fpath = work_dir / rec["extracted_path"]
        if not fpath.exists():
            continue
        text = fpath.read_text(encoding="utf-8", errors="replace")
        prio = rec.get("priority", "reference")
        for para in [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]:
            chunk = para[:900]
            low = chunk.lower()
            hits = sum(min(3, low.count(tok)) for tok in tokens) if tokens else 0
            scored.append((hits, bonus_map.get(prio, 0), f"[{rec['filename']} | {prio}]", chunk))
    matched = [s for s in scored if s[0] > 0]
    ranked = sorted(matched or scored, key=lambda x: (x[0] + x[1], x[1]), reverse=True)
    out, total = [], 0
    for _, _, hdr, chunk in ranked:
        blk = f"{hdr}\n{chunk}"
        if total and total + len(blk) + 2 > max_chars:
            break
        out.append(blk[:max_chars] if not out and len(blk) > max_chars else blk)
        total += len(blk) + 2
    return "\n\n".join(out) or "No extracted text."


def _scan_strings(obj: Any) -> list[str]:
    if isinstance(obj, str):
        return [obj]
    if isinstance(obj, list):
        return [s for i in obj for s in _scan_strings(i)]
    if isinstance(obj, dict):
        return [s for v in obj.values() for s in _scan_strings(v)]
    return []


def verify_study_pack(pack_path: Path) -> tuple[dict[str, Any], list[str]]:
    if not pack_path.exists():
        return {}, [f"Missing study_pack.json at {pack_path}"]
    raw = pack_path.read_text(encoding="utf-8")
    critical: list[str] = []
    if EM_DASH in raw:
        critical.append("study_pack.json: Contains forbidden em dash character.")
    data = json.loads(raw)

    meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
    for k in ("prepared_by", "university", "department", "academic_session", "course_title", "course_code"):
        val = str(meta.get(k) or "").strip()
        if val and val.lower() in FORBIDDEN_PLACEHOLDERS:
            critical.append(f"study_pack.json: Fabricated placeholder '{val}' in meta.{k}.")

    terms = data.get("terms") if isinstance(data.get("terms"), dict) else {}
    alias_rules: list[tuple[str, str, re.Pattern[str] | None]] = []
    for k, entry in terms.items():
        if not isinstance(entry, dict):
            continue
        pref = str(entry.get("preferred_term") or k).strip()
        for raw_a in entry.get("avoid_aliases") or []:
            alias = str(raw_a or "").strip()
            if alias:
                pat = (
                    re.compile(r"\b" + re.escape(alias) + r"\b", re.IGNORECASE)
                    if re.match(r"^\w(?:.*\w)?$", alias)
                    else None
                )
                alias_rules.append((pref, alias, pat))

    cards = data.get("flashcards") or []
    if not cards:
        critical.append("study_pack.json: Empty 'flashcards' array.")
    for idx, c in enumerate(cards, 1):
        for req in ("front", "back", "tags"):
            val = c.get(req)
            if not val or (isinstance(val, str) and not val.strip()):
                critical.append(f"study_pack.json: Flashcard {idx} missing '{req}'.")

    for txt in _scan_strings({"chapters": data.get("chapters") or [], "flashcards": cards}):
        for pref, alias, pat in alias_rules:
            if pat.search(txt) if pat else alias in txt:
                critical.append(f"study_pack.json: Forbidden alias '{alias}' used instead of '{pref}'.")

    return data, critical


def _tsv_escape(value: str) -> str:
    return value.replace("\t", "    ").replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>")


def build_study_pack(work_dir: Path, out_dir: Path, include_html: bool = False, keep_temp: bool = False) -> list[Path]:
    data, critical = verify_study_pack(work_dir / "study_pack.json")
    if critical:
        for err in critical:
            print(f"ERROR: {err}", file=sys.stderr)
        raise RuntimeError(f"Study pack verification failed ({len(critical)} issue(s)). Temp kept at {work_dir}")

    meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
    code = str(meta.get("course_code") or "")
    course_title = str(meta.get("course_title") or data.get("title") or "Course")
    slug = _make_slug(code, course_title)
    title = str(data.get("title") or f"{course_title} Study Guide")

    cards = list(data.get("flashcards") or [])
    tsv_lines: list[str] = []
    for c in cards:
        front = _tsv_escape(str(c.get("front", "")).strip())
        back = _tsv_escape(str(c.get("back", "")).strip())
        raw_t = c.get("tags", "")
        tags = (
            " ".join(str(t).strip() for t in raw_t if str(t).strip()) if isinstance(raw_t, list) else str(raw_t).strip()
        )
        if front and back:
            tsv_lines.append(f"{front}\t{back}\t{tags}")

    out_dir.mkdir(parents=True, exist_ok=True)
    tsv_path = out_dir / f"{slug}_Anki.tsv"
    tsv_path.write_text("\n".join(tsv_lines) + ("\n" if tsv_lines else ""), encoding="utf-8")

    md_lines = [f"# {title}", "", f"Total Flashcards: {len(tsv_lines)}", ""]
    for ch in data.get("chapters") or []:
        ch_num = ch.get("chapter") or ch.get("chapter_number")
        md_lines.extend([f"## Chapter {ch_num}: {ch.get('title')}", ""])
        takeaways = ch.get("takeaways") or ch.get("key_concepts") or []
        if takeaways:
            md_lines.append("### Key Takeaways")
            md_lines.extend(f"- {item}" for item in takeaways)
            md_lines.append("")
        formulas = ch.get("formulas") or []
        if formulas:
            md_lines.append("### Essential Formulas")
            md_lines.extend(f"- `{f}`" for f in formulas)
            md_lines.append("")
        self_test = ch.get("self_test") or ch.get("review_questions") or []
        if self_test:
            md_lines.append("### Self-Test Questions")
            for idx, qa in enumerate(self_test, 1):
                q = qa.get("question", "") if isinstance(qa, dict) else str(qa)
                a = qa.get("answer", "") if isinstance(qa, dict) else ""
                md_lines.append(f"{idx}. {q}")
                if a:
                    md_lines.extend(["   <details><summary>Answer</summary>", f"   {a}", "   </details>"])
            md_lines.append("")

    md_lines.extend(["## Flashcard Bank", "", "| Prompt | Answer | Tags |", "| --- | --- | --- |"])
    for c in cards:
        f = str(c.get("front", "")).replace("|", "\\|").replace("\n", " ")
        b = str(c.get("back", "")).replace("|", "\\|").replace("\n", " ")
        raw_t = c.get("tags", "")
        t_str = " ".join(raw_t) if isinstance(raw_t, list) else str(raw_t)
        md_lines.append(f"| {f} | {b} | `{t_str}` |")
    md_lines.append("")

    md_path = out_dir / f"{slug}_Study_Guide.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")
    written = [tsv_path, md_path]

    if include_html:
        cards_html = "".join(
            f"<tr><td>{html.escape(str(c.get('front', '')))}</td><td>{html.escape(str(c.get('back', '')))}</td>"
            f"<td><code>{html.escape(' '.join(c.get('tags', [])) if isinstance(c.get('tags'), list) else str(c.get('tags', '')))}</code></td></tr>"
            for c in cards
        )
        html_path = out_dir / f"{slug}_Study_Guide.html"
        html_path.write_text(
            f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{html.escape(title)}</title>"
            "<style>body{font-family:sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;color:#1e293b}table{width:100%;border-collapse:collapse}th,td{border-bottom:1px solid #e2e8f0;padding:.5rem;text-align:left}</style>"
            f"</head><body><h1>{html.escape(title)}</h1><table><thead><tr><th>Front</th><th>Back</th><th>Tags</th></tr></thead><tbody>{cards_html}</tbody></table></body></html>\n",
            encoding="utf-8",
        )
        written.append(html_path)

    if not keep_temp and _is_safe_temp_dir(work_dir):
        shutil.rmtree(work_dir, ignore_errors=True)
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Standalone Anki flashcards & study guide builder.")
    parser.add_argument("--load-profile", action="store_true")
    parser.add_argument("--save-profile", action="store_true")
    parser.add_argument("--profile-path", default=None)
    parser.add_argument("--prepared-by", default=None)
    parser.add_argument("--university", default=None)
    parser.add_argument("--department", default=None)
    parser.add_argument("--academic-session", default=None)
    parser.add_argument("--level", default=None)
    parser.add_argument("--default-formats", default=None)

    parser.add_argument("--init-temp", default=None, metavar="SLUG")
    parser.add_argument("--ingest", default=None, metavar="WORK_DIR")
    parser.add_argument("--sources", nargs="*", default=[])
    parser.add_argument("--priority", default="instructor_notes", choices=VALID_PRIORITIES)
    parser.add_argument("--search", default=None, metavar="WORK_DIR")
    parser.add_argument("--query", default="")
    parser.add_argument("--max-chars", type=int, default=3500)
    parser.add_argument("--build", default=None, metavar="WORK_DIR")
    parser.add_argument("--out", default=".")
    parser.add_argument("--html", action="store_true")
    parser.add_argument("--keep-temp", action="store_true")

    args = parser.parse_args(argv)
    prof = Path(args.profile_path) if args.profile_path else DEFAULT_PROFILE_PATH

    if args.load_profile:
        print(json.dumps(load_user_profile(prof), indent=2, ensure_ascii=False))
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
            prof,
        )
        print(json.dumps(saved, indent=2, ensure_ascii=False))
        return 0
    if args.init_temp is not None:
        print(init_temp_workspace(args.init_temp))
        return 0
    if args.ingest is not None:
        res = ingest_sources(Path(args.ingest), args.sources, priority=args.priority)
        print(f"Ingested {len(res['sources'])} source(s)")
        return 0
    if args.search is not None:
        print(search_sources(Path(args.search), args.query, max_chars=args.max_chars))
        return 0
    if args.build is not None:
        try:
            outs = build_study_pack(Path(args.build), Path(args.out), include_html=args.html, keep_temp=args.keep_temp)
        except RuntimeError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        for p in outs:
            print(f"{p.stat().st_size:>10} bytes  {p}")
        return 0
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
