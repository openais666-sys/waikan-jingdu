# -*- coding: utf-8 -*-
"""把分页好的 HTML 渲染成 A4 PDF（Playwright）。

Chrome CLI 的 --print-to-pdf 在部分环境下会静默失败（退出码 0 但不产出），
所以这里统一走 Playwright 的 page.pdf()。

用法：
  python render.py --html out/run/final.html --pdf out/example.pdf
  python render.py --html ... --pdf ... --chrome "/path/to/chrome"
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def find_chrome() -> str:
    env = os.environ.get("WAIKAN_CHROME")
    if env and Path(env).exists():
        return env
    for c in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/usr/bin/google-chrome",
              "/usr/bin/chromium"):
        if Path(c).exists():
            return c
    with sync_playwright() as pw:
        return pw.chromium.executable_path


def main() -> int:
    ap = argparse.ArgumentParser(description="HTML → A4 PDF（Playwright）")
    ap.add_argument("--html", required=True, type=Path)
    ap.add_argument("--pdf", required=True, type=Path)
    ap.add_argument("--chrome", default=None, help="Chrome 可执行文件；默认自动探测")
    args = ap.parse_args()

    html = args.html.resolve()
    pdf = args.pdf.resolve()
    if not html.is_file():
        print("ERROR: HTML not found: %s" % html, file=sys.stderr)
        return 2

    pdf.parent.mkdir(parents=True, exist_ok=True)
    if pdf.exists():
        pdf.unlink()          # 避免旧文件被误当成新产物

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=args.chrome or find_chrome(),
            headless=True,
            args=["--allow-file-access-from-files", "--no-sandbox"],
        )
        page = browser.new_page(viewport={"width": 1200, "height": 900})
        page.goto(html.as_uri(), wait_until="networkidle")
        page.evaluate("() => document.fonts.ready")
        page.pdf(path=str(pdf), format="A4", print_background=True,
                 margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
                 prefer_css_page_size=True)
        browser.close()

    if not pdf.is_file() or pdf.stat().st_size == 0:
        print("ERROR: 渲染失败，未产出 PDF", file=sys.stderr)
        return 1
    print("Rendered %s (%d bytes)" % (pdf, pdf.stat().st_size))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
