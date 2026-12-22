# -*- coding: utf-8 -*-
"""Shared helpers for the waikan-jingdu acceptance tests (stdlib only)."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"
WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['’\-][A-Za-z0-9]+)*")
IMAGE_HEADING_RE = re.compile(r"^#{1,6}\s*图片清单")
KICKER_RE = re.compile(r"^.{1,160}\s\|\s.{1,160}$")


def study_engine_path() -> Path | None:
    """Locate build_study.py: env override first, then this worktree's engine."""
    env = os.environ.get("WAIKAN_STUDY_ENGINE")
    if env:
        p = Path(env).expanduser()
        if not p.is_absolute():
            p = (Path.cwd() / p).resolve()
        return p if p.is_file() else None
    default = REPO_ROOT / "skills" / "waikan-jingdu" / "engine" / "build_study.py"
    return default if default.is_file() else None


def run_study(engine: Path, markdown: Path, out: Path, cwd: Path | None = None):
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    cmd = [
        sys.executable,
        str(engine),
        "--markdown",
        str(markdown),
        "--out",
        str(out),
    ]
    return subprocess.run(
        cmd,
        cwd=str(cwd or REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )


class _HtmlCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.paragraphs: list[str] = []
        self.h1s: list[str] = []
        self._kind: str | None = None
        self._tag = ""
        self._depth = 0
        self._buf: list[str] = []

    def handle_starttag(self, tag, attrs):
        classes = (dict(attrs).get("class") or "").split()
        if self._kind is None:
            if tag == "p" and "para-text" in classes:
                self._kind = "p"
                self._tag = tag
                self._depth = 1
                self._buf = []
            elif tag == "h1":
                self._kind = "h1"
                self._tag = tag
                self._depth = 1
                self._buf = []
        elif tag == self._tag:
            self._depth += 1

    def handle_endtag(self, tag):
        if self._kind is not None and tag == self._tag:
            self._depth -= 1
            if self._depth == 0:
                text = "".join(self._buf)
                if self._kind == "p":
                    self.paragraphs.append(text)
                else:
                    self.h1s.append(text)
                self._kind = None
                self._buf = []

    def handle_data(self, data):
        if self._kind is not None:
            self._buf.append(data)


def parse_html(html_text: str) -> _HtmlCollector:
    collector = _HtmlCollector()
    collector.feed(html_text)
    collector.close()
    return collector


def article_main(html_text: str) -> str:
    start = html_text.index('<main id="article"')
    end = html_text.index("</main>", start)
    return html_text[start:end]


def read_lines(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8-sig")
    return text.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def split_image_tail(lines: list[str]) -> tuple[list[str], list[str]]:
    for i, line in enumerate(lines):
        if not IMAGE_HEADING_RE.match(line.strip()):
            continue
        start = i
        for j in range(i - 1, max(-1, i - 4), -1):
            previous = lines[j].strip()
            if not previous:
                continue
            if previous == "---":
                start = j
            break
        return lines[:start], lines[i:]
    return lines, []


def expected_article(path: Path) -> tuple[str, list[str]]:
    """Independent reference parser for the supported Markdown contract."""
    lines, _tail = split_image_tail(read_lines(path))
    title = ""
    start = 0
    if lines and lines[0].strip().startswith("# "):
        title = lines[0].strip()[2:].strip()
        start = 1
    i = start
    while i < len(lines) and not lines[i].strip():
        i += 1
    while i < len(lines) and lines[i].lstrip().startswith(">"):
        i += 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i < len(lines) and lines[i].strip():
        candidate = lines[i].strip()
        if KICKER_RE.match(candidate) and ". " not in candidate:
            i += 1
    paragraphs: list[str] = []
    buffer: list[str] = []
    for line in lines[i:]:
        if line.strip():
            buffer.append(line)
        elif buffer:
            paragraphs.append("\n".join(buffer))
            buffer = []
    if buffer:
        paragraphs.append("\n".join(buffer))
    return title, paragraphs


def word_count(text: str) -> int:
    return len(WORD_RE.findall(text))


def image_tail_tokens(path: Path) -> list[str]:
    """Path-like strings declared in the trailing image list of a source file."""
    _body, tail = split_image_tail(read_lines(path))
    tokens: list[str] = []
    for line in tail:
        tokens.extend(t.strip() for t in re.findall(r"`([^`]+)`", line) if t.strip())
        for target in re.findall(r"!\[[^\]]*\]\(<([^>]+)>\)", line):
            tokens.append(target)
            tokens.append(os.path.basename(target.replace("\\", "/")))
    unique: list[str] = []
    for token in tokens:
        if token not in unique:
            unique.append(token)
    return unique


def assert_no_image_leak(case, html_text: str, source: Path) -> None:
    case.assertNotIn("图片清单", html_text)
    case.assertNotIn("library_images", html_text)
    case.assertNotIn("![图", html_text)
    case.assertNotIn("绝对路径", html_text)
    case.assertNotIn("相对路径", html_text)
    for token in image_tail_tokens(source):
        case.assertNotIn(token, html_text, f"图片清单路径渗入 HTML: {token}")
    main = article_main(html_text)
    for token in image_tail_tokens(source):
        case.assertNotIn(token, main)


def assert_single_file_offline(case, html_text: str) -> None:
    low = html_text.lower()
    case.assertTrue(low.startswith("<!doctype html>"), "输出应为完整 HTML 文档")
    case.assertIn('charset="utf-8"', low)
    case.assertIn("default-src 'none'", low)
    case.assertNotIn("<link", low)
    case.assertNotIn("<iframe", low)
    case.assertNotIn("<object", low)
    case.assertNotIn("<embed", low)
    case.assertNotIn("url(http", low, "样式不应引用外部资源")
    case.assertNotIn("@import", low, "样式不应导入外部资源")
    # 只检查真实标签上的资源属性，避免误伤转义后的示例文本
    for tag in re.findall(r"<[a-zA-Z][^>]*>", html_text):
        tag_low = tag.lower()
        case.assertNotIn("<img", tag_low)
        case.assertNotIn(" src=", tag_low, f"离线 HTML 不应引用外部或本地资源: {tag[:80]}")
        case.assertNotIn(" srcset=", tag_low, f"离线 HTML 不应引用外部或本地资源: {tag[:80]}")
        for href in re.findall(r'href\s*=\s*"([^"]*)"', tag_low):
            case.assertTrue(
                href.startswith("#"),
                f"离线 HTML 的链接只能是页内锚点，发现: {href}",
            )
    case.assertEqual(low.count("<script"), 1, "只应有一个内联脚本")
    case.assertIn("nonce=", low)
    case.assertTrue(low.rstrip().endswith("</html>"))
