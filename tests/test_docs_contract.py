# -*- coding: utf-8 -*-
"""Consistency checks between README.md / SKILL.md and the actual sources."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
README = REPO_ROOT / "README.md"
SKILL = REPO_ROOT / "skills" / "waikan-jingdu" / "SKILL.md"
BUILD_BATCH = REPO_ROOT / "skills" / "waikan-jingdu" / "engine" / "build_batch.py"
SHARED_COMMAND = (
    "python skills/waikan-jingdu/engine/build_study.py "
    "--markdown <input.md> --out <output.html>"
)


class DocsContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.readme = README.read_text(encoding="utf-8")
        cls.skill = SKILL.read_text(encoding="utf-8")
        cls.batch_source = BUILD_BATCH.read_text(encoding="utf-8")

    def test_shared_screen_command_is_documented(self):
        self.assertIn(SHARED_COMMAND, self.readme)
        self.assertIn(SHARED_COMMAND, self.skill)

    def test_powershell_examples_and_mode_choice(self):
        for name, text in (("README.md", self.readme), ("SKILL.md", self.skill)):
            with self.subTest(doc=name):
                self.assertIn("PowerShell", text)
                self.assertIn("$env:", text)
                self.assertIn("Start-Process", text)
                self.assertIn("离线 HTML", text)
                self.assertIn("打印 PDF", text)
                self.assertIn("浏览器自动化", text)
                self.assertIn("Playwright", text)
                self.assertIn("failures=0", text)
                self.assertIn("WAIKAN_REAL_STUDY_DIR", text)

    def test_skill_env_defaults_match_build_batch_source(self):
        extracted = dict(
            re.findall(
                r'os\.environ\.get\("([A-Z_]+)",\s*"([^"]+)"\)',
                self.batch_source,
            )
        )
        for var in ("WAIKAN_CONTENT", "BODY_FONT", "ZH_FONT", "LP_FONT", "WAIKAN_WORKDIR", "WAIKAN_AVAIL_L"):
            with self.subTest(var=var):
                self.assertIn(var, extracted, f"源码中未找到 {var} 的默认值")
                row = re.search(rf"^\| `{var}` \|.*$", self.skill, re.M)
                self.assertIsNotNone(row, f"SKILL.md 环境变量表缺少 {var}")
                self.assertIn(f"`{extracted[var]}`", row.group(0))

        out_row = re.search(r"^\| `WAIKAN_OUT` \|.*$", self.skill, re.M)
        self.assertIsNotNone(out_row)
        self.assertIn("skills/waikan-jingdu/out", out_row.group(0))
        chrome_row = re.search(r"^\| `WAIKAN_CHROME` \|.*$", self.skill, re.M)
        self.assertIsNotNone(chrome_row)
        self.assertIn("自动探测", chrome_row.group(0))
        content_row = re.search(r"^\| `WAIKAN_CONTENT` \|.*$", self.skill, re.M)
        self.assertIn("content_graduate", content_row.group(0))
        self.assertIn("content_example", content_row.group(0))

        # 旧文档中与源码不符的值/参数不应再作为当前默认值出现
        self.assertNotIn("11.6 / 10.4 / 8.4", self.skill)
        self.assertNotIn("templates/content.example.py", self.skill)
        self.assertNotIn("| `WAIKAN_MAX_CARDS` |", self.skill)
        self.assertIn("WAIKAN_MAX_CARDS", self.skill)  # 明确说明其当前不生效

        maxcards = re.search(r"^\s*MAXCARDS\s*=\s*(\d+)", self.batch_source, re.M)
        self.assertIsNotNone(maxcards, "build_batch.py 中未找到 MAXCARDS 硬编码")
        self.assertIn(f"MAXCARDS = {maxcards.group(1)}", self.skill)

    def test_documented_source_paths_exist(self):
        pattern = re.compile(r"(?:skills|templates)/[A-Za-z0-9_./-]+\.(?:py|md)")
        engine_available = (REPO_ROOT / "skills" / "waikan-jingdu" / "engine" / "build_study.py").is_file()
        checked = set()
        for name, text in (("README.md", self.readme), ("SKILL.md", self.skill)):
            for rel in sorted(set(pattern.findall(text))):
                checked.add(rel)
                target = REPO_ROOT / rel
                if rel.endswith("build_study.py") and not engine_available:
                    continue
                with self.subTest(doc=name, path=rel):
                    self.assertTrue(target.is_file(), f"{name} 引用了不存在的路径: {rel}")
        self.assertIn("skills/waikan-jingdu/engine/build_batch.py", checked)
        self.assertIn("templates/content_example.py", checked)

    def test_skill_frontmatter_kept(self):
        self.assertTrue(self.skill.startswith("---\n"))
        head = self.skill.split("---", 2)[1]
        self.assertIn("name: waikan-jingdu", head)
        self.assertIn("agent_created: true", head)
        self.assertIn("description_zh:", head)
        self.assertIn("description_en:", head)


if __name__ == "__main__":
    unittest.main()
