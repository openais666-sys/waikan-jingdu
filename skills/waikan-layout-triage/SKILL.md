---
name: waikan-layout-triage
description: 外刊精读版面诊断 skill：覆盖原 A4 双栏 PDF 流程与离线单 HTML 自学屏幕版，量化定位空白、裁切、对齐、横向溢出、首屏挤压、图表裁切、折叠与长文回找问题，并给出可验证的修复顺序。
---

# 版面诊断（layout triage）

## 何时使用

- PDF 版面异常：“留白太大”“中间一条空白”“译文不见了”“照片没对齐”“页数太多/太少”“负余白”。
- 自学屏幕版走查：360px 手机横向溢出、字号过小、辅助信息默认铺开干扰先读、遮挡自测泄露原文、长文回找迷失、图表被裁切。
- 修改字号、栏宽、媒体比例、折叠交互或分页参数后，需要区分**实测数据**与**主观判断**并做门禁验收。

## 前置说明与当前仓库命令

在仓库根目录执行（Windows PowerShell 需设置 `PYTHONIOENCODING=utf-8`；若 Playwright 未下载自带 Chromium，先设置 `WAIKAN_CHROME` 或传入 `--chrome`）：

```powershell
$env:PYTHONIOENCODING="utf-8"
$env:WAIKAN_CHROME="C:\Program Files\Google\Chrome\Application\chrome.exe"
$env:WAIKAN_CONTENT="content_example"
$env:WAIKAN_MODULES="modules_example"
$env:WAIKAN_CONTENT_DIR="./templates"
$env:WAIKAN_OUT="./out"
$env:WAIKAN_WORKDIR="run_example"

python skills/waikan-jingdu/engine/build_batch.py
python skills/waikan-jingdu/scripts/render.py --html out/run_example/final.html --pdf out/example.pdf
python skills/waikan-jingdu/scripts/qa.py --pdf out/example.pdf --html out/run_example/final.html --out out/qa --dpi 110
```

> 注意：旧文档中的 `.qoder\skills\waikan-jingdu\scripts\qa.py`、`product\verification-layout`、`heights_aN.json` 均已失效；当前空间审计输出为 `out/<workdir>/space_final.json`。无环境变量直接运行 `build_batch.py` 会因模块导入顺序报错（`build_rows.py` 访问 `None.TITLE_CARDS`）。当前仓库 `build_batch.py` 实际不读取 `WAIKAN_MAX_CARDS`（卡片上限硬编码在 `MAXCARDS = 17`）。

屏幕版共用命令契约（仅当 `build_study.py` 已在当前分支提供时执行）：

```powershell
python skills/waikan-jingdu/engine/build_study.py --markdown "<input.md>" --out out/study/index.html
```

所有真实文章、图片与含正文的 HTML/PDF/截图只允许输出到 Git 忽略目录 `out/` 或系统临时目录，禁止写入 Git。

## 一、A4 PDF 量化诊断

先看 `qa.py` 的三项结果：

1. `failures`：页数不一致、非 A4、空文本、正文越界（`gap < -1.0mm`）。
2. `warnings`：余白 `>25mm` 或轻微侵入底部 margin（`-1.0mm <= gap < 0`）。
3. `body gaps mm` 与 `out/<workdir>/space_final.json`：注意 `qa.py` 按 PDF 文本块底部计算，通常比 DOM 容器底部少 2–4mm（内边距/边框差异）。

再用 `pymupdf` 区分双栏页与全宽模块页（避免旧版 `x=320pt` 硬切丢掉全宽末页块或空列报错）：

```python
import pymupdf

d = pymupdf.open("out/example.pdf")
mm = 25.4 / 72
for i, p in enumerate(d, 1):
    w_mm, h_mm = p.rect.width * mm, p.rect.height * mm
    body_top = 10.0 / mm
    body_bottom = p.rect.height - 12.0 / mm
    blocks = [
        b for b in p.get_text("blocks")
        if b[4].strip() and b[1] > body_top and b[3] < body_bottom + 2 / mm
    ]
    wide = [b for b in blocks if b[0] * mm < 105 and b[2] * mm > 125]
    if wide:
        bb = max((b[3] for b in blocks), default=0) * mm
        print(f"p{i} [full-width {w_mm:.1f}x{h_mm:.1f}mm]: body_bottom={bb:.1f}mm gap={285-bb:.1f}mm")
    else:
        L = [b for b in blocks if b[2] * mm <= 116]
        R = [b for b in blocks if b[0] * mm >= 116]
        lb = max((b[3] for b in L), default=0) * mm if L else None
        rb = max((b[3] for b in R), default=0) * mm if R else None
        diff = f"{rb - lb:+.1f}mm" if (lb is not None and rb is not None) else "n/a"
        print(f"p{i} [2-col {w_mm:.1f}x{h_mm:.1f}mm]: L={lb}mm R={rb}mm diff_RL={diff}")
```

## 二、离线屏幕版 / 自学体验走查（360px & 1280px）

用 Playwright 打开单文件 HTML，在 `360×740`（手机）与 `1280×800`（桌面）两个视口，按「打开 → 首读 → 局部理解 → 合上原文回忆 → 长文回找」走查并记录客观指标：

| 维度 | 检查项 | 建议阈值 / 判据 |
|---|---|---|
| 横向溢出 | `scrollWidth - innerWidth` | 两个视口均为 `0px` |
| 首屏正文可见 | 正文第 1 段 `top / innerHeight` | 避免标题/头图/导读占满整屏导致下滑才能看到首句；目标 `≤ 0.45–0.55` |
| 可读字号 | 英文正文、译文、词卡释义/例句 `computed fontSize` | 正文桌面 `16–18px`、手机 `≥16px`；辅助文字避免 `<12px` |
| 触控目标 | 360px 下可见按钮/折叠条/评分按钮高度 | 关键操作建议 `≥40–44px` |
| 媒体与图表比例 | `max(natRatio/renRatio, renRatio/natRatio)` | **图表严禁 `object-fit: cover` 裁切**；要求 `cropRatio ≈ 1.0` |
| 先读无剧透 | 默认首读态可见的译文/注释/拆解数 | 默认收起（`<details>` 或模式切换），提供一键收起/展开 |
| 遮挡自测 | 切换自测态后正文是否**立即**遮挡、单段能否揭开、刷新后状态是否保留 | 避免 `transition` 闪烁泄露原文；检查 `localStorage` 回读 |
| 长文定位回找 | 800–1000 词长文目录/抽屉跳转目标段 | 目标 `rect.top ≥ topbar.bottom`（`scroll-margin-top` 生效）、有高亮与回看返回路径 |
| HTML 卫生 | `<!DOCTYPE` 与 `<html>` 计数、字体就绪 | 单文档仅 1 个 `<html>`；测高前统一等待 `document.fonts.ready` |

Markdown 素材解析自检（无正文打印）：

- 分离顶部 `# 标题`、`> 引用元数据` 与正文间可能存在的短小栏目/引题行（无句末标点、词数极少），避免被误编为 `P1`。
- 拆分尾部 `---` + `## 图片清单`：实测 `相对路径` 与 `绝对路径` 是否存在（优先回退到存在的路径），并根据宽高比或后缀区分头图（横图）与数据图（竖/方图，必须完整显示）。

## 三、根因对照表

| 症状 | 根因 | 处理 |
|---|---|---|
| 页底大块空白（如 60–200mm） | 分页原子过粗，或末页模块内容本身较少 | 按句切分；**不要首要靠增加卡片填白**，优先评估是否合并或允许更自然收束 |
| 左栏短、右栏长，左下方空 | 右栏注释或扩展块撑高 | 动态对齐 `左栏底 + 12mm` 或允许屏幕版按需折叠 |
| 页中纵向空白带 | 左右栏宽 + 中缝过大（曾 15mm） | A4 左 100mm / 右 78mm，中缝 7mm |
| 译文在 PDF 里“消失” | 测量低估行高（未等 `document.fonts.ready`），被 `.page` 裁掉 | 测高前等字体就绪；栏目 `display:flow-root`；核对 `text_blocks` 与渲染图 |
| 照片或图表被裁/右缘不齐 | `<img>` 写死固定高并 `object-fit: cover` | 头图 `width:100%; object-fit:cover`；图表必须 `object-fit:contain; height:auto` |
| 360px 屏幕横向溢出、字如蚂蚁 | 直接用 A4 固定宽（`210mm≈794px`）打开 | 屏幕版独立输出响应式单栏 HTML，加 `<meta name="viewport">` |
| 先读被打断 / 无法自测 | 译文、红上标、词卡、辨析全部默认常开 | 默认进入「先读」纯净模式；辅助按段折叠；自测模式瞬时遮蔽原文 |
| 长文点击目录后段首被顶栏挡住 | 缺少 `scroll-margin-top` | 为段落锚点设置大于顶栏高度的 `scroll-margin-top` 并高亮目标段 |
| 页数比 HTML 多 / 负余白 | 内容溢出 `.page` | 加 safety 缓冲并重测 |
| 段号独占一行 | `.en` 为 block | `.enblock .en{display:inline}` + `.pnum{display:inline}` |

## 四、修复顺序（避免越改越乱）

1. 先确认**学习目标优先级**：先读顺畅与按需辅助 > 自测遮蔽与回找 > 移动端可读性 > A4 页底美观（**不要把“加更多卡片填白”排在前面**）。
2. 区分**实测**（工具输出数值/报错/DOM 状态）与**判断**（体验收益与改版取舍）。
3. 每次只改一个变量（解析/路径 → 媒体比例 → 响应式与字号 → 折叠与自测 → 分页/余白），重跑对应验证命令。
4. 任何 CSS/字号/内容变更后，PDF 必须重跑 `build_batch.py → render.py → qa.py`；屏幕版必须重跑 `360px` 与 `1280px` 两个视口的检查脚本。
5. `qa.py` `failures=0` ≠ 体验好，仍需结合逐页/首屏截图检查与完整一轮自学走查。

## 五、常见误判

- “空白太多”不一定说明卡片不够——对短文或末页模块，硬塞装饰卡反而打断兴趣、拉高认知负荷。
- “中间空白”可能是中缝 + 卡片内边距 + 行尾不齐，先用 `pymupdf` 量栏宽与文本边界。
- “`build_batch.py` 控制台底部数值与 `qa.py` 不一致”是正常误差来源（容器底 vs 文本块底），但差值超过 5mm 时要怀疑裁切或空容器。
- “`relative path` 打不开图”可能是源库导出时相对路径相对上级归档目录而非 `.md` 同级目录，应检查 `绝对路径` 回退或报告缺失清单。
