---
name: waikan-jingdu
version: 1.0.0
display_name: 外刊精读 PDF 排版
display_name_en: Close-Reading PDF Studio
description_zh: 把英文外刊长文排成可打印的 A4 双语精读 PDF：左栏原文连续流、右栏同页词汇注释、段末译文与语言点，末页长难句拆解与可复用句式。含内容建模、DP 均衡分页、Playwright 渲染与逐页 QA 验收。
description_en: Turn an English long-form article into a printable A4 bilingual close-reading PDF, with a continuous source-text column, same-page vocabulary notes, per-paragraph translation, sentence deconstruction and reusable writing patterns. Includes content modelling, balanced pagination, Playwright rendering and page-by-page QA.
agent_created: true
description: 把一篇英文外刊文章排成 A4 双语精读 PDF：左栏原文连续流 + 右栏同页注释、短语块、段末译文与语言点，末页长难句拆解与可复用句式。含内容建模、逐页实测分页、Playwright 渲染、QA 验收的完整生产线。当用户要把外刊/英文长文做成可打印的双语精读 PDF、或要修版式空白/裁切/注释错页时使用。
---

# 外刊精读 PDF 生产线

## 何时用

- 要把一篇英文文章做成可打印的双语精读 PDF。
- 已有 PDF 要修版面：页底空白、文字被裁、注释与原文不同页、编号乱序。

不适用：只想要译文或笔记（用普通对话即可）、没有原文授权的情况。

## 交付物

一份 A4 PDF，结构固定为：

| 位置 | 内容 |
|---|---|
| 页眉 | `OverHorizon外刊精读` + 页码 |
| 左栏 100mm | 标题区（标题/副题/导语/头图/背景速览）→ 原文连续流（行内红段号、加粗短语带上标）→ 每段后接译文块与语言点 |
| 右栏 78mm | 本页单词注释卡（蓝词头、红编号、音标词性、释义、近义/搭配、例句）；页末 SCOUT 辨析；专业知识卡；核心搭配速记 |
| 末页 | 长难句拆解（彩色成分标注）+ PATTERN LAB（可复用句式） |

## 目录结构

```
skills/waikan-jingdu/
├─ SKILL.md
├─ scripts/build_rows.py      # 版式库：LAYOUTS、CSS、卡片渲染
├─ scripts/build_batch.py     # 分页引擎：DP 均衡分页 + 右栏配对 + 填充 + 渲染
├─ scripts/render.py         # HTML → PDF（Playwright）
├─ scripts/qa.py             # A4/页数/余白/逐页 PNG
├─ scripts/measure.py        # 独立测高
├─ references/
   ├─ pipeline.md            # 全链路与参数
   ├─ layout-rules.md        # 版式不变量（改版必读）
   ├─ content-schema.md      # 内容数据结构
   └─ pitfalls.md            # 踩坑清单
└─ assets/                   # 可复制的内容模块示例
```

## 工作流

1. **写内容模块** `content_<slug>.py`：`META / TITLE_CARDS / PARAS / LEFT_NOTES / SENTENCES / SCOUT / REUSE`，字段见 `references/content-schema.md`，可照抄 `templates/content.example.py`。
2. **（可选）模块数据** `modules_<slug>.py`：`KEYBOXES / KEYBOX_PAGES / MINDMAP_ROOT / MINDMAP_ITEMS`。
3. **构建**：引擎自己分页并写出 `final.html`，控制台打印每页左/右栏底部位置。
4. **渲染**：`scripts/render.py --html <run>/final.html --pdf out/x.pdf`。
5. **QA**：`scripts/qa.py`，看 failures / warnings / body gaps，并逐页看图。
6. **归档**：PDF + 内容模块 + 元数据。

```bash
export WAIKAN_CONTENT=content_example
export WAIKAN_CONTENT_DIR=./templates
export WAIKAN_WORKDIR=run_example
python skills/waikan-jingdu/scripts/build_batch.py
python skills/waikan-jingdu/scripts/render.py --html out/run_example/final.html --pdf out/example.pdf
python skills/waikan-jingdu/scripts/qa.py --pdf out/example.pdf --html out/run_example/final.html --out out/qa
```

## 环境变量

| 变量 | 作用 | 默认 |
|---|---|---|
| `WAIKAN_CONTENT` | 内容模块名 | `content_example` |
| `WAIKAN_MODULES` | 模块数据模块名 | 空 |
| `WAIKAN_CONTENT_DIR` | 内容模块所在目录 | 引擎同级 |
| `WAIKAN_OUT` | 输出根目录 | `engine/../out` |
| `WAIKAN_WORKDIR` | 本次构建子目录 | `run` |
| `WAIKAN_CHROME` | Chrome 可执行文件 | 自动探测 |
| `BODY_FONT` / `ZH_FONT` / `LP_FONT` | 原文/译文/语言点字号 | 11.6 / 10.4 / 8.4 |
| `WAIKAN_MAX_CARDS` | 每页注释卡上限 | 15 |
| `WAIKAN_AVAIL_L` | 左栏可用高度 mm | 271 |

## 硬门禁（不满足就不算完成）

1. 右栏卡片数 = 本页标题卡 + 本页 `<sup>` 数；短语卡不得进右栏。
2. 编号按原文出现顺序递增；卡片列表顺序必须与正文 `[[词|id]]` 出现顺序一致。
3. 注释密度 1:15–1:18（900 词约 55–60 条）。
4. 每页右栏底部 ≤ 左栏底部 +12mm，且不超 283mm。
5. 页底余白 >25mm 需解释或补内容。
6. 原文保真：去掉标记后与原文逐词一致。

## 验收

```bash
python scripts/qa.py --pdf out/x.pdf --html out/run/final.html --out out/qa
```

- `failures=0` 是底线；`warnings` 必须有解释。
- QA 通过 ≠ 版面没问题，**必须逐页看图**。

## 已知取舍

- 左栏以句子为最小分页原子，因此某页可能因下一句装不下而留白；这是「段落不被切碎」的代价。
- 右栏内容多于左栏时，页面会显得右重；可通过调低 `WAIKAN_MAX_CARDS` 或增大字号平衡。

## 版权

本生产线只提供排版能力，不提供内容。使用者必须自行确保拥有原文的使用权，产出物仅限个人学习或已获授权的范围。详见 `references/pitfalls.md` 末节。
