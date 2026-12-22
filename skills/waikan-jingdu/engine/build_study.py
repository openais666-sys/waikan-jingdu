#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""离线自学 HTML 入口：把本地资源库的英文 Markdown 直接排成单文件自学页。

用法：
    python skills/waikan-jingdu/engine/build_study.py --markdown <input.md> --out <output.html>

设计约束：
- 仅 Python 3.10+ 标准库；无网络、无 Playwright、无外部资源。
- 首次打开直接显示原文；辅助 / 自测 / 次日回顾按需展开。
- 不生成译文、词条释义或文章结论；只提供结构化提示与机械定位。
- 原文逐字保真（含 Unicode 标点），元数据与图片清单与正文分离，
  尾部图片清单及其本地路径不进入输出 HTML。
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['’\-][A-Za-z0-9]+)*")
IMAGE_HEADING_RE = re.compile(r"^#{1,6}\s*图片清单")
KICKER_RE = re.compile(r"^.{1,160}\s\|\s.{1,160}$")
META_PART_RE = re.compile(r"^([^：:]{1,24})[：:]\s*(.*)$")


@dataclass
class Article:
    title: str
    meta_rows: list[tuple[str, str]] = field(default_factory=list)
    kicker: str = ""
    paragraphs: list[str] = field(default_factory=list)
    article_id: str = ""
    declared_words: str = ""
    source_name: str = ""


def esc_text(value: str) -> str:
    """转义文本节点；不改写任何标点或字母。"""
    return html.escape(value, quote=False)


def esc_attr(value: str) -> str:
    return html.escape(value, quote=True)


def read_lines(path: Path) -> list[str]:
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "utf-8"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError(f"无法按 UTF-8 解码：{path}")
    return text.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def strip_image_list(lines: list[str]) -> tuple[list[str], bool]:
    """只在支持的图片清单边界（`---` + `## 图片清单` 或独立标题）截断资源区块。"""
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
        return lines[:start], True
    return lines, False


def same_input_output(src: Path, dst: Path) -> bool:
    """判断输出是否指向输入文件本身（相对路径、大小写、符号链接或硬链接别名）。"""
    try:
        src_resolved = src.resolve()
        dst_resolved = dst.resolve()
        if src_resolved == dst_resolved:
            return True
        if os.name == "nt" and str(src_resolved).casefold() == str(dst_resolved).casefold():
            return True
    except OSError:
        pass
    if src.exists() and dst.exists():
        try:
            return os.path.samefile(src, dst)
        except OSError:
            return False
    return False


def parse_metadata(lines: list[str], start: int) -> tuple[list[tuple[str, str]], int]:
    rows: list[tuple[str, str]] = []
    i = start
    while i < len(lines) and lines[i].lstrip().startswith(">"):
        content = lines[i].lstrip()[1:].strip()
        if content:
            for chunk in re.split(r"\s*\|\s*", content):
                chunk = chunk.strip()
                if not chunk:
                    continue
                match = META_PART_RE.match(chunk)
                if match:
                    rows.append((match.group(1).strip(), match.group(2).strip()))
                else:
                    rows.append(("", chunk))
        i += 1
    return rows, i


def parse_article(path: Path) -> Article:
    lines, _ = strip_image_list(read_lines(path))
    if not lines:
        raise ValueError(f"文件为空：{path}")

    title = ""
    body_start = 0
    first = lines[0].strip()
    if first.startswith("# "):
        title = first[2:].strip()
        body_start = 1
    else:
        title = path.stem
        body_start = 0

    while body_start < len(lines) and not lines[body_start].strip():
        body_start += 1
    meta_rows, i = parse_metadata(lines, body_start)
    meta_by_key = {key: value for key, value in meta_rows if key}

    while i < len(lines) and not lines[i].strip():
        i += 1
    kicker = ""
    if i < len(lines) and lines[i].strip():
        candidate = lines[i].strip()
        if KICKER_RE.match(candidate) and ". " not in candidate:
            kicker = candidate
            i += 1

    # 读取正文段落：资源行只在图片清单边界清理，普通正文行逐字保留。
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

    if not paragraphs:
        raise ValueError(f"未找到正文段落：{path}")

    return Article(
        title=title,
        meta_rows=meta_rows,
        kicker=kicker,
        paragraphs=paragraphs,
        article_id=meta_by_key.get("ID", ""),
        declared_words=meta_by_key.get("词数", ""),
        source_name=path.name,
    )


def word_count(text: str) -> int:
    return len(WORD_RE.findall(text))


def render_paragraphs(paragraphs: list[str]) -> str:
    parts: list[str] = []
    for index, text in enumerate(paragraphs, 1):
        count = word_count(text)
        parts.append(
            f'    <div class="para-row" id="p{index}">\n'
            f'      <button class="pnum" type="button" data-jump="{index}" '
            f'aria-label="第 {index} 段，{count} 词" aria-current="false">{index}</button>\n'
            f'      <p class="para-text">{esc_text(text)}</p>\n'
            f"    </div>"
        )
    return "\n".join(parts)


def render_meta(article: Article) -> str:
    if not article.meta_rows:
        return ""
    rows = []
    for key, value in article.meta_rows:
        if key:
            rows.append(
                f'          <div class="meta-item"><dt>{esc_text(key)}</dt>'
                f"<dd>{esc_text(value)}</dd></div>"
            )
        else:
            rows.append(f'          <div class="meta-item meta-plain">{esc_text(value)}</div>')
    return (
        '      <details class="meta">\n'
        "        <summary>文献信息（与正文分离）</summary>\n"
        '        <dl class="meta-grid">\n'
        + "\n".join(rows)
        + "\n        </dl>\n"
        "      </details>"
    )


def render_options(paragraphs: list[str]) -> str:
    options = []
    for index, text in enumerate(paragraphs, 1):
        count = word_count(text)
        options.append(f'<option value="{index}">第 {index} 段（{count} 词）</option>')
    return "\n".join(options)


def render_html(article: Article) -> str:
    n = len(article.paragraphs)
    total_words = sum(word_count(p) for p in article.paragraphs)
    doc_id = article.article_id or "local"
    storage_salt = hashlib.sha256(article.source_name.encode("utf-8")).hexdigest()[:10]
    storage_key = f"wj-study:{doc_id}:{storage_salt}"
    # 嵌入 <script> 时转义尖括号与 &，防止元数据中的 "</script>" 提前闭合脚本
    js_storage_key = (
        json.dumps(storage_key, ensure_ascii=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )
    title_attr = esc_attr(article.title)
    title_text = esc_text(article.title)
    badge_parts = []
    if article.article_id:
        badge_parts.append(f"#{esc_text(article.article_id)}")
    if article.declared_words:
        badge_parts.append(f"{esc_text(article.declared_words)} 词")
    badge_parts.append(f"{n} 段")
    header_badge = " · ".join(badge_parts)

    kicker_html = (
        f'      <div class="kicker">{esc_text(article.kicker)}</div>\n' if article.kicker else ""
    )
    meta_html = render_meta(article)
    meta_block = f"{meta_html}\n" if meta_html else ""

    return rf"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'nonce-wjstudy1'; img-src 'none'; base-uri 'none'; form-action 'none'">
<title>{title_text} · 自学</title>
<style>
:root {{
  --bg: #faf9f6;
  --paper: #ffffff;
  --panel: #f3f1ea;
  --ink: #1e2228;
  --muted: #5c626b;
  --line: #e2ded5;
  --accent: #8c3a2b;
  --accent-soft: #f7eae6;
  --good: #2f6651;
}}
*, *::before, *::after {{ box-sizing: border-box; }}
html {{ -webkit-text-size-adjust: 100%; scroll-behavior: smooth; }}
body {{
  margin: 0;
  max-width: 100%;
  overflow-x: hidden;
  background: var(--bg);
  color: var(--ink);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC",
    "Microsoft YaHei", "Noto Sans CJK SC", sans-serif;
  line-height: 1.6;
}}
button, select, textarea {{ font: inherit; color: inherit; }}
button:focus-visible, select:focus-visible, textarea:focus-visible,
summary:focus-visible, a:focus-visible {{
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}}
.panel h2:focus-visible {{ outline: none; }}
.sr-only {{
  position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
  overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0;
}}
.skip {{
  position: absolute; left: -9999px; top: 0; z-index: 20;
  background: var(--paper); color: var(--accent); padding: 8px 12px;
}}
.skip:focus {{ left: 8px; top: 8px; }}
.progress {{ position: fixed; top: 0; left: 0; right: 0; height: 3px; z-index: 12; background: transparent; }}
#progress-bar {{ height: 100%; width: 0; background: var(--accent); }}
.topbar {{
  position: sticky; top: 0; z-index: 10;
  background: rgba(250, 249, 246, 0.96);
  border-bottom: 1px solid var(--line);
  backdrop-filter: blur(6px);
}}
.topbar-inner {{
  max-width: 920px; margin: 0 auto; padding: 10px 16px;
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px 16px;
}}
.brand {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 10px; min-width: 0; flex: 1 1 240px; }}
.brand-id {{ color: var(--accent); font-weight: 700; font-size: 0.85rem; white-space: nowrap; }}
.brand-title {{
  font-weight: 600; font-size: 0.95rem; min-width: 0;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}}
.brand-meta {{ color: var(--muted); font-size: 0.8rem; white-space: nowrap; }}
.tools {{ display: flex; flex-wrap: wrap; gap: 6px; }}
.tools button {{
  background: var(--paper); border: 1px solid var(--line); border-radius: 6px;
  padding: 5px 11px; cursor: pointer; font-size: 0.88rem;
}}
.tools button:hover {{ border-color: var(--accent); color: var(--accent); }}
.tools button[aria-expanded="true"] {{
  background: var(--accent); border-color: var(--accent); color: #fff;
}}
.shell {{ max-width: 920px; margin: 0 auto; padding: 0 16px 64px; min-width: 0; }}
.article-head {{ padding: 28px 0 18px; border-bottom: 1px solid var(--line); }}
.article-head h1 {{
  margin: 0 0 8px; font-size: clamp(1.45rem, 3.6vw, 2.1rem); line-height: 1.25;
  overflow-wrap: anywhere; letter-spacing: -0.01em;
}}
.kicker {{ color: var(--muted); font-size: 0.9rem; margin-bottom: 12px; overflow-wrap: anywhere; }}
.meta {{ margin-bottom: 12px; font-size: 0.85rem; }}
.meta summary {{ cursor: pointer; color: var(--muted); padding: 4px 0; }}
.meta-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 190px), 1fr)); gap: 6px 14px; margin: 8px 0 0; }}
.meta-item {{ display: flex; gap: 6px; min-width: 0; }}
.meta-item dt {{ color: var(--muted); flex: 0 0 auto; }}
.meta-item dd {{ margin: 0; min-width: 0; overflow-wrap: anywhere; }}
.meta-plain {{ color: var(--muted); }}
.lead-note {{ color: var(--muted); font-size: 0.84rem; }}
.panel {{
  margin: 18px 0; padding: 16px 18px; background: var(--panel);
  border: 1px solid var(--line); border-radius: 10px; min-width: 0;
}}
.panel[hidden] {{ display: none; }}
.panel h2 {{ margin: 0 0 6px; font-size: 1.05rem; }}
.panel h3 {{ margin: 16px 0 6px; font-size: 0.92rem; color: var(--accent); }}
.hint {{ color: var(--muted); font-size: 0.84rem; margin: 0 0 12px; }}
.row {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 10px 0; }}
.row label {{ font-size: 0.88rem; }}
.btn {{
  background: var(--paper); border: 1px solid var(--line); border-radius: 6px;
  padding: 6px 12px; cursor: pointer; font-size: 0.86rem;
}}
.btn:hover {{ border-color: var(--accent); }}
.btn.primary {{ background: var(--accent); border-color: var(--accent); color: #fff; }}
.btn:disabled {{ opacity: 0.5; cursor: default; }}
select, textarea {{
  background: var(--paper); border: 1px solid var(--line); border-radius: 6px;
  padding: 6px 8px; max-width: 100%;
}}
textarea {{ width: 100%; resize: vertical; }}
.toc-grid {{ display: flex; flex-wrap: wrap; gap: 6px; }}
.toc-btn {{
  background: var(--paper); border: 1px solid var(--line); border-radius: 6px;
  padding: 5px 9px; cursor: pointer; font-size: 0.84rem; white-space: nowrap;
}}
.toc-btn:hover, .toc-btn.flagged {{ border-color: var(--accent); color: var(--accent); }}
.toc-btn.flagged {{ background: var(--accent-soft); }}
.prompts ol, .steps {{ margin: 6px 0; padding-left: 1.4rem; }}
.prompts li, .steps li {{ margin: 6px 0; font-size: 0.9rem; overflow-wrap: anywhere; }}
.list-inline {{ display: flex; flex-wrap: wrap; gap: 6px; }}
.tag {{
  background: var(--paper); border: 1px solid var(--line); border-radius: 6px;
  padding: 4px 8px; font-size: 0.82rem; color: var(--muted);
}}
.cloze {{
  background: var(--paper); border: 1px solid var(--line); border-radius: 8px;
  padding: 12px 14px; line-height: 1.85; white-space: pre-wrap;
  overflow-wrap: anywhere; font-family: Georgia, "Times New Roman", serif;
}}
.blank {{
  display: inline-block; min-width: 5em; border-bottom: 2px solid var(--accent);
  text-align: center; color: var(--accent); font-weight: 600;
}}
.count {{ font-size: 0.84rem; color: var(--muted); margin-top: 8px; }}
#article {{ padding-top: 12px; }}
.para-row {{
  display: grid; grid-template-columns: 2.6rem minmax(0, 1fr);
  gap: 0.6rem; padding: 14px 8px; border-radius: 8px; min-width: 0;
}}
.para-row + .para-row {{ border-top: 1px solid rgba(226, 222, 213, 0.65); }}
.para-row:target {{ background: var(--accent-soft); }}
.pnum {{
  align-self: start; justify-self: start; width: 2.1rem; height: 2.1rem;
  border: 1px solid var(--line); border-radius: 50%; background: var(--paper);
  color: var(--muted); cursor: pointer; font-size: 0.8rem; font-variant-numeric: tabular-nums;
}}
.pnum:hover, .pnum[aria-current="true"] {{
  border-color: var(--accent); color: var(--accent); background: var(--accent-soft);
}}
.pnum.flagged {{ border-color: var(--accent); font-weight: 700; }}
.para-text {{
  margin: 0; min-width: 0; white-space: pre-wrap; overflow-wrap: anywhere;
  font-family: Georgia, "Times New Roman", "Songti SC", serif;
  font-size: 1.07rem; line-height: 1.78;
}}
.foot {{
  margin-top: 32px; padding-top: 14px; border-top: 1px solid var(--line);
  color: var(--muted); font-size: 0.8rem; overflow-wrap: anywhere;
}}
kbd {{
  display: inline-block; padding: 0 5px; border: 1px solid var(--line);
  border-radius: 4px; background: var(--paper); font-size: 0.78rem;
}}
@media (max-width: 600px) {{
  .topbar-inner {{ padding: 8px 12px; }}
  .shell {{ padding: 0 12px 48px; }}
  .article-head {{ padding: 18px 0 14px; }}
  .panel {{ padding: 14px; }}
  .para-row {{ grid-template-columns: 2rem minmax(0, 1fr); gap: 0.4rem; padding: 12px 2px; }}
  .pnum {{ width: 1.75rem; height: 1.75rem; font-size: 0.74rem; }}
  .para-text {{ font-size: 1rem; line-height: 1.72; }}
  .tools button {{ padding: 5px 9px; font-size: 0.82rem; }}
}}
@media (prefers-reduced-motion: reduce) {{ html {{ scroll-behavior: auto; }} }}
</style>
</head>
<body>
<a class="skip" href="#article">跳到正文</a>
<div class="progress" aria-hidden="true"><div id="progress-bar"></div></div>
<div class="topbar">
  <div class="topbar-inner">
    <div class="brand">
      <span class="brand-id">{header_badge}</span>
      <span class="brand-title" title="{title_attr}">{title_text}</span>
    </div>
    <nav class="tools" aria-label="自学工具">
      <button type="button" data-panel="panel-toc" aria-expanded="false" aria-controls="panel-toc">目录</button>
      <button type="button" data-panel="panel-help" aria-expanded="false" aria-controls="panel-help">辅助</button>
      <button type="button" data-panel="panel-quiz" aria-expanded="false" aria-controls="panel-quiz">自测</button>
      <button type="button" data-panel="panel-review" aria-expanded="false" aria-controls="panel-review">回顾</button>
    </nav>
  </div>
</div>
<div class="shell">
  <header class="article-head">
    <h1>{title_text}</h1>
{kicker_html}{meta_block}    <div class="lead-note">先读原文，段落左侧编号可定位；辅助、自测与次日回顾按需打开。全篇 {n} 段，约 {total_words} 词。</div>
  </header>

  <section id="panel-toc" class="panel" hidden aria-labelledby="toc-h">
    <h2 id="toc-h" tabindex="-1">段落目录</h2>
    <p class="hint">点击段号定位；标红的是待回顾段落。键盘 <kbd>[</kbd> / <kbd>]</kbd> 切换段落。</p>
    <div class="toc-grid" id="toc-grid">
      {render_options(article.paragraphs)}
    </div>
  </section>

  <section id="panel-help" class="panel" hidden aria-labelledby="help-h">
    <h2 id="help-h" tabindex="-1">按需辅助</h2>
    <p class="hint">不提供译文、词义或文章结论；只给结构化提示，由你自己完成理解。</p>
    <div class="row">
      <label for="help-para">段落</label>
      <select id="help-para">
{render_options(article.paragraphs)}
      </select>
      <button type="button" class="btn" id="help-go">定位该段</button>
    </div>
    <div class="prompts">
      <h3>读这一段时问自己</h3>
      <ol>
        <li>这一段在推进什么：背景、数据、因果、转折，还是举例？</li>
        <li>哪一句是主干？把从句、插入语用斜线划开。</li>
        <li>圈出 1 个影响理解的词或短语，先自行猜义，再查证。</li>
        <li>合上原文，用自己的话写 1 句概括。</li>
      </ol>
      <h3>本段长句定位（仅按长度机械筛选，&gt; 28 词）</h3>
      <div class="list-inline" id="long-sentences"></div>
      <div class="row">
        <button type="button" class="btn" id="flag-current">标记待回顾</button>
        <button type="button" class="btn" id="unflag-current">取消标记</button>
      </div>
    </div>
  </section>

  <section id="panel-quiz" class="panel" hidden aria-labelledby="quiz-h">
    <h2 id="quiz-h" tabindex="-1">自测</h2>
    <p class="hint">先合上原文作答，再核对；不预设标准答案。</p>
    <div class="row">
      <label for="quiz-para">段落</label>
      <select id="quiz-para">
{render_options(article.paragraphs)}
      </select>
      <button type="button" class="btn primary" id="quiz-start">生成自测</button>
    </div>
    <div id="quiz-body" hidden>
      <h3>1. 一句话复述</h3>
      <div class="hint">不看原文，写出「第 <span id="quiz-num"></span> 段」的要点，再点「显示原文」核对。</div>
      <label class="sr-only" for="quiz-note">我的要点</label>
      <textarea id="quiz-note" rows="3" placeholder="自己的话，不要求与原文措辞一致"></textarea>
      <h3>2. 遮盖词回忆</h3>
      <div class="cloze" id="quiz-cloze"></div>
      <div class="row">
        <button type="button" class="btn" id="quiz-reveal">显示原文</button>
        <button type="button" class="btn" id="quiz-hide">重新遮盖</button>
      </div>
      <div class="row">
        <button type="button" class="btn primary" id="quiz-done">完成本段自测</button>
      </div>
    </div>
    <div class="count" id="quiz-summary"></div>
  </section>

  <section id="panel-review" class="panel" hidden aria-labelledby="review-h">
    <h2 id="review-h" tabindex="-1">次日回顾（约 8 分钟）</h2>
    <p class="hint">只依据你自己的标记与笔记；流程不生成文章结论。</p>
    <div class="count" id="review-status"></div>
    <ol class="steps">
      <li><label><input type="checkbox" data-step="1"> 看标题与首段，凭记忆说出文章讨论的问题（1 分钟）</label></li>
      <li><label><input type="checkbox" data-step="2"> 按段号快扫，重读昨日标记的段落（2 分钟）</label></li>
      <li><label><input type="checkbox" data-step="3"> 合上原文，用自己的话复述 2–3 段要点（3 分钟）</label></li>
      <li><label><input type="checkbox" data-step="4"> 打开「自测」核对遗漏词句，补记笔记（2 分钟）</label></li>
    </ol>
    <div class="row">
      <button type="button" class="btn" id="review-jump">跳到首个标记段落</button>
      <button type="button" class="btn" id="review-reset">清空今日勾选</button>
    </div>
    <h3>待回顾段落</h3>
    <div class="list-inline" id="review-flags"></div>
  </section>

  <main id="article" aria-label="原文正文">
{render_paragraphs(article.paragraphs)}
  </main>

  <footer class="foot">
    快捷键：<kbd>[</kbd> / <kbd>]</kbd> 上下段 · <kbd>c</kbd> 目录 · <kbd>a</kbd> 辅助 ·
    <kbd>t</kbd> 自测 · <kbd>r</kbd> 回顾 · <kbd>Esc</kbd> 关闭面板。标记与笔记仅保存在本机浏览器。
  </footer>
</div>
<div id="status" class="sr-only" role="status" aria-live="polite"></div>
<script nonce="wjstudy1">
(function () {{
  "use strict";
  var KEY = {js_storage_key};
  var TOTAL = {n};
  var state = {{ flags: [], tested: [], notes: {{}}, steps: {{}}, lastReview: "" }};
  var current = 1;
  var lastTrigger = null;
  var clozeState = null;
  var jumpLockUntil = 0;

  function today() {{
    var d = new Date();
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" +
      String(d.getDate()).padStart(2, "0");
  }}
  function load() {{
    try {{
      var raw = window.localStorage.getItem(KEY);
      if (raw) {{
        var saved = JSON.parse(raw);
        if (saved && typeof saved === "object") {{
          state.flags = Array.isArray(saved.flags) ? saved.flags : [];
          state.tested = Array.isArray(saved.tested) ? saved.tested : [];
          state.notes = saved.notes && typeof saved.notes === "object" ? saved.notes : {{}};
          state.steps = saved.steps && typeof saved.steps === "object" ? saved.steps : {{}};
          state.lastReview = typeof saved.lastReview === "string" ? saved.lastReview : "";
        }}
      }}
    }} catch (e) {{ /* file:// 下可能禁用存储，退化为内存态 */ }}
    if (state.lastReview !== today()) {{ state.steps = {{}}; }}
  }}
  function save() {{
    try {{ window.localStorage.setItem(KEY, JSON.stringify(state)); }} catch (e) {{}}
  }}
  function status(msg) {{ document.getElementById("status").textContent = msg; }}
  function paraEl(i) {{ return document.getElementById("p" + i); }}
  function paraText(i) {{
    var el = paraEl(i);
    var p = el ? el.querySelector(".para-text") : null;
    return p ? p.textContent : "";
  }}
  function setCurrent(i) {{
    if (i < 1 || i > TOTAL) return;
    current = i;
    var nums = document.querySelectorAll(".pnum");
    for (var k = 0; k < nums.length; k++) {{
      nums[k].setAttribute("aria-current", String(Number(nums[k].dataset.jump) === i));
    }}
  }}
  function jumpTo(i, focus) {{
    if (i < 1 || i > TOTAL) return;
    setCurrent(i);
    jumpLockUntil = Date.now() + 500;
    var el = paraEl(i);
    var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (el) el.scrollIntoView({{ block: "center", behavior: reduce ? "auto" : "smooth" }});
    if (focus) {{
      var btn = el && el.querySelector(".pnum");
      if (btn) btn.focus({{ preventScroll: true }});
    }}
    status("已定位到第 " + i + " 段");
  }}
  function togglePanel(id, trigger) {{
    var all = document.querySelectorAll(".panel");
    var target = document.getElementById(id);
    var willOpen = target.hidden;
    for (var k = 0; k < all.length; k++) {{
      all[k].hidden = true;
    }}
    var triggers = document.querySelectorAll(".tools button[data-panel]");
    for (var j = 0; j < triggers.length; j++) {{
      triggers[j].setAttribute("aria-expanded", "false");
    }}
    if (willOpen) {{
      target.hidden = false;
      if (trigger) trigger.setAttribute("aria-expanded", "true");
      lastTrigger = trigger;
      if (id === "panel-toc") renderToc();
      if (id === "panel-help") {{ helpSel.value = String(current); renderHelp(); }}
      if (id === "panel-quiz") {{ quizSel.value = String(current); renderQuizState(); }}
      if (id === "panel-review") renderReview();
      var heading = target.querySelector("h2");
      if (heading) heading.focus({{ preventScroll: true }});
    }} else if (trigger) {{
      lastTrigger = null;
      trigger.focus();
    }}
  }}
  function closeAll() {{
    var all = document.querySelectorAll(".panel");
    for (var k = 0; k < all.length; k++) all[k].hidden = true;
    var triggers = document.querySelectorAll(".tools button[data-panel]");
    for (var j = 0; j < triggers.length; j++) triggers[j].setAttribute("aria-expanded", "false");
    if (lastTrigger) {{ var t = lastTrigger; lastTrigger = null; t.focus(); }}
  }}
  function renderToc() {{
    var grid = document.getElementById("toc-grid");
    grid.textContent = "";
    for (var i = 1; i <= TOTAL; i++) {{
      var b = document.createElement("button");
      b.type = "button";
      b.className = "toc-btn" + (state.flags.indexOf(i) >= 0 ? " flagged" : "");
      b.textContent = "¶ " + i;
      b.setAttribute("aria-label", "跳到第 " + i + " 段" + (state.flags.indexOf(i) >= 0 ? "（待回顾）" : ""));
      b.addEventListener("click", (function (n) {{
        return function () {{ jumpTo(n, false); }};
      }})(i));
      grid.appendChild(b);
    }}
  }}
  function splitSentences(text) {{
    var clean = text.replace(/\s+/g, " ").trim();
    var parts = clean.split(/([.!?])\s+(?=[A-Z“"(\[])/);
    var out = [];
    for (var i = 0; i < parts.length; i += 2) {{
      var s = (parts[i] + (parts[i + 1] || "")).trim();
      if (s) out.push(s);
    }}
    return out;
  }}
  function countWords(s) {{
    var m = s.match(/[A-Za-z0-9]+(?:['’\-][A-Za-z0-9]+)*/g);
    return m ? m.length : 0;
  }}
  function renderHelp() {{
    var div = document.getElementById("long-sentences");
    var text = paraText(current);
    var sents = splitSentences(text);
    div.textContent = "";
    var found = 0;
    for (var i = 0; i < sents.length; i++) {{
      var w = countWords(sents[i]);
      if (w > 28) {{
        found++;
        var tag = document.createElement("span");
        tag.className = "tag";
        tag.textContent = "第 " + (i + 1) + " 句 · " + w + " 词";
        div.appendChild(tag);
      }}
    }}
    if (!found) {{
      var none = document.createElement("span");
      none.className = "tag";
      none.textContent = "本段无超过 28 词的句子";
      div.appendChild(none);
    }}
  }}
  function syncFlagsUI() {{
    var nums = document.querySelectorAll(".pnum");
    for (var k = 0; k < nums.length; k++) {{
      var idx = Number(nums[k].dataset.jump);
      nums[k].classList.toggle("flagged", state.flags.indexOf(idx) >= 0);
    }}
    if (!document.getElementById("panel-toc").hidden) renderToc();
    if (!document.getElementById("panel-review").hidden) renderReview();
  }}
  function setFlag(i, on) {{
    var pos = state.flags.indexOf(i);
    if (on && pos < 0) state.flags.push(i);
    if (!on && pos >= 0) state.flags.splice(pos, 1);
    state.flags.sort(function (a, b) {{ return a - b; }});
    save();
    syncFlagsUI();
    status(on ? "已标记第 " + i + " 段待回顾" : "已取消第 " + i + " 段标记");
  }}
  var COMMON = {{ the:1, and:1, that:1, with:1, from:1, this:1, have:1, are:1, was:1, were:1,
    their:1, they:1, been:1, more:1, than:1, when:1, what:1, which:1, would:1, could:1,
    about:1, there:1, after:1, before:1, into:1, over:1, also:1, some:1, such:1, only:1,
    other:1, these:1, those:1, because:1, while:1, where:1, still:1, even:1, much:1 }};
  function pickCloze(text) {{
    var words = text.match(/[A-Za-z][A-Za-z'\-]{{7,}}/g) || [];
    var picked = [], seen = {{}};
    for (var i = 0; i < words.length && picked.length < 5; i++) {{
      var low = words[i].toLowerCase().replace(/^[^a-z]+|[^a-z]+$/g, "");
      if (low.length < 8 || COMMON[low] || seen[low]) continue;
      seen[low] = 1;
      picked.push(words[i]);
    }}
    return picked;
  }}
  function renderCloze(reveal) {{
    var box = document.getElementById("quiz-cloze");
    box.textContent = "";
    var text = paraText(clozeState.index);
    if (reveal || !clozeState.words.length) {{
      box.textContent = text;
      return;
    }}
    var re = new RegExp("(" + clozeState.words.map(function (w) {{
      return w.replace(/[.*+?^${{}}()|[\\]\\\\]/g, "\\\\$&");
    }}).join("|") + ")", "g");
    var parts = text.split(re);
    for (var i = 0; i < parts.length; i++) {{
      if (clozeState.words.indexOf(parts[i]) >= 0) {{
        var blank = document.createElement("span");
        blank.className = "blank";
        blank.textContent = "____";
        box.appendChild(blank);
      }} else {{
        box.appendChild(document.createTextNode(parts[i]));
      }}
    }}
  }}
  function renderQuizState() {{
    var done = state.tested.length;
    document.getElementById("quiz-summary").textContent = "已自测 " + done + " / " + TOTAL + " 段";
  }}
  function startQuiz(i) {{
    setCurrent(i);
    var text = paraText(i);
    clozeState = {{ index: i, words: pickCloze(text) }};
    document.getElementById("quiz-body").hidden = false;
    document.getElementById("quiz-num").textContent = String(i);
    document.getElementById("quiz-note").value = state.notes[String(i)] || "";
    renderCloze(false);
    status("第 " + i + " 段自测已生成");
  }}
  function renderReview() {{
    var statusEl = document.getElementById("review-status");
    var todayStr = today();
    var checked = 0;
    var boxes = document.querySelectorAll("[data-step]");
    for (var i = 0; i < boxes.length; i++) {{
      var key = boxes[i].getAttribute("data-step");
      boxes[i].checked = Boolean(state.steps[key]);
      if (boxes[i].checked) checked++;
    }}
    if (state.lastReview === todayStr && checked === boxes.length) {{
      statusEl.textContent = "今天已完成回顾（" + todayStr + "）。";
    }} else if (!state.lastReview || state.lastReview < todayStr) {{
      statusEl.textContent = "建议今日回顾；上次回顾：" + (state.lastReview || "无记录") + "。";
    }} else {{
      statusEl.textContent = "今日回顾进行中：" + checked + " / " + boxes.length + " 步。";
    }}
    var flags = document.getElementById("review-flags");
    flags.textContent = "";
    if (!state.flags.length) {{
      var empty = document.createElement("span");
      empty.className = "tag";
      empty.textContent = "暂无标记段落（可在「辅助」中标记）";
      flags.appendChild(empty);
      return;
    }}
    for (var j = 0; j < state.flags.length; j++) {{
      (function (idx) {{
        var b = document.createElement("button");
        b.type = "button";
        b.className = "toc-btn";
        b.textContent = "¶ " + idx;
        b.setAttribute("aria-label", "跳到待回顾第 " + idx + " 段");
        b.addEventListener("click", function () {{ jumpTo(idx, false); }});
        flags.appendChild(b);
      }})(state.flags[j]);
    }}
  }}

  load();
  syncFlagsUI();
  renderQuizState();

  var triggers = document.querySelectorAll(".tools button[data-panel]");
  for (var t = 0; t < triggers.length; t++) {{
    (function (btn) {{
      btn.addEventListener("click", function () {{ togglePanel(btn.getAttribute("data-panel"), btn); }});
    }})(triggers[t]);
  }}
  var pnums = document.querySelectorAll(".pnum");
  for (var k = 0; k < pnums.length; k++) {{
    (function (btn) {{
      btn.addEventListener("click", function () {{ jumpTo(Number(btn.dataset.jump), true); }});
    }})(pnums[k]);
  }}
  function updateProgress() {{
    var doc = document.documentElement;
    var max = doc.scrollHeight - window.innerHeight;
    var pct = max > 0 ? Math.min(100, Math.max(0, window.scrollY / max * 100)) : 100;
    document.getElementById("progress-bar").style.width = pct.toFixed(1) + "%";
  }}
  window.addEventListener("scroll", updateProgress, {{ passive: true }});
  window.addEventListener("resize", updateProgress);
  updateProgress();

  if ("IntersectionObserver" in window) {{
    var observer = new IntersectionObserver(function (entries) {{
      if (Date.now() < jumpLockUntil) return;
      var best = null;
      for (var i = 0; i < entries.length; i++) {{
        if (entries[i].isIntersecting && (!best || entries[i].intersectionRatio > best.intersectionRatio)) {{
          best = entries[i];
        }}
      }}
      if (best) setCurrent(Number(best.target.id.slice(1)));
    }}, {{ rootMargin: "-20% 0px -45% 0px", threshold: [0, 0.2, 0.6] }});
    var rows = document.querySelectorAll(".para-row");
    for (var r = 0; r < rows.length; r++) observer.observe(rows[r]);
  }}

  var helpSel = document.getElementById("help-para");
  var quizSel = document.getElementById("quiz-para");
  helpSel.value = String(current);
  quizSel.value = String(current);
  helpSel.addEventListener("change", function () {{
    setCurrent(Number(helpSel.value));
    quizSel.value = helpSel.value;
    renderHelp();
  }});
  quizSel.addEventListener("change", function () {{
    setCurrent(Number(quizSel.value));
    helpSel.value = quizSel.value;
  }});
  document.getElementById("help-go").addEventListener("click", function () {{
    jumpTo(Number(helpSel.value), false);
  }});
  document.getElementById("flag-current").addEventListener("click", function () {{
    setFlag(Number(helpSel.value), true);
  }});
  document.getElementById("unflag-current").addEventListener("click", function () {{
    setFlag(Number(helpSel.value), false);
  }});
  document.getElementById("quiz-start").addEventListener("click", function () {{
    startQuiz(Number(quizSel.value));
  }});
  document.getElementById("quiz-reveal").addEventListener("click", function () {{
    if (clozeState) renderCloze(true);
  }});
  document.getElementById("quiz-hide").addEventListener("click", function () {{
    if (clozeState) renderCloze(false);
  }});
  document.getElementById("quiz-note").addEventListener("input", function (e) {{
    if (!clozeState) return;
    state.notes[String(clozeState.index)] = e.target.value;
    save();
  }});
  document.getElementById("quiz-done").addEventListener("click", function () {{
    if (!clozeState) return;
    var idx = clozeState.index;
    if (state.tested.indexOf(idx) < 0) state.tested.push(idx);
    save();
    renderQuizState();
    status("第 " + idx + " 段自测已记录");
  }});
  var stepBoxes = document.querySelectorAll("[data-step]");
  for (var s = 0; s < stepBoxes.length; s++) {{
    stepBoxes[s].addEventListener("change", function (e) {{
      state.steps[e.target.getAttribute("data-step")] = e.target.checked;
      if (Object.keys(state.steps).length) state.lastReview = today();
      save();
      renderReview();
    }});
  }}
  document.getElementById("review-jump").addEventListener("click", function () {{
    if (state.flags.length) jumpTo(state.flags[0], false);
    else status("暂无待回顾段落");
  }});
  document.getElementById("review-reset").addEventListener("click", function () {{
    state.steps = {{}};
    save();
    renderReview();
    status("已清空今日勾选");
  }});

  document.addEventListener("keydown", function (e) {{
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    var tag = e.target && e.target.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" ||
        (e.target && e.target.isContentEditable)) return;
    var map = {{ c: "panel-toc", a: "panel-help", t: "panel-quiz", r: "panel-review" }};
    var key = e.key.toLowerCase();
    if (key === "escape") {{ closeAll(); return; }}
    if (key === "[") {{ e.preventDefault(); jumpTo(current - 1, true); return; }}
    if (key === "]") {{ e.preventDefault(); jumpTo(current + 1, true); return; }}
    if (map[key]) {{
      e.preventDefault();
      var btn = document.querySelector('.tools button[data-panel="' + map[key] + '"]');
      togglePanel(map[key], btn);
    }}
  }});
}})();
</script>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="从本地 Markdown 直接生成单文件离线自学 HTML（仅标准库）"
    )
    parser.add_argument("--markdown", required=True, type=Path, help="输入 Markdown 路径")
    parser.add_argument("--out", required=True, type=Path, help="输出 HTML 路径")
    args = parser.parse_args(argv)

    if not args.markdown.is_file():
        parser.error(f"输入文件不存在：{args.markdown}")
    if same_input_output(args.markdown, args.out):
        parser.error(f"拒绝覆盖输入源文件：--out 与 --markdown 指向同一文件（{args.out}）")
    if args.out.is_dir():
        parser.error(f"输出路径是目录：{args.out}")

    article = parse_article(args.markdown)
    output = render_html(article)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(output, encoding="utf-8")
    print(
        f"已生成 {args.out} | 标题：{article.title} | 段落：{len(article.paragraphs)} | "
        f"正文词数：{sum(word_count(p) for p in article.paragraphs)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
