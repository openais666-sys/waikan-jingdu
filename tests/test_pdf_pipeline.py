# -*- coding: utf-8 -*-
"""Regression acceptance for the existing printable PDF pipeline.

Runs build -> render -> qa on the self-authored fictional example module
(templates/content_example.py) inside a temporary directory. No private
material is read. The test skips itself when PDF dependencies or a browser
are unavailable.
"""

from __future__ import annotations

import importlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ENGINE_DIR = REPO_ROOT / "skills" / "waikan-jingdu" / "engine"
SCRIPTS_DIR = REPO_ROOT / "skills" / "waikan-jingdu" / "scripts"
TEMPLATES = REPO_ROOT / "templates"


def _missing_pdf_deps() -> str | None:
    for module in ("playwright.sync_api", "lxml", "pymupdf", "PIL"):
        try:
            importlib.import_module(module)
        except Exception as exc:  # noqa: BLE001
            return f"{module}: {exc}"
    return None


def _find_chrome() -> str | None:
    env = os.environ.get("WAIKAN_CHROME")
    if env and Path(env).is_file():
        return env
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ]
    for candidate in candidates:
        if Path(candidate).is_file():
            return candidate
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as pw:
            browser_path = pw.chromium.executable_path
            if browser_path and Path(browser_path).is_file():
                return browser_path
    except Exception:  # noqa: BLE001
        pass
    return None


class PdfPipelineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.environ.get("WAIKAN_SKIP_PDF") in ("1", "true", "TRUE"):
            raise unittest.SkipTest("WAIKAN_SKIP_PDF 已设置，跳过 PDF 回归验收")
        missing = _missing_pdf_deps()
        if missing:
            raise unittest.SkipTest(f"PDF 依赖不可用，跳过 PDF 回归验收：{missing}")
        chrome = _find_chrome()
        if chrome is None:
            raise unittest.SkipTest("未找到 Chrome/Chromium，跳过 PDF 回归验收")
        cls.chrome = chrome

    def _run(self, cmd: list[str], env: dict[str, str], label: str) -> subprocess.CompletedProcess:
        result = subprocess.run(
            cmd,
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=300,
        )
        self.assertEqual(
            result.returncode,
            0,
            f"{label} 失败 rc={result.returncode}\nstdout={result.stdout[-2000:]}\nstderr={result.stderr[-2000:]}",
        )
        return result

    def test_fictional_example_build_render_qa(self):
        with tempfile.TemporaryDirectory(prefix="wj-pdf-") as tmp:
            tmp_path = Path(tmp)
            out_root = tmp_path / "out"
            env = os.environ.copy()
            env.update(
                {
                    "PYTHONIOENCODING": "utf-8",
                    "WAIKAN_CONTENT": "content_example",
                    "WAIKAN_MODULES": "modules_example",
                    "WAIKAN_CONTENT_DIR": str(TEMPLATES),
                    "WAIKAN_OUT": str(out_root),
                    "WAIKAN_WORKDIR": "run_example",
                    "WAIKAN_CHROME": self.chrome,
                }
            )

            # 1) build_batch.py: DP pagination + spatial audit -> final.html
            self._run(
                [sys.executable, str(ENGINE_DIR / "build_batch.py")],
                env,
                "build_batch.py",
            )
            final_html = out_root / "run_example" / "final.html"
            self.assertTrue(final_html.is_file(), "未生成 final.html")
            self.assertTrue((out_root / "run_example" / "space_final.json").is_file())
            html_text = final_html.read_text(encoding="utf-8")
            self.assertIn("<!doctype html>", html_text.lower())
            self.assertIn("trams", html_text.lower())  # fictional example content

            # 2) render.py: --html / --pdf unchanged; Playwright page.pdf()
            pdf = out_root / "example.pdf"
            self._run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "render.py"),
                    "--html",
                    str(final_html),
                    "--pdf",
                    str(pdf),
                ],
                env,
                "render.py",
            )
            self.assertTrue(pdf.is_file(), "未生成 PDF")
            self.assertGreater(pdf.stat().st_size, 1000)
            self.assertTrue(pdf.read_bytes().startswith(b"%PDF"), "产出不是 PDF")

            # 3) qa.py: A4 / pages / extractable text / failures gate
            qa_out = out_root / "qa"
            self._run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "qa.py"),
                    "--pdf",
                    str(pdf),
                    "--html",
                    str(final_html),
                    "--out",
                    str(qa_out),
                ],
                env,
                "qa.py",
            )
            report_path = qa_out / "qa-report.json"
            self.assertTrue(report_path.is_file(), "未生成 qa-report.json")
            reports = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(len(reports), 1)
            report = reports[0]
            self.assertEqual(report["failures"], [], "PDF QA failures 必须为 0")
            self.assertIsInstance(report["warnings"], list)
            self.assertGreaterEqual(report["pages"], 1)
            self.assertGreaterEqual(len(report["pages_metrics"]), 1)
            # 逐页看图仍是必须的人工步骤；这里只断言客观门禁与产物存在
            self.assertTrue(Path(report["contact_sheet"]).is_file())
            self.assertTrue(Path(report["page_images"]).is_dir())


class PdfColumnQATest(unittest.TestCase):
    def test_detects_short_right_column_and_respects_full_width_sections(self):
        try:
            import pymupdf
            importlib.import_module("PIL")
        except ImportError as exc:
            self.skipTest(str(exc))
        with tempfile.TemporaryDirectory(prefix="wj-column-qa-") as tmp:
            root = Path(tmp)
            pdf = root / "columns.pdf"
            html = root / "final.html"
            mm = 72 / 25.4
            with pymupdf.open() as doc:
                for _ in range(3):
                    doc.new_page(width=210 * mm, height=297 * mm)
                for page, x, y, text in (
                    (0, 15, 275, "Left column"), (0, 122, 245, "Right column"),
                    (1, 15, 230, "Left column"), (1, 122, 230, "Right column"),
                    (1, 122, 275, "Mind map label"), (2, 15, 275, "Full-width section"),
                ):
                    doc[page].insert_text((x * mm, y * mm), text)
                doc.save(pdf)
            columns = '<div class="colL"></div><div class="colR"></div>'
            html.write_text(
                f'<div class="page">{columns}</div>'
                f'<div class="page">{columns}<div class="mindmap" style="top:240mm"></div></div>'
                '<div class="page"><div class="body"></div></div>',
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "qa.py"), "--pdf", str(pdf),
                 "--html", str(html), "--out", str(root), "--dpi", "40"],
                capture_output=True, text=True, encoding="utf-8", timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            report, = json.loads((root / "qa-report.json").read_text(encoding="utf-8"))
            first, second, third = report["pages_metrics"]
            self.assertLess(first["body_gap_mm"], 25)
            self.assertGreater(first["columns"]["right_gap_mm"], 25)
            self.assertEqual(first["columns"]["right_shorter_by_mm"], 30)
            self.assertEqual(second["columns"]["bottom_limit_mm"], 240)
            self.assertEqual(second["columns"]["right_shorter_by_mm"], 0)
            self.assertIsNone(third["columns"])
            warning, = report["warnings"]
            self.assertIn("page 1: column whitespace", warning)


if __name__ == "__main__":
    unittest.main()
