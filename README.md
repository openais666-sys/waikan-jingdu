# 外刊精读：离线自学 HTML 与可打印 PDF 生产线

同一份英文原文有两种出口：

- **离线自学 HTML**（屏幕版）：把本地 Markdown 直接排成单个可离线打开的 HTML，先读原文，辅助、自测、次日回顾按需展开。只依赖 Python 标准库，不需要浏览器自动化，也不改原 PDF 流程。
- **可打印 A4 双语 PDF**（打印版）：左栏原文连续流 + 右栏同页注释，段末译文与语言点，末页长难句拆解与可复用句式。不是翻译工具，是**排版引擎**，解决「译文、注释、原文三者怎么在同一页上对齐」这个具体问题。

## 怎么选：离线 HTML 还是打印 PDF

| 你的场景 | 选择 | 输入 | 依赖 | 产出 |
|---|---|---|---|---|
| 个人日常自学：通勤/午休先读原文，卡住再看辅助，做遮盖自测，次日快速回顾 | **离线 HTML**（`engine/build_study.py`） | 本地 Markdown（UTF-8；`# 标题`、`>` 元数据、空行分段、尾部图片清单） | 仅 Python 3.10+ 标准库；**无浏览器自动化**（不需要 Playwright/Chrome），无网络 | 单个可离线打开的 HTML；不生成译文、词义或文章结论 |
| 打印、纸质精读：要双语对照、同页词卡、段末译文与语言点、长难句拆解 | **打印 PDF**（`engine/build_batch.py`） | 内容模块 `content_<slug>.py`（人工/模型整理译文、词卡、语言点等） | `playwright`、`lxml`、`pymupdf`、`pillow` + Chrome/Chromium（或 Playwright 自带 Chromium） | A4 双语 PDF，需通过 QA 门禁并逐页看图 |

两者可以并存：先用离线 HTML 把原文读懂、标出难点，需要纸质精读时再做 PDF。屏幕版是新增入口，不改动既有 PDF 参数、构建/渲染/QA 流程与硬门禁。

## 屏幕版长什么样

打开 HTML 即是原文：左侧段落编号可定位，顶部按需打开「目录 / 辅助 / 自测 / 回顾」。辅助只给结构化提问与长句定位，自测只做遮盖与复述核对，回顾按你的标记与笔记走清单；标记、笔记、自测记录、回顾勾选保存在本机浏览器 `localStorage`。

## 快速开始（屏幕版：本地 Markdown → 离线 HTML）

在仓库根目录用 Windows PowerShell 执行。路径含空格、中文或破折号时保留引号：

```powershell
$md  = "D:\path\to\article.md"
$out = "out\study\article.html"
python skills/waikan-jingdu/engine/build_study.py --markdown $md --out $out
Start-Process (Resolve-Path $out)   # 用默认浏览器打开；也可以直接双击 HTML
```

共用命令契约（macOS/Linux 同）：

```bash
python skills/waikan-jingdu/engine/build_study.py --markdown <input.md> --out <output.html>
```

- 只读本地 Markdown，不改写输入；`--out` 与 `--markdown` 指向同一文件时会拒绝执行。
- 输出是**单个 HTML 文件**，样式和交互内联，无外链、无图片资源请求，断网也能打开。
- 只依赖 Python 3.10+ 标准库；**不调用浏览器自动化**（无 Playwright/Selenium），不需要联网或安装浏览器驱动。
- 支持的 Markdown 约定：首行 `# 标题`；可选连续的 `>` 元数据行；可选一行 `栏目 | 导语`；空行分段正文；文末 `---` + `## 图片清单` 整段忽略。图片清单、本地相对/绝对路径和图片 Markdown 不会进入正文，也不会出现在生成的 HTML 里；元数据单独放在「文献信息（与正文分离）」折叠区。
- 真实文章生成的 HTML 含正文，只放在 `.gitignore` 已忽略的 `out/`（或系统临时目录），不要提交进 Git。

### 一轮简短自学操作

1. 打开 HTML **先读原文**：用左侧段号定位；键盘 `[` / `]` 上下段，`c` 打开目录。
2. 读不懂时按 `a` 打开**辅助**：按提示问自己段落作用、主干、生词，查看 `> 28 词` 的长句定位；把难点段落**标记待回顾**。
3. 按 `t` 打开**自测**：选段生成遮盖词，先合上原文复述要点并写下来，再「显示原文」核对，点「完成本段自测」。
4. 第二天按 `r` 打开**回顾**：按 4 步清单（约 8 分钟）勾选，跳到昨日标记的段落复读；`Esc` 关闭面板。

屏幕版不生成译文、词义或文章结论；它只提供结构化提示、机械定位、遮盖自测与本地记录。

## 快速开始（打印版：原有 PDF 生产线）

Windows PowerShell 示例：

```powershell
pip install playwright lxml pymupdf pillow
python -m playwright install chromium    # 没有本地 Chrome 时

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

macOS/Linux 把 `$env:NAME = "value"` 换成 `export NAME=value` 即可。

- 原有 PDF 参数保留：`render.py --html <run>/final.html --pdf <out.pdf> [--chrome <path>]`，`qa.py --pdf <pdf> --html <html> --out <dir> [--dpi N]`。
- 原有门禁保留：`qa.py` 必须 `failures=0`，`warnings` 需解释，并且**逐页看图**；完整硬门禁见 `skills/waikan-jingdu/SKILL.md`。
- `templates/content_example.py` 是一篇虚构的示例文章，连同 `templates/modules_example.py` 复制改名即可换成你自己的内容模块。

## 验收与测试

Windows PowerShell 示例：

```powershell
# 默认验收：只用 tests/fixtures/ 的自编文本，不依赖私有素材或网络
python -m unittest discover -s tests -v

# 独立工作树尚无新入口时：只读指定另一工作树的引擎脚本
$env:WAIKAN_STUDY_ENGINE = "..\wj-engine\skills\waikan-jingdu\engine\build_study.py"

# 真实样本验收：只读本地目录，产物只写入系统临时目录
$env:WAIKAN_REAL_STUDY_DIR = "D:\path\to\Finance & economics"
# 也可分别指定：$env:WAIKAN_REAL_STUDY_SHORT / $env:WAIKAN_REAL_STUDY_LONG
```

- 屏幕版测试覆盖：短文/长文命令、Unicode 与空格路径、图片清单及本地路径不渗入正文、正文逐字保真、HTML 与脚本转义、单文件离线约束、拒绝覆盖输入文件。
- 真实样本测试只在设置上述环境变量时运行（目录内自动识别 `3634_*.md` 与 `3638_*.md`），默认跳过；报告只输出标题/编号、段落与词数等计数和结论。
- PDF 回归测试用虚构示例跑 `build_batch.py → render.py → qa.py`，校验 PDF 产出与 `failures=0`；缺 PDF 依赖或 Chrome 时自动跳过（可设 `WAIKAN_SKIP_PDF=1` 显式跳过）。
- 虚构示例的参考基线（`templates/content_example.py`，实测 3 页）：`failures=0`、`warnings=3`（三页余白告警）；具体页数与警告随环境/内容模块变化，以当次 `out/qa/qa-report.json` 为准。

## 它长什么样（打印 PDF）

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

## 技能市场包

`dist/waikan-jingdu.zip` 是可直接上传的 WorkBuddy 技能包，已通过官方 `package_skill.py` 校验。

包内结构遵循标准规范：`SKILL.md`（含 `agent_created: true`）+ `scripts/`（引擎与工具）+ `references/`（按需加载的文档）+ `assets/`（示例内容模块）。

解压后可用：

```powershell
$env:WAIKAN_CONTENT     = "content_example"
$env:WAIKAN_MODULES     = "modules_example"
$env:WAIKAN_CONTENT_DIR = "<skill-dir>\assets"
python scripts/build_batch.py
```

> 屏幕版离线 HTML 入口 `skills/waikan-jingdu/engine/build_study.py` 随本仓库提供；发版技能包是否同步该入口以其 contents 为准。

## 仓库结构

```
skills/
├─ waikan-jingdu/            # 主技能：屏幕版离线 HTML + PDF 生产线
│  ├─ SKILL.md
│  ├─ engine/                # build_study.py（离线 HTML）+ 分页引擎 + 版式库
│  ├─ scripts/               # 渲染 / QA / 测高
│  └─ references/            # 数据结构、版式规则、踩坑
├─ waikan-content-audit/     # 内容审计：保真、编号、标点
├─ waikan-layout-triage/     # 版面诊断：空白/裁切/对齐的根因对照
└─ waikan-modules/           # 扩展模块：长难句、侦察兵
tests/
├─ fixtures/                 # 自编虚构 Markdown 样本
├─ test_study_html.py        # 离线 HTML 入口验收
├─ test_pdf_pipeline.py      # 虚构示例 PDF 构建/渲染/QA 回归
└─ test_docs_contract.py     # 文档命令、路径与默认值与源码一致性
templates/                   # 可直接复制的内容模块示例
examples/screenshots/        # 截图
```

新增能力直接放进 `skills/<name>/`，互不干扰；公开测试只使用自编文本。

## 环境

- 屏幕版离线 HTML：Python 3.10+，标准库即可；不需要 Playwright/Chrome，不需要网络。
- 打印 PDF：Python 3.10+，`playwright`、`lxml`、`pymupdf`、`pillow`，以及 Chrome（或 Playwright 自带 Chromium）。

## 版权

本项目只提供**排版能力**，不提供任何文章内容。示例文章与测试 fixture 均为自编虚构文本。

使用者必须自行确保对原文拥有使用权；产出物仅限个人学习或已获授权的范围。请勿用本工具批量复制、传播受版权保护的内容。

## License

代码 MIT；文档 CC BY-NC 4.0。
