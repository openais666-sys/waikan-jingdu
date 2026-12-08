# 外刊精读 PDF 生产线

把一篇英文长文排成可打印的 **A4 双语精读 PDF**：左栏原文连续流 + 右栏同页注释，段末译文与语言点，末页长难句拆解与可复用句式。

不是翻译工具，是**排版引擎**。它解决的是「译文、注释、原文三者怎么在同一页上对齐」这个具体问题。

## 它长什么样

| 位置 | 内容 |
|---|---|
| 左栏 100mm | 标题区（标题/副题/导语/头图/背景速览）→ 原文连续流（行内红段号、加粗短语带上标）→ 每段后接译文块与语言点 |
| 右栏 78mm | 本页单词注释卡（蓝词头、红编号、音标词性、释义、近义/搭配、例句）→ 页末 SCOUT 辨析 → 专业知识卡 → 核心搭配速记 |
| 末页 | 长难句拆解（彩色成分标注）+ PATTERN LAB（可复用句式） |

![封面页](examples/screenshots/01-cover.png)

<p align="center"><em>第 1 页：标题区 + 头图 + 原文连续流 + 右栏注释</em></p>

![注释页](examples/screenshots/02-notes.png)

<p align="center"><em>正文页：句子连续、段号行内、段末译文与语言点，右栏只放本页出现的注释</em></p>

![模块页](examples/screenshots/03-module.png)

<p align="center"><em>末页：长难句成分标注 + PATTERN LAB 可复用句式</em></p>

> 以上截图来自 `templates/content_example.py` 的**虚构示例文章**，不含任何真实外刊内容。

## 核心设计

1. **左栏连续**：段落内的句子合并进同一个流，只在页边界断开。句子仍是分页的最小原子，但视觉上是一整段。
2. **注释同页**：右栏只放本页正文里实际出现的 `<sup>` 编号对应的卡片，短语卡不进右栏。
3. **DP 分页**：先用 Playwright 实测每个候选区间的高度，再用动态规划求最少页数，二分出最小单页上限，避免「前几页塞满、末页只剩一个译文体」。
4. **逐条填白**：右栏空白按「知识卡 → SCOUT ≤8 条 → 核心搭配速记」顺序逐条实测插入，放不下就退回。

## 快速开始

```bash
pip install playwright lxml pymupdf pillow
python -m playwright install chromium     # 没有本地 Chrome 时

export WAIKAN_CONTENT=content_example
export WAIKAN_MODULES=modules_example
export WAIKAN_CONTENT_DIR=./templates
export WAIKAN_OUT=./out
export WAIKAN_WORKDIR=run_example

python skills/waikan-jingdu/engine/build_batch.py
python skills/waikan-jingdu/scripts/render.py --html out/run_example/final.html --pdf out/example.pdf
python skills/waikan-jingdu/scripts/qa.py --pdf out/example.pdf --html out/run_example/final.html --out out/qa
```

`templates/content_example.py` 是一篇虚构的示例文章，复制改名即可换成你自己的。

## 技能市场包

`dist/waikan-jingdu.zip` 是可直接上传的 WorkBuddy 技能包，已通过官方 `package_skill.py` 校验。

包内结构遵循标准规范：`SKILL.md`（含 `agent_created: true`）+ `scripts/`（引擎与工具）+ `references/`（按需加载的文档）+ `assets/`（示例内容模块）。

解压后可用：

```bash
export WAIKAN_CONTENT=content_example
export WAIKAN_MODULES=modules_example
export WAIKAN_CONTENT_DIR=<skill-dir>/assets
python scripts/build_batch.py
```

## 仓库结构

```
skills/
├─ waikan-jingdu/            # 主技能：PDF 生产线
│  ├─ SKILL.md
│  ├─ engine/                # 分页引擎 + 版式库
│  ├─ scripts/               # 渲染 / QA / 测高
│  └─ references/            # 数据结构、版式规则、踩坑
├─ waikan-content-audit/     # 内容审计：保真、编号、标点
├─ waikan-layout-triage/     # 版面诊断：空白/裁切/对齐的根因对照
└─ waikan-modules/           # 扩展模块：长难句、侦察兵
templates/                   # 可直接复制的内容模块示例
examples/screenshots/        # 截图
```

后续新增能力直接放进 `skills/<name>/`，互不干扰。

## 环境

- Python 3.10+
- `playwright`、`lxml`、`pymupdf`、`pillow`
- Chrome（或用 Playwright 自带的 Chromium）

## 版权

本项目只提供**排版能力**，不提供任何文章内容。示例文章为自编虚构文本。

使用者必须自行确保对原文拥有使用权；产出物仅限个人学习或已获授权的范围。请勿用本工具批量复制、传播受版权保护的内容。

## License

代码 MIT；文档 CC BY-NC 4.0。
