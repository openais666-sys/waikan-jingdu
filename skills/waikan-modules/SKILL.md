---
name: waikan-modules
description: 外刊精读的扩展模块 skill：定义并接入「长难句分析」与「侦察兵（重难词分析）」两个模块，包含数据结构、渲染函数、接入位置、验收标准与常见错误。用于后续迭代（v31+）新增模块时照做。
---

# 模块扩展（长难句 / 侦察兵）

## 现有模块脚手架

| 模块 | 数据 | 渲染 | 当前状态 |
|---|---|---|---|
| 长难句分析 | `content.py` 的 `SENTENCES`（`no`/`segs`/`zh`/`points`） | `work/modules.py: long_sentence_rows()`（内部复用 `build_rows.sent_block`） | v30 已按要求从正文删除；重新启用时调用即可 |
| 侦察兵 · 重难词 | `content.py` 的 `SCOUT`（`word/ipa/pos/why/memory/ex_en/ex_zh`） | `work/modules.py: scout_rows()` | 样例 3 条，正式启用前替换为本期词 |

## 接入步骤（以 build_v27.py 为例）

1. 改数据：在 `content.py` 增删 `SCOUT` / `SENTENCES` 条目；每条必须真实、对应本期文章，不套模板。
2. 编译：`python -m py_compile work\content.py work\modules.py work\build_v27.py`。
3. 加 CSS：`LAY["extra_css"] += modules.MODULE_CSS`。
4. 加行：`left_units += [dict(k="row", para=99, html=r) for r in modules.scout_rows()]`（长难句同理）。
   - 放在正文之后=结尾模块；放在某段之后=插页模块，保持“数据不改、只改位置”。
5. 重建 → 渲染 → QA：
   ```powershell
   python work\build_v27.py
   python work\history\render_playwright.py --html work\version_a27.html --pdf "out\...pdf"
   python .qoder\skills\waikan-jingdu\scripts\qa.py --pdf "out\...pdf" --html work\version_a27.html --out product\verification-layout --dpi 110
   ```
6. 验收：页数变化、末页余白、模块是否被拆到两页、PDF 中文字可见。

## 写作规范

### 长难句

- 每期 3 条以内；选真正影响理解的句子（多重从句/省略/倒装），不选生词句。
- 每条：原句（高亮角色色）→ 整句译文 → 角色拆解（主语/谓语/宾语/状语/定语）。
- 角色颜色统一用 `ROLE_COLORS`，图例在模块前保留。

### 侦察兵（重难词）

- 每期 3–5 条；选“看着认识但在此处意思不同”“派生链难”“金融/行业术语”三类。
- 字段：
  - `word/ipa/pos`：词条基本信息。
  - `why`：为什么难（1–2 句，具体到本句语境）。
  - `memory`：记忆点（词根/前缀/搭配，一句话）。
  - `ex_en/ex_zh`：文中原句或贴近语境的例句 + 译文。
- 不写“很重要”“常考”这类空话；不复制词典释义堆砌。

## 版式约定

- 模块为整宽行（`row(..., full=True)`），宽度与正文一致。
- 标题用 `sec_head("侦察兵 · 重难词", "Scout")` / `sec_head("长难句", "Long sentences")`。
- 模块行数与高度会影响分页：新增后必须重新跑构建与 QA；允许模块跨页，但不能把一句拆到两页。
- 若模块导致末页大面积空白，优先压缩条目（3 条内）或把模块并入前一页，不删正文。

## 验收清单

- [ ] `SCOUT` 条数 3–5；每条 7 个字段齐全；英文例句与译文对应。
- [ ] 模块标题、编号、配色与既有版式一致。
- [ ] 模块未被页边界切成半条；末页余白 < 25mm 或有解释。
- [ ] `check_variants` 仍 PASS（新增模块不应改变 61 张卡编号）。
- [ ] `source_fidelity` 仍 9/9。
- [ ] 人工看图确认模块可读、无裁切。

## 常见错误

| 错误 | 后果 | 修正 |
|---|---|---|
| 模块行未用 `full=True` | 落进左栏窄列，行高爆炸 | 用整宽行 |
| 新增卡后未重测 | 编号/上标错位 | 重跑 `check_variants` 与构建 |
| 模块放在正文中却改动了原文顺序 | 阅读断裂 | 只调整模块位置，不改原文 |
| 把词典释义整段粘贴 | 与“精读”定位不符 | 只写本句语境下的难点 |
