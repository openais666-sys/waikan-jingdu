# -*- coding: utf-8 -*-
"""Measure atomic row heights with Playwright and the installed Chrome.

Example:
  python .qoder/skills/waikan-jingdu/scripts/measure.py \
    --html work/measure_a.html --output work/heights_a.json \
    --compare work/heights_a.json \
    --chrome "C:/Program Files/Google/Chrome/Application/chrome.exe"
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

MEASURE_JS = r"""
() => {
  const mm = px => Math.round(px * 25.4 / 96 * 100) / 100;
  const rows = [...document.querySelectorAll('.row')];
  const ids = rows.map(r => r.id);
  if (new Set(ids).size !== ids.length || ids.some(id => !id)) {
    throw new Error('Row IDs must be non-empty and unique');
  }
  const out = {};
  rows.forEach(r => {
    const L = r.querySelector('.colL');
    const R = r.querySelector('.colR');
    const F = r.querySelector('.colF');
    if (!F && (!L || !R)) throw new Error('Invalid row structure: ' + r.id);
    out[r.id] = F ? mm(F.offsetHeight) : Math.max(mm(L.offsetHeight), mm(R.offsetHeight));
  });
  return out;
}
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--html", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--compare", type=Path, help="Optional existing height JSON")
    ap.add_argument("--chrome", type=Path, help="Chrome/Chromium executable")
    args = ap.parse_args()

    html = args.html.resolve()
    if not html.is_file():
        print(f"ERROR: HTML not found: {html}", file=sys.stderr)
        return 2

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("ERROR: playwright is required for deterministic measurement", file=sys.stderr)
        return 2

    launch = {"headless": True, "args": ["--allow-file-access-from-files"]}
    if args.chrome:
        chrome = args.chrome.resolve()
        if not chrome.is_file():
            print(f"ERROR: Chrome not found: {chrome}", file=sys.stderr)
            return 2
        launch["executable_path"] = str(chrome)

    with sync_playwright() as p:
        browser = p.chromium.launch(**launch)
        page = browser.new_page(viewport={"width": 1200, "height": 900})
        page.goto(html.as_uri(), wait_until="networkidle")
        page.evaluate("document.fonts.ready")
        page.evaluate(
            "() => Promise.all([...document.images].map(i => "
            "i.complete ? Promise.resolve() : new Promise(r => {"
            "i.onload = r; i.onerror = r; })))"
        )
        heights = page.evaluate(MEASURE_JS)
        browser.close()

    if not heights:
        print("ERROR: no rows measured", file=sys.stderr)
        return 2

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(heights, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Measured {len(heights)} rows -> {args.output.resolve()}")

    if args.compare:
        old = json.loads(args.compare.read_text(encoding="utf-8"))
        missing = sorted(set(heights) - set(old))
        extra = sorted(set(old) - set(heights))
        changed = {
            k: [old[k], heights[k]]
            for k in sorted(set(old) & set(heights))
            if abs(old[k] - heights[k]) > 0.05
        }
        print(f"Compare: missing={len(missing)} extra={len(extra)} changed={len(changed)}")
        if missing or extra or changed:
            print(json.dumps({"missing": missing, "extra": extra, "changed": changed},
                             ensure_ascii=False, indent=2))
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
