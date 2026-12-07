#!/usr/bin/env python3
"""Standalone PPTX lecture slide builder with source ingestion, verification gate, and temp cleanup."""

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
    safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", slug.strip()).strip("_") or "slides"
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
    return code or t_slug or "Lecture"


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


def verify_slides(slides_path: Path, strict: bool = False) -> tuple[dict[str, Any], list[str], list[str]]:
    if not slides_path.exists():
        return {}, [f"Missing slides.json at {slides_path}"], []
    raw = slides_path.read_text(encoding="utf-8")
    critical: list[str] = []
    warnings: list[str] = []
    if EM_DASH in raw:
        critical.append("slides.json: Contains forbidden em dash character.")
    data = json.loads(raw)

    meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
    for k in ("prepared_by", "university", "department", "academic_session", "course_title", "course_code"):
        val = str(meta.get(k) or "").strip()
        if val and val.lower() in FORBIDDEN_PLACEHOLDERS:
            critical.append(f"slides.json: Fabricated placeholder '{val}' in meta.{k}.")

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

    slides = data.get("slides") or []
    if not slides:
        critical.append("slides.json: Empty 'slides' array.")
    for idx, s in enumerate(slides, 1):
        if not str(s.get("title") or "").strip():
            critical.append(f"slides.json: Slide {idx} missing title.")
        bullets = s.get("bullets") or []
        if isinstance(bullets, list):
            if len(bullets) > 6:
                (critical if strict else warnings).append(
                    f"slides.json: Slide {idx} has {len(bullets)} bullets (max 6)."
                )
            for b_i, b in enumerate(bullets, 1):
                if len(str(b).split()) > 22:
                    warnings.append(f"slides.json: Slide {idx} bullet {b_i} exceeds 22 words.")

    for txt in _scan_strings(slides):
        for pref, alias, pat in alias_rules:
            if pat.search(txt) if pat else alias in txt:
                critical.append(f"slides.json: Forbidden alias '{alias}' used instead of '{pref}'.")

    if strict and warnings:
        critical.extend(f"[strict] {w}" for w in warnings)
    return data, critical, warnings


def build_pptx(work_dir: Path, out_dir: Path, strict: bool = False, keep_temp: bool = False) -> Path:
    try:
        from pptx import Presentation  # type: ignore
        from pptx.dml.color import RGBColor  # type: ignore
        from pptx.enum.shapes import MSO_SHAPE  # type: ignore
        from pptx.enum.text import PP_ALIGN  # type: ignore
        from pptx.util import Inches, Pt  # type: ignore
    except ImportError as exc:
        raise RuntimeError("python-pptx is required (`pip install python-pptx`).") from exc

    deck, critical, warnings = verify_slides(work_dir / "slides.json", strict=strict)
    for w in warnings:
        print(f"WARNING: {w}", file=sys.stderr)
    if critical:
        for err in critical:
            print(f"ERROR: {err}", file=sys.stderr)
        raise RuntimeError(f"Slide verification failed ({len(critical)} issue(s)). Temp kept at {work_dir}")

    meta = deck.get("meta") if isinstance(deck.get("meta"), dict) else {}
    title = str(deck.get("title") or meta.get("course_title") or "Lecture Slides")
    code = str(meta.get("course_code") or "")
    subtitle = str(deck.get("subtitle") or (f"{code} Lecture Deck".strip() if code else ""))
    meta_line = str(
        deck.get("metadata")
        or " | ".join(
            str(meta.get(k) or "").strip() for k in ("department", "university", "prepared_by") if meta.get(k)
        )
    )

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    NAVY = RGBColor(0x1B, 0x36, 0x5D)
    SLATE = RGBColor(0x1E, 0x29, 0x3B)
    MUTED = RGBColor(0x47, 0x55, 0x69)
    ACCENT = RGBColor(0xD9, 0x77, 0x06)
    LIGHT_BG = RGBColor(0xF8, 0xFA, 0xFC)
    WHITE = RGBColor(0xFF, 0xFF, 0xFF)

    def add_run(p: Any, text: str, size_pt: int, color: Any, bold: bool = False, font_name: str = "Calibri") -> Any:
        r = p.add_run()
        r.text = text
        r.font.name = font_name
        r.font.size = Pt(size_pt)
        r.font.bold = bold
        r.font.color.rgb = color
        return r

    cover = prs.slides.add_slide(blank)
    bg = cover.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()
    stripe = cover.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.9), Inches(2.2), Inches(1.4), Inches(0.08))
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = ACCENT
    stripe.line.fill.background()
    tb = cover.shapes.add_textbox(Inches(0.9), Inches(2.5), Inches(11.4), Inches(2.4))
    ttf = tb.text_frame
    ttf.word_wrap = True
    add_run(ttf.paragraphs[0], title, 40, WHITE, bold=True)
    if subtitle:
        sp = ttf.add_paragraph()
        sp.space_before = Pt(14)
        add_run(sp, subtitle, 20, RGBColor(0xCB, 0xD5, 0xE1))
    if meta_line:
        mp = ttf.add_paragraph()
        mp.space_before = Pt(18)
        add_run(mp, meta_line, 14, RGBColor(0x94, 0xA3, 0xB8))

    for idx, sdata in enumerate(deck.get("slides", []), start=2):
        stype = str(sdata.get("type") or "bullets").lower()
        stitle = str(sdata.get("title") or f"Slide {idx}")
        slide = prs.slides.add_slide(blank)
        if stype == "section":
            sbg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
            sbg.fill.solid()
            sbg.fill.fore_color.rgb = LIGHT_BG
            sbg.line.fill.background()
            lb = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.35), Inches(7.5))
            lb.fill.solid()
            lb.fill.fore_color.rgb = NAVY
            lb.line.fill.background()
            box = slide.shapes.add_textbox(Inches(1.1), Inches(2.6), Inches(11.0), Inches(2.5))
            tf = box.text_frame
            tf.word_wrap = True
            add_run(tf.paragraphs[0], stitle, 34, NAVY, bold=True)
            if sdata.get("subtitle"):
                sp = tf.add_paragraph()
                sp.space_before = Pt(12)
                add_run(sp, str(sdata["subtitle"]), 18, MUTED)
        else:
            bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
            bar.fill.solid()
            bar.fill.fore_color.rgb = NAVY
            bar.line.fill.background()
            acc = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(1.05), Inches(13.333), Inches(0.06))
            acc.fill.solid()
            acc.fill.fore_color.rgb = ACCENT
            acc.line.fill.background()
            htb = slide.shapes.add_textbox(Inches(0.6), Inches(0.18), Inches(11.5), Inches(0.75))
            htf = htb.text_frame
            htf.word_wrap = True
            add_run(htf.paragraphs[0], stitle, 24, WHITE, bold=True)
            nb = slide.shapes.add_textbox(Inches(12.2), Inches(6.95), Inches(0.8), Inches(0.35))
            np = nb.text_frame.paragraphs[0]
            np.alignment = PP_ALIGN.RIGHT
            add_run(np, str(idx), 11, MUTED)

            if stype == "two_column":
                for c_idx, key in enumerate(("left", "right")):
                    col = sdata.get(key, {})
                    box = slide.shapes.add_textbox(
                        Inches(0.65 if c_idx == 0 else 6.85), Inches(1.45), Inches(5.8), Inches(5.3)
                    )
                    tf = box.text_frame
                    tf.word_wrap = True
                    c_title = col.get("heading") if isinstance(col, dict) else ""
                    c_items = col.get("bullets", []) if isinstance(col, dict) else list(col or [])
                    if c_title:
                        add_run(tf.paragraphs[0], str(c_title), 20, NAVY, bold=True)
                    for b_i, item in enumerate(c_items[:6]):
                        bp = tf.paragraphs[0] if (b_i == 0 and not c_title) else tf.add_paragraph()
                        bp.space_before = Pt(8)
                        add_run(bp, f"• {item}", 17, SLATE)
            elif stype == "table" and sdata.get("headers"):
                headers = list(sdata["headers"])
                rows = list(sdata.get("rows", []))[:7]
                cols_count = max(1, len(headers))
                tbl = slide.shapes.add_table(
                    1 + len(rows), cols_count, Inches(0.65), Inches(1.45), Inches(12.0), Inches(0.55 * (1 + len(rows)))
                ).table
                for c_i, h in enumerate(headers):
                    cell = tbl.cell(0, c_i)
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = NAVY
                    add_run(cell.text_frame.paragraphs[0], str(h), 14, WHITE, bold=True)
                for r_i, row in enumerate(rows, start=1):
                    for c_i in range(cols_count):
                        cell = tbl.cell(r_i, c_i)
                        cell.fill.solid()
                        cell.fill.fore_color.rgb = LIGHT_BG if r_i % 2 == 0 else WHITE
                        add_run(cell.text_frame.paragraphs[0], str(row[c_i]) if c_i < len(row) else "", 13, SLATE)
            elif stype == "diagram" and sdata.get("diagram"):
                card = slide.shapes.add_shape(
                    MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(1.4), Inches(12.0), Inches(5.4)
                )
                card.fill.solid()
                card.fill.fore_color.rgb = LIGHT_BG
                card.line.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)
                tf = card.text_frame
                tf.word_wrap = False
                add_run(tf.paragraphs[0], str(sdata["diagram"]), 13, SLATE, font_name="Consolas")
            else:
                items = sdata.get("questions") if stype == "questions" else sdata.get("bullets", [])
                box = slide.shapes.add_textbox(Inches(0.75), Inches(1.45), Inches(11.8), Inches(5.3))
                tf = box.text_frame
                tf.word_wrap = True
                for b_i, item in enumerate(list(items or [])[:6]):
                    p = tf.paragraphs[0] if b_i == 0 else tf.add_paragraph()
                    p.space_before = Pt(10)
                    prefix = f"{b_i + 1}. " if stype == "questions" else "• "
                    add_run(p, prefix + str(item), 19, SLATE)

        notes = sdata.get("notes") or sdata.get("speaker_notes")
        if notes:
            slide.notes_slide.notes_text_frame.text = str(notes)

    slug = _make_slug(code, title)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{slug}_Slides.pptx"
    prs.save(str(out_path))

    if not keep_temp and _is_safe_temp_dir(work_dir):
        shutil.rmtree(work_dir, ignore_errors=True)
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Standalone lecture slide PPTX builder.")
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
    parser.add_argument("--strict", action="store_true")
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
            out = build_pptx(Path(args.build), Path(args.out), strict=args.strict, keep_temp=args.keep_temp)
        except RuntimeError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(f"{out.stat().st_size:>10} bytes  {out}")
        return 0
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
