# 全链路

```text
原文（你拥有的合法文本）
   │ 写内容模块：译文 / 词卡 / 短语 / 语言点 / 长难句 / SCOUT / PATTERN
   ▼
content_<slug>.py  +  modules_<slug>.py（可选）
   │
   ▼
build_batch.py
   ├─ ① 句子级原子化：每句一个单元，译文再按句切块
   ├─ ② 量全文高度 → DP 求最少页数 → 二分最小单页上限
   ├─ ③ 按页配对右栏卡片（只取本页 <sup>，短语卡排除）
   ├─ ④ 逐页：知识卡 → SCOUT ≤8 → 搭配速记，逐条实测插入
   ├─ ⑤ 末页：长难句 + PATTERN LAB
   └─ ⑥ 写 final.html
   ▼
render.py（Playwright page.pdf）
   ▼
qa.py（A4 / 页数 / 文字可抽取 / 逐页余白 / PNG）
   ▼
人工逐页看图 → 归档
```

## 各步要看什么

| 步骤 | 输出 | 检查 |
|---|---|---|
| 构建 | 控制台每页 `left_bottom` / `right_bottom` | 左右差 ≤12mm；无负值 |
| 构建 | `out/<run>/space_final.json` | 逐页数值留档 |
| 渲染 | PDF 字节数 | 与上一版不同才说明真的重渲了 |
| QA | `pages=` / `failures=` / `body gaps` | failures 必须 0 |
| 目检 | `out/qa/*-pages/page-NN.png` | 第 1 页、含短语页、末页重点看 |

## 参数调优顺序

版面不满意时，按这个顺序调，不要乱试：

1. `WAIKAN_MAX_CARDS`（每页卡片数）——右栏太满就降
2. `BODY_FONT`（正文字号）——左栏太空就升
3. `ZH_FONT` / `LP_FONT`（译文 / 语言点）——跟着正文一起缩放
4. `WAIKAN_AVAIL_L`（左栏可用高度）——一般不用动

## 典型页数

| 词数 | 段数 | 页数 |
|---|---|---|
| 900–1000 | 8–13 | 6–8（含末页模块） |
| 400 左右 | 5 | 2–3 |

页数由「左栏高度」与「卡片数」共同决定，两者哪个先满就按哪个分页。
