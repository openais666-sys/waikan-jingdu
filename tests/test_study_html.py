# -*- coding: utf-8 -*-
"""Acceptance tests for the offline study HTML entry point (build_study.py).

The shared command contract is:

    python skills/waikan-jingdu/engine/build_study.py --markdown <input.md> --out <output.html>

Default tests use only self-authored fixtures under tests/fixtures/.
Real local samples run only when explicitly pointed at by local env vars:

    WAIKAN_REAL_STUDY_DIR   directory containing 3634_*.md and 3638_*.md
    WAIKAN_REAL_STUDY_SHORT explicit path to a short real sample
    WAIKAN_REAL_STUDY_LONG  explicit path to a long real sample

Engine lookup for isolated worktrees:

    WAIKAN_STUDY_ENGINE     path to a read-only build_study.py from another worktree
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from support import (  # noqa: E402
    FIXTURES,
    article_main,
    assert_no_image_leak,
    assert_single_file_offline,
    expected_article,
    parse_html,
    run_study,
    study_engine_path,
    word_count,
)

SHORT = FIXTURES / "short_article.md"
LONG = FIXTURES / "long_article.md"
ESCAPING = FIXTURES / "escaping_article.md"


class _StudyTestBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = study_engine_path()
        if cls.engine is None:
            raise unittest.SkipTest(
                "未找到 build_study.py；请设置 WAIKAN_STUDY_ENGINE 指向可读的引擎脚本"
            )
        cls.tmp = tempfile.TemporaryDirectory(prefix="wj-study-")
        cls.tmp_path = Path(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        tmp = getattr(cls, "tmp", None)
        if tmp is not None:
            tmp.cleanup()

    def build(self, source: Path, name: str | None = None) -> tuple[Path, str]:
        out = self.tmp_path / (name or (source.stem + ".html"))
        result = run_study(self.engine, source, out)
        self.assertEqual(
            result.returncode,
            0,
            f"build_study.py 失败 rc={result.returncode}\nstdout={result.stdout}\nstderr={result.stderr}",
        )
        self.assertTrue(out.is_file(), "未产出 HTML 文件")
        html_text = out.read_text(encoding="utf-8")
        self.assertGreater(len(html_text), 1000)
        return out, html_text

    def assert_fidelity(self, html_text: str, source: Path) -> list[str]:
        title, paragraphs = expected_article(source)
        parsed = parse_html(html_text)
        self.assertEqual(parsed.h1s, [title], "标题应保真且只出现一个 h1")
        self.assertEqual(parsed.paragraphs, paragraphs, "正文段落应逐字保真")
        self.assertEqual(len(paragraphs), len(parsed.paragraphs))
        return paragraphs


class StudyHtmlSyntheticTest(_StudyTestBase):
    def test_short_article_command(self):
        _out, html_text = self.build(SHORT)
        paragraphs = self.assert_fidelity(html_text, SHORT)
        self.assertEqual(len(paragraphs), 5)
        self.assertIn("Practice | Slow Travel", html_text, "导语/栏目行应保留在正文之外")
        self.assertNotIn("Practice | Slow Travel", article_main(html_text))
        assert_single_file_offline(self, html_text)
        assert_no_image_leak(self, html_text, SHORT)

    def test_long_article_command(self):
        _out, html_text = self.build(LONG)
        paragraphs = self.assert_fidelity(html_text, LONG)
        self.assertEqual(len(paragraphs), 11)
        self.assertGreater(sum(word_count(p) for p in paragraphs), 700)
        assert_single_file_offline(self, html_text)
        assert_no_image_leak(self, html_text, LONG)

    def test_unicode_and_space_paths(self):
        src_rel = Path("素材 目录 (只读) — 测试") / "短文 样本—3634 (测试).md"
        out_rel = Path("输出 目录 (生成) — 结果") / "自学 页面—3634.html"
        src_abs = self.tmp_path / src_rel
        src_abs.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SHORT, src_abs)

        # 相对路径 + 中文 + 空格 + 破折号 + 不存在的输出父目录
        result = run_study(self.engine, src_rel, out_rel, cwd=self.tmp_path)
        self.assertEqual(
            result.returncode,
            0,
            f"Unicode/空格路径失败 rc={result.returncode}\nstderr={result.stderr}",
        )
        out_abs = self.tmp_path / out_rel
        self.assertTrue(out_abs.is_file(), "未在含中文空格的输出路径生成 HTML")
        self.assertEqual([p.name for p in out_abs.parent.iterdir()], [out_abs.name], "应只输出单个 HTML 文件")
        html_text = out_abs.read_text(encoding="utf-8")
        self.assert_fidelity(html_text, src_abs)
        assert_single_file_offline(self, html_text)
        assert_no_image_leak(self, html_text, src_abs)

    def test_image_list_and_local_paths_stay_out_of_html(self):
        for source in (SHORT, LONG, ESCAPING):
            with self.subTest(source=source.name):
                _out, html_text = self.build(source)
                assert_no_image_leak(self, html_text, source)
                main = article_main(html_text)
                self.assertIn('<details class="meta">', html_text, "元数据应与正文分离展示")
                meta_start = html_text.index('<details class="meta">')
                meta_end = html_text.index("</details>", meta_start)
                meta_block = html_text[meta_start:meta_end]
                if source is not ESCAPING:
                    self.assertIn("The Example Weekly", meta_block)
                    self.assertIn("ID", meta_block)
                self.assertNotIn("The Example Weekly", main)
                self.assertNotIn("刊物", main)
                self.assertNotIn("词数", main)

    def test_text_fidelity_and_unicode(self):
        _out, short_html = self.build(SHORT)
        for token in (
            "o’clock",
            "café",
            "“It is not faster,”",
            "£45—about €52—",
            "“but it is kinder to the planet.”",
        ):
            self.assertIn(token, short_html, f"Unicode 标点/字符未原样保留: {token}")
        self.assert_fidelity(short_html, SHORT)

        _out, long_html = self.build(LONG)
        for token in ("country’s", "“terrifying and wonderfully concrete”", "seventy-four", "—"):
            self.assertIn(token, long_html)
        self.assert_fidelity(long_html, LONG)

    def test_escaping_of_html_and_script_content(self):
        _out, html_text = self.build(ESCAPING)
        title, paragraphs = expected_article(ESCAPING)
        parsed = parse_html(html_text)

        self.assertEqual(parsed.h1s, [title])
        self.assertEqual(parsed.paragraphs, paragraphs)
        self.assertEqual(
            title,
            'A & B <Test> "Quotes" — Café',
        )

        low = html_text.lower()
        # 正文中的标签必须作为文本转义，而不是变成可执行标记
        self.assertNotIn('<script>alert("body")</script>', low)
        self.assertNotIn("<img src=\"x\"", low)
        self.assertNotIn("<img src=x", low)
        # 元数据里的标签同样必须转义，且不得提前闭合内联脚本
        self.assertNotIn("</script><script>alert(\"meta\")", low)
        self.assertNotIn("<b>example</b>", low)
        self.assertEqual(low.count("<script"), 1, "只应有一个内联脚本")
        self.assertEqual(low.count("</script>"), 1, "</script> 不得被数据提前闭合")
        # 图片清单整段丢弃（包括其中的脚本片段与本地路径）
        self.assertNotIn('alert("image")', low)
        self.assertNotIn("93_9002_badc0de", low)
        self.assertNotIn("图片清单", html_text)

        # 转义后可还原的实体
        self.assertIn('&lt;script&gt;alert("body")&lt;/script&gt;', html_text)
        self.assertIn("5 &lt; 6 &amp; 7 &gt; 2", html_text)
        self.assertIn("&lt;b&gt;Example&lt;/b&gt; &amp; Co", html_text)
        self.assertIn('title="A &amp; B &lt;Test&gt; &quot;Quotes&quot; — Café"', html_text)
        self.assertIn("&lt;/script&gt;", html_text)

        assert_single_file_offline(self, html_text)
        assert_no_image_leak(self, html_text, ESCAPING)

    def test_refuses_to_overwrite_input_markdown(self):
        src = self.tmp_path / "original.md"
        shutil.copyfile(SHORT, src)
        before = src.read_bytes()
        result = run_study(self.engine, src, src)
        self.assertNotEqual(result.returncode, 0, "--out 指向输入文件时必须拒绝")
        self.assertEqual(src.read_bytes(), before, "输入 Markdown 不得被改写或覆盖")


class StudyHtmlRealSamplesTest(_StudyTestBase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env_short = os.environ.get("WAIKAN_REAL_STUDY_SHORT")
        cls.env_long = os.environ.get("WAIKAN_REAL_STUDY_LONG")
        cls.env_dir = os.environ.get("WAIKAN_REAL_STUDY_DIR")
        cls.real_env_specified = bool(cls.env_short or cls.env_long or cls.env_dir)
        cls.dir_error = None
        cls.short_path = Path(cls.env_short) if cls.env_short else None
        cls.long_path = Path(cls.env_long) if cls.env_long else None
        if cls.env_dir:
            directory = Path(cls.env_dir)
            if not directory.is_dir():
                cls.dir_error = f"WAIKAN_REAL_STUDY_DIR 不存在或不是目录: {directory}"
            else:
                if cls.short_path is None:
                    matches = sorted(directory.glob("3634_*.md"))
                    cls.short_path = matches[0] if matches else None
                if cls.long_path is None:
                    matches = sorted(directory.glob("3638_*.md"))
                    cls.long_path = matches[0] if matches else None

    def _run_real(self, label: str, path: Path | None, env_name: str):
        if not self.real_env_specified:
            self.skipTest(
                "未设置真实样本环境变量（WAIKAN_REAL_STUDY_DIR / _SHORT / _LONG）；跳过真实样本验收"
            )
        if self.dir_error:
            self.fail(self.dir_error)
        if path is None:
            self.skipTest(f"本地目录中未找到 {env_name} 对应的真实样本文件")
        if not path.is_file():
            self.fail(f"指定的真实样本不存在: {path}")

        out = self.tmp_path / f"real_{label}.html"
        result = run_study(self.engine, path, out)
        self.assertEqual(
            result.returncode,
            0,
            f"真实样本 {label} 构建失败 rc={result.returncode}\nstderr={result.stderr}",
        )
        self.assertTrue(out.is_file())
        html_text = out.read_text(encoding="utf-8")

        paragraphs = self.assert_fidelity(html_text, path)
        assert_single_file_offline(self, html_text)
        assert_no_image_leak(self, html_text, path)
        # 本地绝对路径、文件名不应写入产物
        self.assertNotIn(str(path), html_text)
        self.assertNotIn(str(path.resolve()), html_text)
        self.assertNotIn(path.as_uri(), html_text)

        print(
            f"[real:{label}] paragraphs={len(paragraphs)} "
            f"words={sum(word_count(p) for p in paragraphs)} bytes={len(html_text.encode('utf-8'))}",
            flush=True,
        )

    def test_real_short_sample(self):
        self._run_real("short", self.short_path, "3634_*.md / WAIKAN_REAL_STUDY_SHORT")

    def test_real_long_sample(self):
        self._run_real("long", self.long_path, "3638_*.md / WAIKAN_REAL_STUDY_LONG")


if __name__ == "__main__":
    unittest.main()
