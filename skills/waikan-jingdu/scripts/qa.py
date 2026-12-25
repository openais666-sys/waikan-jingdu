# -*- coding: utf-8 -*-
"""Render PDF pages and report objective layout metrics.

This checks A4 size, page count, extractable text, body-bottom whitespace and
column balance. It creates per-page PNGs and a contact sheet for visual inspection.

Example:
  python skills/waikan-jingdu/scripts/qa.py \
    --pdf out/example.pdf --html out/run_example/final.html --out out/qa
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

try:
    import pymupdf
    from PIL import Image, ImageDraw, ImageFont
except ImportError as exc:
    print(f"ERROR: missing dependency: {exc}", file=sys.stderr)
    raise SystemExit(2)

MM_TO_PT = 72.0 / 25.4
GUTTER_MIDPOINT_MM = 116.0
PAGE_TAG = re.compile(r"""<div class=['"]page['"]>""")
MINDMAP_TOP = re.compile(r"""<div class=['"]mindmap['"]\s+style=['"][^'"]*?\btop:\s*([\d.]+)mm""")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def measure_columns(page: pymupdf.Page, body_top: float, body_bottom: float,
                    html_page: str) -> dict | None:
    if not all(re.search(rf"""<div class=['"]{name}['"]""", html_page)
               for name in ("colL", "colR")):
        return None

    limit = body_bottom
    mindmap = MINDMAP_TOP.search(html_page)
    if mindmap:
        # The full-width map occupies the space below these two columns.
        limit = min(limit, float(mindmap.group(1)) * MM_TO_PT)
    gutter = GUTTER_MIDPOINT_MM * MM_TO_PT
    # Text on the same baseline can be merged into a block across the gutter.
    text = page.get_text("dict", flags=pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES)
    lines = [line["bbox"] for block in text["blocks"] for line in block["lines"]
             if line["bbox"][1] < limit and line["bbox"][3] > body_top]
    left = [box[3] for box in lines if box[2] <= gutter]
    right = [box[3] for box in lines if box[0] >= gutter]
    left_gap = (limit - max(left)) / MM_TO_PT if left else None
    right_gap = (limit - max(right)) / MM_TO_PT if right else None
    difference = right_gap - left_gap if left_gap is not None and right_gap is not None else None
    return {
        "bottom_limit_mm": round(limit / MM_TO_PT, 2),
        "left_gap_mm": round(left_gap, 2) if left_gap is not None else None,
        "right_gap_mm": round(right_gap, 2) if right_gap is not None else None,
        "right_shorter_by_mm": round(difference, 2) if difference is not None else None,
    }


def make_contact(images: list[Image.Image], title: str, path: Path) -> None:
    thumb_w = 360
    gap = 22
    label_h = 30
    cols = 3
    thumbs = []
    for i, im in enumerate(images, 1):
        h = round(im.height * thumb_w / im.width)
        t = im.resize((thumb_w, h), Image.Resampling.LANCZOS)
        cell = Image.new("RGB", (thumb_w, h + label_h), "white")
        cell.paste(t, (0, label_h))
        d = ImageDraw.Draw(cell)
        d.text((8, 7), f"{title} · page {i}", fill="#222222")
        thumbs.append(cell)
    rows = (len(thumbs) + cols - 1) // cols
    cell_h = max(t.height for t in thumbs)
    sheet = Image.new("RGB", (cols * thumb_w + (cols + 1) * gap,
                              rows * cell_h + (rows + 1) * gap), "#d8d8d8")
    for i, t in enumerate(thumbs):
        x = gap + (i % cols) * (thumb_w + gap)
        y = gap + (i // cols) * (cell_h + gap)
        sheet.paste(t, (x, y))
    sheet.save(path, optimize=True)


def inspect(pdf: Path, html: Path | None, out: Path, dpi: int) -> tuple[dict, bool]:
    doc = pymupdf.open(pdf)
    sections = PAGE_TAG.split(html.read_text(encoding="utf-8"))[1:] if html else None
    exp = len(sections) if sections is not None else None
    matching_sections = exp == len(doc)
    stem = re.sub(r"[^A-Za-z0-9_-]+", "-", pdf.stem).strip("-") or "document"
    pages_dir = out / f"{stem}-pages"
    pages_dir.mkdir(parents=True, exist_ok=True)
    rendered: list[Image.Image] = []
    page_metrics = []
    failures = []
    warnings = []

    for i, page in enumerate(doc, 1):
        rect = page.rect
        w_mm, h_mm = rect.width / MM_TO_PT, rect.height / MM_TO_PT
        if abs(w_mm - 210) > 0.5 or abs(h_mm - 297) > 0.5:
            failures.append(f"page {i}: non-A4 size {w_mm:.1f}x{h_mm:.1f} mm")
        text = page.get_text("text").strip()
        if not text:
            failures.append(f"page {i}: no extractable text")

        body_top = 10 * MM_TO_PT
        body_bottom = rect.height - 12 * MM_TO_PT
        blocks = [
            b for b in page.get_text("blocks")
            if b[4].strip() and b[1] < body_bottom - 1 and b[3] > body_top
        ]
        last_y = max((b[3] for b in blocks), default=body_top)
        gap_mm = (body_bottom - last_y) / MM_TO_PT
        columns = (measure_columns(page, body_top, body_bottom, sections[i - 1])
                   if sections is not None and matching_sections else None)
        page_metrics.append({"page": i, "body_gap_mm": round(gap_mm, 2), "columns": columns,
                             "text_blocks": len(blocks), "text_chars": len(text)})
        if gap_mm < -1.0:
            failures.append(f"page {i}: body text exceeds body area by {-gap_mm:.2f} mm")
        elif gap_mm < 0:
            warnings.append(f"page {i}: text bounding box extends {-gap_mm:.2f} mm into bottom margin")
        if gap_mm > 25:
            warnings.append(f"page {i}: large residual body whitespace {gap_mm:.2f} mm")
        if columns is not None:
            left_gap = columns["left_gap_mm"]
            right_gap = columns["right_gap_mm"]
            difference = columns["right_shorter_by_mm"]
            if difference is None:
                warnings.append(f"page {i}: could not measure both text columns")
            elif max(left_gap, right_gap) > 25 or abs(difference) > 12:
                warnings.append(
                    f"page {i}: column whitespace left={left_gap:.2f} mm, "
                    f"right={right_gap:.2f} mm (right - left {difference:+.2f} mm)"
                )

        pix = page.get_pixmap(dpi=dpi, alpha=False)
        png_path = pages_dir / f"page-{i:02d}.png"
        pix.save(png_path)
        with Image.open(png_path) as im:
            rendered.append(im.convert("RGB"))

    if exp is not None and not matching_sections:
        failures.append(f"page count mismatch: HTML={exp}, PDF={len(doc)}")

    contact = out / f"{stem}-contact.png"
    make_contact(rendered, stem, contact)
    report = {
        "pdf": str(pdf.resolve()), "sha256": sha256(pdf), "bytes": pdf.stat().st_size,
        "pages": len(doc), "expected_pages_from_html": exp, "dpi": dpi,
        "body_definition": "A4; body top=10mm; body bottom=page_height-12mm; footer excluded",
        "column_definition": "Two-column pages from matching HTML; text lines above the body or mind-map boundary",
        "pages_metrics": page_metrics, "failures": failures, "warnings": warnings,
        "contact_sheet": str(contact.resolve()), "page_images": str(pages_dir.resolve()),
        "visual_inspection": "required; this script does not prove visual quality",
    }
    return report, bool(failures)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pdf", action="append", required=True, type=Path)
    ap.add_argument("--html", action="append", type=Path,
                    help="Expected-page HTML; repeat in the same order as --pdf")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--dpi", type=int, default=110)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    htmls = args.html or [None] * len(args.pdf)
    if len(htmls) != len(args.pdf):
        print("ERROR: --html count must match --pdf count", file=sys.stderr)
        return 2

    reports = []
    failed = False
    for pdf, html in zip(args.pdf, htmls):
        report, bad = inspect(pdf.resolve(), html.resolve() if html else None,
                              args.out.resolve(), args.dpi)
        reports.append(report)
        failed = failed or bad
        print(f"{pdf}: pages={report['pages']} failures={len(report['failures'])} "
              f"warnings={len(report['warnings'])}")
        print("  body gaps mm:", [p["body_gap_mm"] for p in report["pages_metrics"]])
        for warning in report["warnings"]:
            print(f"  warning: {warning}")

    report_path = args.out / "qa-report.json"
    report_path.write_text(json.dumps(reports, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    print(f"Report -> {report_path.resolve()}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
