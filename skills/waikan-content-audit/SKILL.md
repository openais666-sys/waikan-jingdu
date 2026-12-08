---
name: waikan-content-audit
description: 外刊精读的内容审计 skill：核对英文原文保真、译文质量、词汇卡编号与例句完整性、中文标点/撇号、日期与背景推断，产出可复查的审计报告。适用于任意一期改稿后、渲染前的质量门禁。
---

# 内容审计（content audit）

## 何时使用

- `content.py` 改过原文、译文、词卡、例句、段数之后。
- 用户质疑“翻译准不准”“原文有没有被改”“编号对不对”。
- 交付前的内容门禁（可与 `waikan-jingdu` 的流水线串联）。

## 输入与输出

- 输入：`work/content.py`、原文基线 `work/src/whsmith_raw.txt`（或本期新建的 `work/src/<slug>_raw.txt`）。
- 输出：`product/research/translation-audit.md` 更新 + 终端结论；必要时写 `product/verification-content/<date>.json`。

## 必跑检查

### 1. 原文保真（硬门禁）

```powershell
$env:PYTHONIOENCODING="utf-8"
python product\verification-harness\source_fidelity.py
```

要求：段落数一致、英文文本逐段一致（9/9）。**不改原文**；若要修正原文，先记录差异与依据。

### 2. 卡片与编号完整性

```powershell
python work\history\check_variants.py
```

要求：`PASS`；规则是：
- 卡片编号集合 = 1..`VOCAB_COUNT`（61）。
- 正文上标编号唯一且都在范围内。
- 例句总数 = 卡片数（61）。
- 短语卡/标题卡**本来就没有正文上标**，不要按“每卡必有上标”判错。
- 新版卡号类名是 `vnum`（v10 之前是 `cnum`），校验要同时接受。

### 3. 标点与排版字符

```powershell
python work\history\check_apostrophe.py
```

- 中文串里的英文撇号必须用 ASCII `'`；U+2019 在 Noto Sans SC 中为全角，会渲染成 `Smith’ s`。
- 英文正文保留 U+2019（Georgia 正常）。
- 中文引号统一「」/“”；数字与单位之间空格规则一致。

### 4. 译文质量人工审计

按段落逐条检查（已有基线：`product/research/translation-audit.md`，0 severe / 5 medium / 20 minor / 3 待确认）：

| 维度 | 检查点 |
|---|---|
| 忠实 | 数字、单位、主体、时态、因果/转折不丢不反 |
| 术语 | 全文一致（如 travel retail = 旅行零售；write-down = 减记） |
| 语序 | 中文自然，不逐词硬译；长定语拆句 |
| 色彩 | 评价词（ill-judged / mishaps）不中性化、不夸大 |
| 引用 | 引语归属正确，不把作者观点写成事实 |

结论分级：`severe`（必须改）/`medium`（应改）/`minor`（可改）/`confirm`（需人工确认，不得当作已核实）。

### 5. 背景与事实

- 文中推断（如“2025 年出售给 TGJones”）必须与原文一致，不能把推断写成已核实事实。
- 来源日期与期号分开记录（`META.source` 与网页发布日期不要混用）。
- 未核实项统一写进审计报告“待人工确认”区。

## 审计报告模板

```markdown
## <日期> 内容审计
- 原文保真：9/9（source_fidelity）
- 卡片完整性：PASS（61/61，例句 61）
- 撇号检查：PASS
- 译文：severe 0 / medium N / minor N / confirm N
- 主要修改：...
- 待确认：...
- 证据：命令 + 输出摘要 + 文件路径
```

## 红线

- 不编造审计结果；没跑过的检查写“未跑”，不写“通过”。
- 不以“QA failures=0”替代内容正确性；QA 只查版式。
- 改译文/原文必须同步更新 `product/research/translation-audit.md` 与 `ledger.md`。
