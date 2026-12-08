# 内容数据结构

一个内容模块就是一个 Python 文件，导出下面这些名字。完整可跑的例子见 `templates/content_example.py`。

## META

```python
META = {
    "kicker": "ENGLISH",
    "brand": "外刊精读",
    "title_en": "...", "title_zh": "...",
    "subtitle_en": "...", "subtitle_zh": "...",     # 栏目 | 副题
    "standfirst_en": "...", "standfirst_zh": "...", # 导语
    "source": "The Economist · 2026.12.05 · Europe",
    "intro": "右栏导读，一段话讲清全文看点",
    "word_count": 960,
    "histbox": "背景速览，2–4 句，补足原文默认读者已知的信息",
}
```

## TITLE_CARDS

标题区词汇，排在第 1 页右栏导读下方，**不编号**。

```python
dict(id="t1", word="famine", ipa="/ˈfæmɪn/", pos="n.", no_num=True,
     mean="饥荒（比 hunger 严重得多）", syn="mass starvation",
     col="famine could strike", ex_en="...", ex_zh="...")
```

## PARAS

```python
dict(n=1,                    # 段号，从 1 开始，必须连续
     en="原文，带标记（见下）",
     zh="整段译文",
     cards=[...])
```

## 卡片字段

| 字段 | 必填 | 说明 |
|---|---|---|
| `id` | ✅ | 全文唯一，建议 `p<段号>_<词>` |
| `word` | ✅ | 词条原形或短语 |
| `ipa` | | 音标，没有就空串 |
| `pos` | ✅ | `n.` `v.` `adj.` `adv.` `phr.` 等；`phr.` 会进左栏短语块 |
| `mean` | ✅ | 语境义，写清「不是……而是……」最有用 |
| `syn` | | 近义 |
| `col` | | 搭配 |
| `ex_en` / `ex_zh` | ✅ | 例句与译文，取自原文最好 |
| `no_num` | | 仅标题卡用 |

## 正文标记

```text
[[word|cardId]]   → 红色加粗 + 上标编号
((phrase))        → 加粗下划线短语；该短语有卡时自动编号
```

规则：

- `[[...]]` 里的显示文本可以是被标记词的各种形态（`resigned` 对应卡 `resign`）。
- **卡片列表顺序必须与标记在正文中出现的顺序一致**，否则右栏编号会倒序。
- 短语卡必须能匹配到某个 `((...))`；形态不同时用 `LOC_ECON` 映射：

```python
LOC_ECON = {"p7_wreak": "wreaked havoc"}   # 卡 word 是 wreak havoc，正文是 wreaked havoc
```

- 被括号包住的短语（如 `(heading for 2.8%)`）不能用 `((...))`，改用普通词卡 `[[...]]`。

## LEFT_NOTES

```python
LEFT_NOTES = {1: "该段语言点，一两句，讲语法或用法，不要复述译文", ...}
```

## SENTENCES（末页长难句）

```python
dict(no=1, para=2,
     src="原句逐字",
     segs=[("主语", "..."), ("谓语", "..."), ("状语", "...")],
     zh="译文",
     points=[("主语", "为什么这样切"), ("谓语", "..."), ("状语", "...")])
```

成分名会被映射到配色：`主语→S`、`谓语→V`、`宾语→O`、`状语→ADV`、`定语→ATT`、`插入→PAREN`、`补语/表语→C`。

## SCOUT（页末辨析）

```python
SCOUT = [("taking office", "上任，就职", "不是「占用办公室」；take office 指正式履职。"), ...]
```

只写「易踩坑 / 反常识 / 熟词僻义 / 语法指代陷阱」，**不得与词汇卡重复**，不得复述释义。

## REUSE（PATTERN LAB）

```python
dict(n="01", pat="句式骨架（用 A/B/C 占位）",
     use="什么场合用",
     src="原句",
     ex=[("仿写英文", "中文"), ("仿写英文", "中文")],
     warn="易错点",
     prac="练习题")
```

## 模块数据（可选，独立文件）

```python
KEYBOXES = {"key": "<div class='keybox'>...</div>"}
KEYBOX_PAGES = {1: "key", 4: ["key_a", "key_b"]}   # 段号 → 卡；值可以是列表
MINDMAP_ROOT = "四字主题"
MINDMAP_ITEMS = [{"title": "01 现象 ｜ 第1–3段", "zh": "中文一行", "en": "English one line"}, ...]
```

`MINDMAP_ITEMS` 最多 4 条；中英文各占一行，过长会被省略号截断。
