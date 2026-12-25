---
name: waikan-jingdu
agent_created: true
version: 1.1.0
display_name: 外刊精读 PDF 与离线自学页
display_name_en: Close-Reading PDF & Offline Study Page
description_zh: 把英文外刊长文排成可打印的 A4 双语精读 PDF（左栏原文连续流、右栏同页词汇注释、段末译文与语言点、末页长难句拆解与可复用句式；含内容建模、DP 均衡分页、Playwright 渲染与逐页 QA 验收），或直接把本地 Markdown 生成单个离线自学 HTML（先读原文、按需辅助、自测与次日回顾；仅标准库、无浏览器自动化依赖）。
description_en: Turn an English long-form article into a printable A4 bilingual close-reading PDF with a continuous source-text column, same-page vocabulary notes, per-paragraph translation, sentence deconstruction and reusable writing patterns, or build a single offline self-study HTML page straight from local Markdown for first-read, on-demand hints, cloze self-testing and next-day review with only the Python standard library.
description: 把英文外刊长文做成可打印的 A4 双语精读 PDF，或把本地 Markdown 直接生成单个可离线打开的自学 HTML。PDF 含原文连续流、同页注释、段末译文与语言点、长难句拆解与可复用句式，覆盖内容建模、逐页实测分页、Playwright 渲染与 QA 验收；屏幕版支持先读原文、按需辅助、遮盖自测与次日回顾，仅用 Python 标准库、无浏览器自动化依赖。当用户要把外刊/英文长文做成可打印双语精读 PDF、修版式空白/裁切/注释错页，或想用本地 Markdown 做省时的个人自学页时使用。
---

# 外刊精读：离线自学 HTML 与 PDF 生产线

## 何时用

- **离线 HTML（屏幕自学）**：想在电脑/平板上用更短时间读一篇英文文章，先读原文、卡住再按需辅助、做自测、次日回顾；手头是本地 Markdown，不想先做译文/词卡，也不想装浏览器自动化。→ 用**屏幕版离线 HTML**（`engine/build_study.py`）。
- **打印 PDF（纸质精读）**：要可打印的双语精读 PDF（同页词卡、段末译文、语言点、长难句），或已有 PDF 要修版面：页底空白、文字被裁、注释与原文不同页、编号乱序。→ 用**打印版 PDF 生产线**（`engine/build_batch.py` → `scripts/render.py` → `scripts/qa.py`）。
- 两者可并存：同一篇先用离线 HTML 自学，需要纸质精读时再做 PDF。

不适用：只想要译文或笔记（用普通对话即可）、没有原文授权、需要复杂 Markdown 渲染（表格/公式/脚注）的场景。

## 两种交付物怎么选

| 维度 | 屏幕版：离线自学 HTML | 打印版：A4 双语 PDF |
|---|---|---|
| 目标 | 个人自学省时：先读、按需辅助、自测、次日回顾 | 打印/精读：双语对照、同页注释、长难句与句式 |
| 输入 | 本地 Markdown（UTF-8；标题/元数据/空行分段/图片清单） | 内容模块 `content_<slug>.py`（人工/模型整理译文、词卡、语言点等） |
| 生成方式 | `python skills/waikan-jingdu/engine/build_study.py --markdown <input.md> --out <output.html>` | `build_batch.py` → `render.py` → `qa.py` |
| 依赖 | 仅 Python 3.10+ 标准库；**无浏览器自动化**、无网络、无 Playwright/Chrome | `playwright`、`lxml`、`pymupdf`、`pillow` + Chrome/Chromium（或 Playwright 自带 Chromium） |
| 产出 | 单个可离线打开的 HTML；不内嵌译文/词义/结论 | A4 PDF，过 QA 门禁并逐页看图 |
| 不改变 | 原有 PDF 参数、流程与门禁 | 屏幕版入口 |

## 交付物

### 屏幕版：单个离线自学 HTML

| 位置 | 内容 |
|---|---|
| 顶栏 | 编号/声明词数/段数、标题；按钮「目录 / 辅助 / 自测 / 回顾」 |
| 标题区 | `h1` 标题、可选栏目导语、折叠的「文献信息（与正文分离）」元数据 |
| 正文 | 打开即原文；每段左侧可点段号定位，段内保留换行与 Unicode 标点 |
| 目录面板 | 段号网格，标出待回顾段落，可跳转 |
| 辅助面板 | 4 条结构化自问、超过 28 词的长句机械定位、标记/取消标记待回顾；不生成译文/词义/结论 |
| 自测面板 | 选段生成遮盖词（最多 5 个长实词），可写复述要点、显示原文/重新遮盖、记录已完成自测 |
| 回顾面板 | 约 8 分钟的 4 步次日回顾清单、跳到首个标记段落、清空今日勾选 |
| 记录 | 标记、自测、笔记、回顾勾选保存在本机浏览器 `localStorage`；`file://` 禁用存储时退化为内存态 |

### 打印版：A4 双语 PDF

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
├─ engine/build_study.py      # 屏幕版：本地 Markdown → 单个离线自学 HTML（仅标准库）
├─ engine/build_rows.py       # 版式库：LAYOUTS、CSS、卡片渲染
├─ engine/build_batch.py      # 分页引擎：DP 均衡分页 + 右栏配对 + 填充 + 渲染
├─ scripts/measure.py         # 独立测高
├─ scripts/render.py          # HTML → PDF
├─ scripts/qa.py              # A4/页数/余白/逐页 PNG
└─ references/
   ├─ pipeline.md             # PDF 全链路与参数
   ├─ layout-rules.md         # 版式不变量（改版必读）
   ├─ content-schema.md       # 内容数据结构
   └─ pitfalls.md             # 踩坑清单
tests/                        # 独立验收（自编 fixture；真实样本可选）
├─ fixtures/                  # 自编虚构 Markdown 样本
├─ test_study_html.py         # 屏幕版入口与契约验收
├─ test_pdf_pipeline.py       # 虚构示例 PDF 构建/渲染/QA 回归
└─ test_docs_contract.py      # 文档命令、路径与默认值和源码一致
```

## 屏幕版：本地 Markdown → 离线 HTML

共用命令契约：

```bash
python skills/waikan-jingdu/engine/build_study.py --markdown <input.md> --out <output.html>
```

Windows PowerShell（路径含空格/中文/破折号时保留引号）：

```powershell
$md  = "D:\path\to\article.md"
$out = "out\study\article.html"
python skills/waikan-jingdu/engine/build_study.py --markdown $md --out $out
Start-Process (Resolve-Path $out)   # 用默认浏览器打开；也可直接双击 HTML
```

约定与可验证契约：

- 只需要 Python 3.10+ 标准库；**不调用浏览器自动化**（无 Playwright/Selenium/WebDriver），不需要 Chrome，也不访问网络。
- 输出是**单个可离线打开的 HTML**：样式与脚本内联，无外部链接/图片请求（CSP `default-src 'none'`），断网可用。
- 输入为本地 Markdown：首行 `# 标题`；可选连续 `>` 元数据行；可选一行 `栏目 | 导语`；空行分段正文；正文内的 HTML 标签、`&`、脚本串按文本转义，不执行。
- 文末 `---` + `## 图片清单`（或独立 `## 图片清单` 标题）整段忽略：图片清单、本地相对/绝对路径、图片 Markdown 不进入正文，也不出现在 HTML 中；元数据放进折叠区，与正文分离。
- 只读输入、不改写 `--markdown`；当 `--out` 与 `--markdown` 指向同一文件（含相对路径、大小写、链接别名）时拒绝执行；输出父目录不存在时自动创建；`--out` 为目录时报错。
- 真实文章产物含正文，只写入 `.gitignore` 忽略的 `out/` 或系统临时目录，不提交进 Git。
- 交互只描述可验证的共用契约：面板默认折叠；`[`/`]` 上下段、`c` 目录、`a` 辅助、`t` 自测、`r` 回顾、`Esc` 关闭；状态按文章保存在本机 `localStorage`（`file://` 下不可用时退化为内存态）。

### 一轮简短自学操作

1. **先读原文**：打开 HTML 后直接读正文，左侧段号定位；`[` / `]` 切换段落。
2. **按需辅助**：卡住时按 `a`：按 4 条自问拆段、看 `> 28 词` 长句定位，把难点段落「标记待回顾」；辅助不直接给译文或答案。
3. **自测**：按 `t` 选段生成遮盖词，合上原文写复述要点 → 「显示原文」核对 → 「完成本段自测」。
4. **次日回顾**：第二天按 `r`，按 4 步清单（约 8 分钟）勾选，跳到昨日标记的段落复读；`Esc` 关闭面板。

## 打印版：PDF 工作流

1. **写内容模块** `content_<slug>.py`：`META / TITLE_CARDS / PARAS / LEFT_NOTES / SENTENCES / SCOUT / REUSE`，字段见 `references/content-schema.md`，可照抄 `templates/content_example.py`（虚构示例）。
2. **（可选）模块数据** `modules_<slug>.py`：`KEYBOXES / KEYBOX_PAGES / MINDMAP_ROOT / MINDMAP_ITEMS`，可照抄 `templates/modules_example.py`。
3. **构建**：引擎自己分页并写出 `final.html`，控制台打印每页左/右栏底部位置。
4. **渲染**：`scripts/render.py --html <run>/final.html --pdf out/x.pdf`。
5. **QA**：`scripts/qa.py`，看 failures / warnings / body gaps，并逐页看图。
6. **归档**：PDF + 内容模块 + 元数据。

Windows PowerShell（在仓库根目录执行）：

```powershell
$env:WAIKAN_CONTENT     = "content_example"
$env:WAIKAN_MODULES     = "modules_example"
$env:WAIKAN_CONTENT_DIR = (Resolve-Path "templates").Path
$env:WAIKAN_OUT         = (Join-Path (Get-Location) "out")
$env:WAIKAN_WORKDIR     = "run_example"
# 如需手动指定浏览器：$env:WAIKAN_CHROME = "C:\Program Files\Google\Chrome\Application\chrome.exe"

python skills/waikan-jingdu/engine/build_batch.py
python skills/waikan-jingdu/scripts/render.py --html out/run_example/final.html --pdf out/example.pdf
python skills/waikan-jingdu/scripts/qa.py --pdf out/example.pdf --html out/run_example/final.html --out out/qa
```

macOS/Linux 将 `$env:NAME = "value"` 换成 `export NAME=value`。如果省略 `WAIKAN_OUT`，构建输出会落在默认的 `skills/waikan-jingdu/out/`，此时后续 `--html` 也要指向该路径。

## 环境变量（PDF 引擎，与源码一致）

| 变量 | 作用 | 默认 |
|---|---|---|
| `WAIKAN_CONTENT` | 内容模块名 | `content_graduate`（仓库示例用 `content_example`，必须显式设置） |
| `WAIKAN_MODULES` | 模块数据模块名 | 空 |
| `WAIKAN_CONTENT_DIR` | 内容模块所在目录 | 空（仅引擎同级 `engine/`） |
| `WAIKAN_OUT` | 输出根目录 | `skills/waikan-jingdu/out`（引擎上级 `out/`） |
| `WAIKAN_WORKDIR` | 本次构建子目录 | `run` |
| `WAIKAN_CHROME` | Chrome/Chromium 可执行文件 | 自动探测（常见路径 → Playwright Chromium） |
| `BODY_FONT` | 原文正文字号 pt | `9.25` |
| `ZH_FONT` | 译文正文字号 pt | `8.9` |
| `LP_FONT` | 语言点字号 pt | `7.25` |
| `WAIKAN_AVAIL_L` | 左栏可用高度 mm | `271.0` |

- `build_batch.py` 通过固定的 `MAXCARDS = 17` 限制候选页正文的数字上标数量。`WAIKAN_MAX_CARDS` 环境变量未接入引擎。右栏偏重时，可按 [参数调优顺序](references/pipeline.md#参数调优顺序) 调整词卡数量并重新验收。
- `render.py` 参数：`--html <html> --pdf <pdf> [--chrome <path>]`；`qa.py` 参数：`--pdf <pdf> --html <html> --out <dir> [--dpi N]`；`measure.py` 参数：`--html <html> --output <json> [--compare <json>] [--chrome <path>]`。

## 硬门禁（PDF，不满足就不算完成）

1. 右栏卡片数 = 本页标题卡 + 本页 `<sup>` 数；短语卡不得进右栏。
2. 编号按原文出现顺序递增；卡片列表顺序必须与正文 `[[词|id]]` 出现顺序一致。
3. 注释密度 1:15–1:18（900 词约 55–60 条）。
4. 每页右栏底部 ≤ 左栏底部 +12mm，且不超 283mm。
5. 用最终 PDF 与同次构建的 `final.html` 跑 QA。双栏页逐页查左栏、右栏余白及栏底差。单栏余白 >25mm 或栏底差 >12mm 时，回看该页右下和左下，修正影响阅读的留白并复测。独立长难句页按整页检查。
6. 原文保真：去掉标记后与原文逐词一致。

## 验收

### 自动化测试（可独立运行）

Windows PowerShell 示例：

```powershell
python -m unittest discover -s tests -v
```

- 默认只用 `tests/fixtures/` 的自编虚构 Markdown 与 `templates/` 的虚构示例，**不需要私有素材、网络或真实文章**。
- 独立工作树尚无 `build_study.py` 时，用 `WAIKAN_STUDY_ENGINE` 指向另一工作树的引擎脚本只读验证：

```powershell
$env:WAIKAN_STUDY_ENGINE = "..\wj-engine\skills\waikan-jingdu\engine\build_study.py"
```

- 屏幕版测试覆盖：共用命令契约（短文/长文）、Unicode 与空格路径、图片清单及本地路径不渗入正文、正文逐字保真（含 Unicode 标点）、HTML/脚本转义、单文件离线约束、拒绝覆盖输入。
- 真实样本测试只在显式设置本地环境变量时运行，只读本地素材，产物只写系统临时目录，默认跳过：

```powershell
$env:WAIKAN_REAL_STUDY_DIR = "D:\path\to\Finance & economics"   # 自动识别 3634_*.md 与 3638_*.md
# 或分别指定：$env:WAIKAN_REAL_STUDY_SHORT / $env:WAIKAN_REAL_STUDY_LONG
```

- PDF 回归测试用虚构示例跑 `build_batch.py → render.py → qa.py`，校验 PDF 产出与 `failures=0`；缺 PDF 依赖或 Chrome 时自动跳过，可用 `WAIKAN_SKIP_PDF=1` 显式跳过，`WAIKAN_CHROME` 指定浏览器。
- 测试只提交自编文本；真实文章正文、图片和含正文产物只留在 `out/` 或系统临时目录。

### 屏幕版手动验收

1. 对本地 Markdown 执行共用命令，退出码为 0，产出单个 HTML；断网/关闭网络后双击仍可打开。
2. 对照源文件：段数与正文逐字一致（含 `—`、`’`、`“”`、`£`、`€` 等），标题与元数据在折叠区，图片清单与本地路径全文检索不到。
3. 交互走查：打开先见原文；辅助可定位/标记；自测可遮盖/显示/记录；回顾清单可勾选、可跳转到标记段；刷新后本机记录仍在（存储不可用时退化为内存态）。
4. 安全：标题/元数据/正文中的 `<script>`、`<img>`、`&` 均以文本显示，页面只有一个内联脚本且无外链。

### PDF 人工验收

```powershell
python skills/waikan-jingdu/scripts/qa.py --pdf out/x.pdf --html out/run/final.html --out out/qa
```

- `failures=0` 是底线。逐页查看 `qa-report.json` 的 `columns` 和 PNG，确认两栏底部、同页词卡、原图图例与长难句上色正常。虚构示例的参考页数为 3 页，告警以当次报告为准。
- `body_gap_mm` 取整页最低文本块。一栏填得满时，另一栏的留白要用 `columns.left_gap_mm`、`columns.right_gap_mm` 和 `columns.right_shorter_by_mm` 单独判断。用户指定的问题页须重测并汇报前后数值。

## 已知取舍

- PDF：左栏以句子为最小分页原子，因此某页可能因下一句装不下而留白；这是「段落不被切碎」的代价。右栏内容多于左栏时页面会显得右重，可通过调低 `BODY_FONT` 等字号或调整内容量平衡。
- 屏幕版：不生成译文、词义或文章结论，只给结构化提示、机械定位、遮盖自测与本地记录；想要直接答案/译文的人不适用。
- 屏幕版只支持上述简单 Markdown 结构：正文按空行分段、按文本转义显示，不渲染表格/公式/脚注，不嵌入图片（`img-src 'none'`）。
- 屏幕版记录只存在本机浏览器 `localStorage`；部分 `file://` 环境禁用存储时退化为内存态（刷新后丢失），不提供导出或跨设备同步。
- 屏幕版是连续滚动的单文件页面，不追求纸质双栏版式；长文以滚动与段号定位为主。

## 版权

本生产线只提供排版/自学界面的制作能力，不提供内容。示例文章与测试 fixture 均为自编虚构文本。使用者必须自行确保拥有原文的使用权，产出物仅限个人学习或已获授权的范围。详见 `references/pitfalls.md` 末节。
