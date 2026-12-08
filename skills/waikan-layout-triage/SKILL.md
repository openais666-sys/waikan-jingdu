---
name: waikan-layout-triage
description: 外刊精读版面诊断 skill：定位页底空白、页中纵向空白带、译文被裁、照片不对齐、页数异常、负余白等问题的根因，并给出可验证的修复顺序。适用于交付前的版式门禁与用户投诉复现。
---

# 版面诊断（layout triage）

## 何时使用

- 用户说“留白太大”“中间一条空白”“译文不见了”“照片没对齐”“页数太多/太少”。
- 改了字号、栏宽、照片、模块后版面异常。
- 需要判断是内容问题、测量问题还是渲染问题。

## 先量化，再改

```powershell
$env:PYTHONIOENCODING="utf-8"
python .qoder\skills\waikan-jingdu\scripts\qa.py --pdf "<pdf>" --html "<html>" --out product\verification-layout --dpi 110
```

看三项：

1. `failures`：页数不一致、A4 异常、空文本、正文越界。
2. `warnings`：余白 >25mm 的页。
3. `body gaps` 数组：每页正文底部到页边的距离（mm）。

再用 pymupdf 量化具体列：

```python
import pymupdf
d = pymupdf.open(pdf)
mm = 25.4 / 72
p = d[0]
L = [b for b in p.get_text("blocks") if b[2] < 320]   # 左栏
R = [b for b in p.get_text("blocks") if b[0] > 320]   # 右栏
print("page", p.rect.height * mm)
print("left bottom", max(b[3] for b in L) * mm)
print("right bottom", max(b[3] for b in R) * mm)
```

## 根因对照表

| 症状 | 根因 | 处理 |
|---|---|---|
| 页底大块空白（如 60–200mm） | 段落原子行放不下下一段；或 DP 偏好少页 | 允许段落跨页/按句切；调 `page_penalty`/`spread_cap`；或加模块内容 |
| 左栏短、右栏长，左下方空 | 同一行行高由右栏注释决定 | 注释左移/后挂；或允许左右栏独立分页（v27+） |
| 页中纵向空白带 | 左右栏宽 + 中缝过大（曾 15mm） | 左 100mm/右 78mm，中缝 7mm |
| 译文在 PDF 里“消失” | 测量低估行高，内容被 `.page` 裁掉（文字层还在） | 栏目 `display:flow-root`；测 `.colL/.colR` 高度；抽查文字可见性 |
| 照片右缘不齐 | `<img>` 未设宽度 | `.photo{width:100%;display:block;object-fit:cover}` |
| 段号单独占行 | `.en` 为 block | `.enblock .en{display:inline}` + `.pnum{display:inline}` |
| 页数比 HTML 多 | 内容溢出 `.page`（负余白/贴边） | 加 safety；减小 `CAP`；重测 |
| 负余白（-0.x ~ -2mm） | 正文进入底部 margin | `CAP -= safety`；重排 |
| 末页只有一行/一小块 | 尾部长难句/背景知识粒度太大 | 拆小行；或并入前一页；或压缩字号 |

## 修复顺序（避免越改越乱）

1. 先确认**用户约束优先级**：结构（是否允许跨页/分块）> 空白 > 注释同页 > 字号。
2. 只改一个变量：栏宽 → 中缝 → 照片 → 模块顺序，每次重跑 measure/build/render/qa。
3. 任何字号/CSS/内容变化都必须重新测高（`heights_aN.json` 与布局绑定）。
4. 不要用“视觉上大概齐”代替 mm 数据；改完必须回看 pymupdf 的列底部数值与 QA 数组。

## 验证

- `failures=0` 且负余白 > -1mm。
- 每页左/右栏至少一列接近页底（差距 <25mm），或能解释。
- 照片右缘、正文右缘、标题块右缘对齐。
- 逐页看 PNG（`product/verification-layout/<stem>-pages/`），重点第 1 页、跨页段、末页。

## 常见误判

- “中间空白”可能不是图片，而是中缝 + 行尾不齐；先量栏宽。
- “分块”可能只是左右栏独立分页导致的视觉断裂；确认用户是否接受“注释与原文不同页”。
- “空白”有时是右栏注释过多把左栏行高撑高，并非分页器缺陷。
