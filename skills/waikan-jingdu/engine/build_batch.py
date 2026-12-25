# -*- coding: utf-8 -*-
"""Build & spatially optimize 'Is AI to blame for the graduate recession?' (3638).

Follows golden-pope-v50 + RETRO-2026-11-29 + SKILL.md invariants:
- Left 100mm (continuous flow + inline red pnums + phrase blocks + zh/lp blocks)
- Right 78mm (strict same-page paired word cards, no phrase duplication, unnumbered title cards on p1)
- Per-page Playwright spatial audit -> dynamic right-column balancing -> flow SCOUT on pages with >=18mm space
- Conditional Tree Mind Map on last body page ONLY if residual space >= 100mm
- Final page: Long Sentences (7-color roles) + Pattern Lab (>=7pt), checked <= 274mm bottom
"""
import json
import math
import os
import re
import sys
import tempfile
from pathlib import Path

from lxml import html as LH
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
# 内容模块目录（默认同目录）
_CDIR = os.environ.get("WAIKAN_CONTENT_DIR")
if _CDIR:
    sys.path.insert(0, _CDIR)
# 输出根目录（默认 engine 的上级 / out）
OUT_ROOT = Path(os.environ.get("WAIKAN_OUT", HERE.parent / "out"))
import build_rows as B  # noqa: E402
import importlib
C = importlib.import_module(os.environ.get("WAIKAN_CONTENT", "content_graduate"))  # noqa: E402
# 配套模块数据（KEYBOXES / KEYBOX_PAGES / MINDMAP_*）可从独立文件注入
_mod_name = os.environ.get("WAIKAN_MODULES", "")
if _mod_name:
    _M = importlib.import_module(_mod_name)
    for _attr in ("KEYBOXES", "KEYBOX_PAGES", "MINDMAP_ROOT", "MINDMAP_ITEMS"):
        if hasattr(_M, _attr):
            setattr(C, _attr, getattr(_M, _attr))

def _find_chrome():
    env = os.environ.get("WAIKAN_CHROME")
    if env and Path(env).exists():
        return env
    for c in (r"C://Program Files//Google//Chrome//Application//chrome.exe",
              r"C://Program Files (x86)//Google//Chrome//Application//chrome.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/usr/bin/google-chrome", "/usr/bin/chromium"):
        if Path(c).exists():
            return c
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as _pw:
            return _pw.chromium.executable_path
    except Exception:
        raise SystemExit("找不到 Chrome，请设置环境变量 WAIKAN_CHROME")


CHROME = _find_chrome()
MM = 25.4 / 96.0

LOC_ECON = getattr(C, "LOC_ECON", {})   # 内容模块声明短语卡实际形态映射
CHARTS = getattr(C, "CHARTS", {})       # 段号 → 原配图绝对路径列表（按原刊顺序按比例展示）

NUM = {}
NUM_MAP = {}
_idx = 0
for _c in C.TITLE_CARDS:
    if _c.get("no_num"):
        continue
    _idx += 1
    NUM[_c["id"]] = _idx
    NUM_MAP[_idx] = _c
for _p in C.PARAS:
    for _c in _p["cards"]:
        _idx += 1
        NUM[_c["id"]] = _idx
        NUM_MAP[_idx] = _c

B.NUM = NUM
B.C = C


def phrase_sups_for(p):
    groups = re.findall(r"\(\((.*?)\)\)", p["en"])
    out = {}
    for c in p["cards"]:
        if c["pos"] != "phr.":
            continue
        key = LOC_ECON.get(c["id"]) or c["word"]
        for g in groups:
            if key.lower() in g.lower():
                out[g.strip()] = NUM[c["id"]]
                break
    return out


LAY = dict(B.LAYOUTS["a16"])
BODY_FONT = os.environ.get("BODY_FONT", "9.25")
ZH_FONT = os.environ.get("ZH_FONT", "8.9")
LP_FONT = os.environ.get("LP_FONT", "7.25")
LAY["extra_css"] = B.LAYOUTS["a16"]["extra_css"] + f"""
.page{{background:#ffffff}}
.titlewrap{{background:linear-gradient(180deg,#e8f1fb 0%,#fbfdff 100%);border:.5pt solid #d8e4f0;
  border-radius:1.4mm;padding:2mm 2.8mm 2.1mm;margin-bottom:1.4mm}}
.t1{{font-family:Georgia,'Noto Serif SC',serif;font-weight:700;font-size:15.2pt;color:#12263f;line-height:1.18}}
.tz{{font-family:'Source Han Serif SC','Noto Sans SC',serif;font-weight:900;font-size:11pt;color:#b3402a;margin:.8mm 0 1.1mm}}
.t2{{font-family:Georgia,serif;font-style:italic;font-size:8.7pt;color:#333;line-height:1.34}}
.t2z{{font-size:7.9pt;color:#555;margin:.35mm 0 1mm}}
.stand{{font-size:7.9pt;color:#16294d;line-height:1.38;border-left:2.4pt solid #a8402c;padding-left:2.1mm;margin-top:.8mm}}
.standz{{color:#555;font-size:7.6pt}}
.pnum{{display:inline;background:none;color:#b3402a;font-weight:700;font-size:8.8pt;
  margin-right:1.4mm;padding:0;border-radius:0}}
.enblock .en{{display:inline}}
.photo{{height:56.25mm;width:100%;display:block;object-fit:contain;border-radius:1.2mm;background:#f4f7fb}}
.chartwrap{{background:#fff;border:.6pt solid #d8e4f0;border-radius:1.2mm;padding:1mm;margin:1.2mm 0;text-align:center;break-inside:avoid}}
.chartimg{{display:block;max-width:100%;max-height:80mm;width:auto;height:auto;margin:0 auto;object-fit:contain}}
.chartcap{{font-size:6.5pt;line-height:1.25;color:#5a6b7c;margin-top:.8mm;text-align:center}}
.histbox{{background:#f2f7fd;border-left:2.5pt solid #1f5fa8;padding:1.2mm 1.9mm;
  margin:1.3mm 0 1.6mm;font-size:7.8pt;line-height:1.42;color:#2b3a4a}}
.histbox b{{color:#1a5fb4;margin-right:1.2mm}}
.pyflow{{font-family:Georgia,'Times New Roman',serif;font-size:{BODY_FONT}pt;line-height:1.58;
  text-align:justify;color:#1b1b1b;margin-bottom:1.25mm}}
.pyflow .en{{display:inline}}
.pyflow .w{{display:inline}}
.pyflow .ph{{display:inline}}
.w{{color:#b3402a;font-weight:700}}
.w sup{{font-size:6.1pt;color:#1a5fb4;margin-left:.25mm}}
.ph{{font-weight:700;border-bottom:1pt solid #16294d}}
.ph sup{{font-size:6.1pt;color:#b3402a;margin-left:.25mm}}
.phblock{{background:#f4f8fd;border-left:2pt solid #b8cde3;padding:.7mm 1.4mm;margin:.45mm 0 1mm}}
.phline{{font-size:7.0pt;line-height:1.30;color:#26323f;margin-bottom:.4mm}}
.phline:last-child{{margin-bottom:0}}
.phline b{{color:#12263f}}
.phline .vnum{{color:#b3402a;font-size:5.8pt;font-weight:700;vertical-align:super;margin-left:.2mm}}
.phex{{font-size:6.6pt;line-height:1.24;color:#5a6b7c;margin-top:.12mm}}
.phex .exen{{font-family:Georgia,serif;font-style:italic;color:#1f5fa8;margin-right:1.3mm}}
.zhblock{{border-left:2pt solid #b3402a;padding-left:2.1mm;margin:1mm 0 .7mm}}
.zhblock{{text-align:justify}}
.zhblock .tzh2{{font-size:{ZH_FONT}pt;line-height:1.5;color:#2c3440;display:inline}}
.lpblock{{font-size:{LP_FONT}pt;line-height:1.42;color:#667;margin-bottom:2mm;padding-left:2.3mm}}
.colL,.colR{{position:absolute;top:12mm;display:block!important}}
.colL{{left:12.5mm;width:100mm}}
.colR{{right:12.5mm;width:78mm}}
.intro{{background:#f3f7fb;border:.8pt solid #b8cde3;border-radius:1.4mm;padding:1.7mm 2.2mm;margin-bottom:1.8mm}}
.ihead{{font-weight:700;font-size:8.6pt;color:#16294d;margin-bottom:.65mm}}
.ibody{{font-size:7.35pt;line-height:1.46;color:#333;text-align:justify}}
.imeta{{font-size:6.65pt;color:#667;margin-top:.9mm;border-top:.6pt dashed #b8cde3;padding-top:.75mm}}
.vitem{{background:#f7faff;border-left:1.8pt solid #c7d8e8;padding:.65mm 1.1mm;margin-bottom:1.0mm;
  font-size:6.4pt;line-height:1.32}}
.vitem:nth-child(even){{background:#eef5fd}}
.vitem .vw{{color:#1a5fb4;font-size:7.3pt;font-family:Georgia,serif}}
.vitem .vnum{{color:#b3402a;font-size:6.0pt;font-weight:700;vertical-align:super;margin-left:.25mm}}
.vitem .ipa{{color:#667;font-size:6.0pt;margin-left:.9mm}}
.vitem .vpos{{color:#7a8899;font-size:6.0pt;margin-left:.7mm}}
.vitem .vmean{{color:#222;font-size:6.35pt;margin-top:.18mm;line-height:1.30}}
.vitem .vsc{{color:#2f6fb0;font-size:5.95pt;line-height:1.24;margin-top:.15mm}}
.vitem .vex{{margin-top:.2mm;font-size:5.8pt;line-height:1.25;color:#556}}
.vitem .vex .exen{{font-family:Georgia,serif;font-style:italic;color:#1f5fa8;margin-right:1.2mm}}
.vitem .vex .exzh{{color:#667}}
.pscout{{margin-top:2.2mm;border-top:.7pt solid #cfdbe8;padding-top:1.3mm}}
.pscout .shead{{display:flex;align-items:center;gap:1.5mm;margin-bottom:1.1mm}}
.pscout .shead b{{font-size:9.4pt;letter-spacing:.14em;color:#1a5fb4}}
.pscout .shead span{{font-size:6.3pt;color:#6b7c93;letter-spacing:.04em}}
.pscout .sitem{{margin:0 0 1.9mm;font-size:6.95pt;line-height:1.38;color:#2b3a4a}}
.pscout .sitem:last-child{{margin-bottom:0}}
.pscout .sitem b{{color:#1a5fb4}}
.pscout .sitem span{{color:#667}}
.keybox{{margin-top:2.2mm;background:#f4f8fd;border:.7pt solid #c7d9ee;border-left:2.4pt solid #1a5fb4;
  border-radius:1.4mm;padding:1.5mm 2mm}}
.keybox .khead{{font-size:8.0pt;font-weight:700;color:#1a5fb4;letter-spacing:.06em;margin-bottom:.8mm}}
.keybox .kbody{{font-size:6.7pt;line-height:1.38;color:#2b3a4a;text-align:justify;margin-bottom:.8mm}}
.keybox .ken{{font-family:Georgia,serif;font-style:italic;font-size:6.3pt;line-height:1.32;color:#5a6b7c;margin-bottom:.8mm}}
.keybox .kcol{{font-size:6.5pt;line-height:1.34;color:#1f4e8c;border-top:.5pt dashed #c7d9ee;padding-top:.7mm}}
.colstrip{{margin-top:2mm;border-top:.7pt solid #cfdbe8;padding-top:1.1mm}}
.colstrip .cshead{{font-size:8.0pt;font-weight:700;color:#1a5fb4;letter-spacing:.05em;margin-bottom:.9mm}}
.colstrip .cshead span{{font-size:6.3pt;color:#7f97b0;letter-spacing:.1em;font-weight:400}}
.colstrip .citem{{font-size:6.85pt;line-height:1.36;color:#2b3a4a;margin-bottom:.65mm}}
.colstrip .citem b{{color:#1a5fb4;font-family:Georgia,serif;margin-right:1.2mm}}
.colstrip .citem span{{color:#556}}
.lsmethod{{font-size:6.53pt;line-height:1.30;margin:.55mm 0 1.15mm;padding:.9mm 1.7mm;
  background:#f2f7fd;border-left:2.2pt solid #1f5fa8;color:#445}}
.lsgroup{{margin-bottom:1.35mm}}
.senthead{{font-weight:900;font-family:'Source Han Serif SC','Noto Sans SC',serif;font-size:9.11pt;color:#12263f;margin-bottom:.7mm}}
.sentsrc{{font-size:6.72pt;color:#7a8899;font-weight:400;margin-left:2mm}}
.sent{{font-family:Georgia,serif;font-size:8.83pt;line-height:1.48;background:#f3f7fb;border-radius:1.3mm;padding:1.6mm 2.5mm;text-align:justify}}
.sentzh{{font-family:Georgia,'Noto Sans SC',serif;font-size:7.91pt;line-height:1.40;color:#334e68;margin:.95mm 0;border-left:2pt solid #b3402a;padding-left:2.2mm}}
.sp{{font-size:6.99pt;line-height:1.30;color:#333;margin-bottom:.6mm}}
.sp b{{margin-right:1.5mm}}
.legend{{font-size:6.90pt;display:flex;gap:3.2mm;flex-wrap:wrap;margin-bottom:.9mm}}
.reuse{{margin-top:1.9mm}}
.reusehead{{font-family:'Source Han Serif SC','Noto Sans SC',serif;font-weight:900;font-size:9.94pt;color:#12263f;
  border-bottom:1.2pt solid #1f5fa8;padding-bottom:.8mm;margin-bottom:1.45mm}}
.reusehead span{{color:#6b7c93;font-size:6.72pt;letter-spacing:.1em;font-weight:400}}
.reuseitem{{font-size:6.90pt;line-height:1.28;margin-bottom:1.5mm;padding:1mm 0 1mm 2mm;
  border-left:2.4pt solid #cfe0f2;color:#2b3a4a}}
.reuseitem .rt{{font-size:7.36pt;margin-bottom:.3mm}}
.reuseitem .rn{{color:#b3402a;font-weight:700;margin-right:1.5mm}}
.reuseitem .rt b{{color:#1a5fb4}}
.reuseitem .ru{{color:#556;margin:.25mm 0;font-size:6.81pt}}
.reuseitem .rx{{color:#334;font-size:6.76pt;margin-top:.25mm}}
.reuseitem .lbl{{color:#1a5fb4;font-weight:700;margin-right:1.3mm}}
.reuseitem .rwarn{{color:#b3402a;font-size:6.76pt;margin-top:.25mm}}
.reuseitem .rprac{{color:#1f5fa8;font-size:6.76pt;margin-top:.25mm}}
"""

KEYBOXES = getattr(C, "KEYBOXES", {})


def keybox_list_for_page(page_paras):
    """返回本页所有知识卡 HTML 列表。KEYBOX_PAGES 的值可以是单个 key，也可以是 key 列表。"""
    pages_map = getattr(C, "KEYBOX_PAGES", {})
    seen, out = set(), []
    for pn in sorted(page_paras):
        v = pages_map.get(pn)
        if not v:
            continue
        for k in (v if isinstance(v, (list, tuple)) else [v]):
            if k in KEYBOXES and k not in seen:
                seen.add(k)
                out.append(KEYBOXES[k])
    return out


def keybox_for_page(page_paras):
    """按 C.KEYBOX_PAGES 收集本页所有知识卡，拼成一个 HTML 块"""
    pages_map = getattr(C, "KEYBOX_PAGES", {})
    seen, blocks = set(), []
    for pn in sorted(page_paras):
        if pn in pages_map and pages_map[pn] in KEYBOXES and pages_map[pn] not in seen:
            seen.add(pages_map[pn])
            blocks.append(KEYBOXES[pages_map[pn]])
    return "".join(blocks)


def collocation_strip_html(doc, limit=8):
    """Compact review strip built from the collocations of this page's word cards."""
    tree = LH.fromstring(doc)
    seen, items = set(), []
    for vitem in tree.xpath("//div[@class='colR']//div[@class='vitem']"):
        word = vitem.xpath(".//b[@class='vw']")
        sc = vitem.xpath(".//div[@class='vsc']")
        if not word or not sc:
            continue
        w = word[0].text_content().strip()
        txt = sc[0].text_content()
        col = txt.split("｜")[-1].strip() if "｜" in txt else txt.strip()
        if not col or col in seen or not w:
            continue
        seen.add(col)
        items.append((w, col))
    if len(items) < 3:
        return ""
    rows = "".join(
        '<div class="citem"><b>%s</b><span>%s</span></div>' % (esc(w), esc(col))
        for w, col in items[:limit]
    )
    return ('<div class="colstrip"><div class="cshead">核心搭配速记'
            '<span>　COLLOCATIONS</span></div>%s</div>' % rows)


def page_paras_of(doc):
    tree = LH.fromstring(doc)
    out = []
    for x in tree.xpath("//div[@class='colL']//span[@class='pnum']"):
        try:
            out.append(int(x.text_content()))
        except ValueError:
            pass
    return out


CSS = B.css_variant(LAY)
AVAIL_L = float(os.environ.get("WAIKAN_AVAIL_L", "271.0"))
SCOUT_MAX_PER_PAGE = 8
MEASURE_CSS = CSS + "\n.page{height:auto!important;overflow:visible!important}\n.colL,.colR{position:static!important;float:none!important}\n"

m = C.META
_ph = getattr(C, "PHOTO", "") or ""
PHOTO_SRC = _ph if _ph.startswith("data:") else ("file:///%s" % _ph)
TITLE_L = (
    '<div class="titlewrap">'
    '<div class="t1">%s</div><div class="tz">%s</div>'
    '<div class="t2">%s</div><div class="t2z">%s</div>'
    '<div class="stand">%s<br><span class="standz">%s</span></div>'
    '</div>'
    '%s'
    '<div class="histbox"><b>背景速览</b>%s</div>'
) % (
    B.esc(m["title_en"]), B.esc(m["title_zh"]),
    B.esc(m["subtitle_en"]), B.esc(m["subtitle_zh"]),
    B.esc(m["standfirst_en"]), B.esc(m["standfirst_zh"]),
    ('<img class="photo" src="%s">' % PHOTO_SRC) if _ph else "",
    B.esc(m["histbox"]),
)

INTRO_HTML = (
    '<div class="intro"><div class="ihead">导读</div><div class="ibody">%s</div>'
    '<div class="imeta">全文 %d 词 · %d 段 · 注释 %d 条</div></div>'
) % (B.esc(m["intro"]), m["word_count"], len(C.PARAS), C.VOCAB_COUNT)


def esc(s):
    return B.esc(s)


def split_sentences(en):
    return [s for s in re.split(r"(?<=[.!?])\s+", en.strip()) if s]


def balance_chunks(sents, max_chunks=2):
    """Split a paragraph's sentences into at most max_chunks contiguous groups,
    minimizing the largest group (so chunks are visually balanced)."""
    n = len(sents)
    if n <= 2:
        return [list(range(n))]
    w = [len(s) for s in sents]
    best = None
    for k in range(2, min(max_chunks, n) + 1):
        # simple DP: minimize max group sum
        pre = [0]
        for x in w:
            pre.append(pre[-1] + x)
        INF = float("inf")
        dp = [[INF] * (k + 1) for _ in range(n + 1)]
        cut = [[0] * (k + 1) for _ in range(n + 1)]
        dp[0][0] = 0
        for i in range(1, n + 1):
            for j in range(1, min(k, i) + 1):
                for t in range(j - 1, i):
                    v = max(dp[t][j - 1], pre[i] - pre[t])
                    if v < dp[i][j]:
                        dp[i][j] = v
                        cut[i][j] = t
        cuts, i, j = [], n, k
        while j > 0:
            t = cut[i][j]
            cuts.append(t)
            i, j = t, j - 1
        cuts = sorted(cuts)
        bounds = [0] + [c for c in cuts if c > 0] + [n]
        groups = [list(range(a, b)) for a, b in zip(bounds, bounds[1:])]
        mx = max(pre[g[-1] + 1] - pre[g[0]] for g in groups)
        if best is None or mx < best[0]:
            best = (mx, groups)
    return best[1]


def split_zh(zh, maxlen=48):
    """把中文译文按句号切成若干块，供分页器细粒度填充。"""
    parts = [x for x in re.split(r"(?<=[。！？])", zh) if x.strip()]
    chunks, cur = [], ""
    for x in parts:
        if cur and len(cur) + len(x) > maxlen:
            chunks.append(cur)
            cur = x
        else:
            cur += x
    if cur:
        chunks.append(cur)
    return chunks


def build_left_units():
    """句子级原子单元（供分页器逐句填充），但渲染时同一段的句子合并进同一个
    .pyflow 连续流，避免句与句之间被强制换行。短语块仍紧跟其所在句之后。"""
    units = []
    for p in C.PARAS:
        n = p["n"]
        psups = phrase_sups_for(p)
        sents = split_sentences(p["en"])
        ph_cards = [c for c in p["cards"] if c["pos"] == "phr."]
        ph_by_sent = {si: [] for si in range(len(sents))}
        for c in ph_cards:
            key = (LOC_ECON.get(c["id"]) or c["word"]).lower()
            hit = None
            for si, s in enumerate(sents):
                if key in s.lower():
                    hit = si
                    break
            ph_by_sent[hit if hit is not None else len(sents) - 1].append(c)
        for si, s in enumerate(sents):
            num = ('<span class="pnum">%d</span>' % n) if si == 0 else ""
            en_html = '%s<span class="en">%s</span>' % (num, B.en_markup(s, psups))
            ph_html = (B.phrase_block_rich(sorted(ph_by_sent[si], key=lambda c: NUM[c["id"]]))
                       if ph_by_sent[si] else "")
            units.append(dict(k="chunk", para=n, en=en_html, ph=ph_html))
        # 译文按句拆成小单元：整段译文作原子时剩余空间装不下，会留下大片页底空白
        for zh_chunk in split_zh(p["zh"]):
            units.append(dict(k="zh", para=n,
                              html='<span class="tzh2">%s</span>' % esc(zh_chunk)))
        units.append(dict(k="trans", para=n,
                          html='<div class="lpblock">· %s</div>' % esc(C.LEFT_NOTES[n])))
        for idx, src in enumerate(CHARTS.get(n, [])):
            caption = getattr(C, "CHART_CAPTIONS", {}).get((n, idx), "")
            cap_html = ('<div class="chartcap">%s</div>' % esc(caption)) if caption else ""
            units.append(dict(k="chart", para=n,
                              html='<div class="chartwrap"><img class="chartimg" src="file:///%s" alt="">%s</div>'
                                   % (src, cap_html)))
    return units


def left_html(items, prefix=False):
    """把单元序列拼成 HTML：同一段的句子流式连续；遇短语块先收束当前段再插入。"""
    out = [TITLE_L] if prefix else []
    open_para = None
    open_zh = None
    for it in items:
        if it["k"] == "zh":
            if open_zh != it["para"]:
                if open_zh is not None:
                    out.append("</div>")
                out.append('<div class="zhblock">')
                open_zh = it["para"]
            out.append(it["html"])
            continue
        if open_zh is not None:
            out.append("</div>")
            open_zh = None
        if it["k"] in ("trans", "chart"):
            if open_para is not None:
                out.append("</div>")
                open_para = None
            out.append(it["html"])
            continue
        n = it["para"]
        if open_para != n:
            if open_para is not None:
                out.append("</div>")
            out.append('<div class="pyflow">')
            open_para = n
        out.append(it["en"] + " ")   # 句子拆分时空白被吃掉，拼接时补回
        if it["ph"]:
            out.append("</div>")
            open_para = None
            out.append(it["ph"])
    if open_para is not None:
        out.append("</div>")
    if open_zh is not None:
        out.append("</div>")
    return "".join(out)


def make_sent_block(s):
    _rmap = {"主语": "S", "谓语": "V", "宾语": "O", "状语": "ADV", "定语": "ATT",
             "插入": "PAREN", "补语": "C", "表语": "C"}
    segs = "".join(
        ('<span style="color:%s;font-weight:700">%s</span>'
         % (C.ROLE_COLORS[_rmap.get(r, r)], esc(t)))
        if _rmap.get(r, r) in C.ROLE_COLORS else esc(t)
        for r, t in s["segs"]
    )
    pts = "".join(
        '<div class="sp"><b style="color:%s">%s</b>%s</div>'
        % (C.ROLE_COLORS.get(_rmap.get(k, k), "#333"), esc(k), esc(v))
        for k, v in s["points"]
    )
    return (
        '<div class="lsgroup">'
        '<div class="senthead">长难句 %d<span class="sentsrc">第 %d 段</span></div>'
        '<div class="sent">%s</div>'
        '<div class="sentzh">%s</div>'
        '%s</div>'
    ) % (s["no"], s["para"], segs, esc(s["zh"]), pts)


def build_long_page_doc(no, total):
    chips = "".join('<span class="lg" style="color:%s">■ %s</span>' % (col, C.ROLE_NAMES[k])
                    for k, col in C.ROLE_COLORS.items())
    parts = [
        B.sec_head("长难句分析", "Long sentences"),
        '<div class="legend">%s</div>' % chips,
        '<div class="lsmethod"><b>拆句三步</b>　① 找谓语动词（决定主干）→ '
        '② 按连词/关系词切分从句与短语 → ③ 逐层定位修饰关系，先主干后枝叶。</div>',
    ]
    for s in C.SENTENCES:
        parts.append(make_sent_block(s))

    parts.append('<div class="reuse"><div class="reusehead">写作可复用结构'
                 '<span>　PATTERN LAB</span></div>')
    for d in C.REUSE:
        parts.append(
            '<div class="reuseitem"><div class="rt"><span class="rn">%s</span>'
            '<b>%s</b></div><div class="ru">用途：%s</div>'
            '<div class="rx"><span class="lbl">原句</span>%s</div>'
            % (d["n"], esc(d["pat"]), esc(d["use"]), esc(d["src"]))
        )
        for en, zh in d["ex"]:
            parts.append('<div class="rx"><span class="lbl">仿写</span>%s %s</div>'
                         % (esc(en), esc(zh)))
        parts.append('<div class="rwarn">易错：%s</div>' % esc(d["warn"]))
        parts.append('<div class="rprac">练习：%s</div></div>' % esc(d["prac"]))
    parts.append('</div>')

    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'><style>%s</style></head><body>"
        "<div class='page'><div class='pagehead'><span>OverHorizon外刊精读</span><span>%d / %d</span></div>"
        "<div class='body'>%s</div></div></body></html>"
        % (CSS, no, total, "".join(parts))
    )


def pair_right_cards(lh, is_first):
    nums = []
    for m_n in re.findall(r"<sup>(\d+)</sup>", lh):
        n = int(m_n)
        if n not in nums:
            nums.append(n)
    cs = list(C.TITLE_CARDS) if is_first else []
    for n in nums:
        c = NUM_MAP.get(n)
        if not c or c.get("pos") == "phr." or c in cs:
            continue
        cs.append(c)
    prefix = INTRO_HTML if is_first else ""
    return prefix + '<div class="vlist">%s</div>' % "".join(B.compact_card_rich(c) for c in cs), cs


_MEASURE_SEQ = 0


def measure_col(pg, kind, html):
    """从 file:// 页面测高，确保本地 file:/// 图片真实加载并计入高度。"""
    global _MEASURE_SEQ
    _MEASURE_SEQ += 1
    wrap = "<div class='%s'>%s</div>" % ("colL" if kind == "L" else "colR", html)
    probe = Path(tempfile.gettempdir()) / ("wj_measure_%d.html" % _MEASURE_SEQ)
    probe.write_text(
        "<!DOCTYPE html><html><head><meta charset='utf-8'><style>%s</style></head>"
        "<body>%s</body></html>" % (MEASURE_CSS, wrap),
        encoding="utf-8",
    )
    pg.goto(probe.resolve().as_uri(), wait_until="load")
    pg.evaluate("() => document.fonts.ready")
    pg.evaluate("""() => Promise.all([...document.images].map(
        i => i.complete ? null : new Promise(r => { i.onload = r; i.onerror = r; })))""")
    height = pg.evaluate(
        "() => document.querySelector('.col%s').getBoundingClientRect().height" % kind
    ) * MM
    probe.unlink(missing_ok=True)
    return height


def scout_panel_html(items, item_style=""):
    head = (
        '<div class="shead">'
        '<svg width="11" height="11" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
        '<circle cx="10" cy="10" r="6.2" stroke="#1a5fb4" stroke-width="2"/>'
        '<path d="M14.8 14.8L21 21" stroke="#1a5fb4" stroke-width="2" stroke-linecap="round"/>'
        '<path d="M10 7v6M7 10h6" stroke="#7f97b0" stroke-width="1.4" stroke-linecap="round"/>'
        '</svg><b>SCOUT</b><span>易踩坑 · 反常识 · 熟词僻义</span></div>'
    )
    body = "".join(
        '<div class="sitem"%s><b>%s</b>　%s<span>　%s</span></div>'
        % (item_style, esc(w), esc(mean), esc(note))
        for w, mean, note in items
    )
    return '<div class="pscout">' + head + body + '</div>'


def mindmap_html(top_mm):
    """树状双语导图：节点数据来自 C.MINDMAP_ITEMS / C.MINDMAP_ROOT"""
    items = getattr(C, "MINDMAP_ITEMS", [])
    root = getattr(C, "MINDMAP_ROOT", "全文脉络")
    if not items:
        return ""
    # 固定四节点坐标：与原版 golden 一致，viewBox 185x100
    # 标签框 top 用 %，路径 y 用 viewBox 单位，二者按下面常量严格对应：
    #   节点0 y=12 ↔ top=3%   节点1 y=37 ↔ top=28%
    #   节点2 y=63 ↔ top=54%  节点3 y=88 ↔ top=79%
    YS = [12.0, 37.0, 63.0, 88.0]
    TOPS = [3.0, 28.0, 54.0, 79.0]
    colors = ["#9db9d4", "#e3b7ba", "#b7d9c6", "#e3cba0"]
    bgs = ["#e8f1fa", "#fdeeee", "#eaf7ef", "#fdf6e7"]
    fgs = ["#1f4e8c", "#b03a42", "#146b3d", "#a87112"]
    paths, nodes = [], []
    for k, it in enumerate(items[:4]):
        c, y, top = k % 4, YS[k], TOPS[k]
        # 根节点右缘 x=10 → 标签左缘 x=29；标签右缘 x=77 → 说明左缘 x=91
        paths.append(f'<path d="M10,50 C18,50 18,{y:.1f} 29,{y:.1f}" stroke="{colors[c]}" stroke-width="0.6" fill="none"/>')
        paths.append(f'<path d="M77,{y:.1f} C84,{y:.1f} 84,{y:.1f} 91,{y:.1f}" stroke="{colors[c]}" stroke-width="0.6" fill="none"/>')
        nodes.append(f'''<div style="position:absolute;left:29mm;top:{top:.1f}%;width:48mm;height:18%;background:{bgs[c]};color:{fgs[c]};
          border:.7pt solid {colors[c]};border-radius:3mm;display:flex;flex-direction:column;align-items:center;justify-content:center;line-height:1.2;padding:0 1.5mm">
          <b style="font-size:7.3pt">{it["title"]}</b></div>
        <div style="position:absolute;left:91mm;top:{top-1:.1f}%;right:0;height:18%;background:#fff;border:.7pt solid {colors[c]};
          border-radius:2mm;padding:.4mm 1.8mm;overflow:hidden;display:flex;flex-direction:column;justify-content:center">
          <p style="font-size:6.2pt;line-height:1.25;margin:0;color:{fgs[c]};white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{it["zh"]}</p>
          <p style="font-size:5.3pt;line-height:1.18;margin:.3mm 0 0;color:#6b7c93;font-style:italic;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{it["en"]}</p></div>''')
    return f'''
<div class="mindmap" style="position:absolute;left:12.5mm;right:12.5mm;top:{top_mm:.1f}mm;bottom:10mm;
  border:.6pt solid #d8e4f0;border-radius:2mm;padding:2.2mm 3.2mm 2.4mm;background:#fff;display:flex;flex-direction:column;overflow:hidden">
  <div style="text-align:center;font-size:10pt;font-weight:700;color:#1a5fb4;letter-spacing:.12em;margin-bottom:1.4mm">
    <span style="color:#9db9d4;font-size:8.4pt">◈</span> 思维导图　
    <span style="font-size:6.8pt;color:#7f97b0;letter-spacing:.18em;font-weight:400">MIND MAP</span></div>
  <div style="position:relative;flex:1;min-height:0">
    <svg style="position:absolute;left:0;top:0;width:100%;height:100%" viewBox="0 0 185 100" preserveAspectRatio="none">{"".join(paths)}</svg>
    <div style="position:absolute;left:0;top:15%;width:10mm;height:70%;background:#eef4fb;color:#1f3864;border:.7pt solid #c7d9ee;
      border-radius:1.8mm;display:flex;align-items:center;justify-content:center;writing-mode:vertical-rl;
      text-orientation:upright;font-size:8pt;font-weight:700;letter-spacing:.12em">{root}</div>
    {"".join(nodes)}</div>
</div>
'''


def run_build(out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    left_units = build_left_units()

    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=CHROME, headless=True,
                               args=["--allow-file-access-from-files", "--no-sandbox",
                                     "--disable-dev-shm-usage", "--disable-gpu",
                                     "--disable-background-timer-throttling",
                                     "--disable-renderer-backgrounding"])
        mp = b.new_page(viewport={"width": 1200, "height": 900})

        # 均衡分页：动态规划求最少页数 K，再二分「单页最大允许高度 M」，
        # 取仍能排成 K 页的最小 M —— 既不溢出也不留孤儿页。
        n = len(left_units)
        sup_cnt = [len(re.findall(r'<sup>(\d+)</sup>', u.get('en', '') or '')) for u in left_units]
        MAXCARDS = 17
        H = {}

        def h(i, j):
            key = (i, j)
            if key not in H:
                H[key] = measure_col(mp, "L", left_html(left_units[i:j], i == 0))
            return H[key]

        INF = float("inf")

        def pack(M):
            dp = [INF] * (n + 1)
            nxt = [-1] * (n + 1)
            dp[n] = 0
            for i in range(n - 1, -1, -1):
                cards = 0
                for j in range(i + 1, n + 1):
                    cards += sup_cnt[j - 1]
                    if h(i, j) > M or cards > MAXCARDS:
                        break
                    if dp[j] + 1 <= dp[i]:   # 取最满页，避免各页高度不均
                        dp[i] = dp[j] + 1
                        nxt[i] = j
            return dp[0], nxt

        K, _ = pack(AVAIL_L)
        lo, hi = 150.0, AVAIL_L
        best = AVAIL_L
        for _ in range(9):
            mid = (lo + hi) / 2
            k, _ = pack(mid)
            if k <= K:
                best = mid
                hi = mid
            else:
                lo = mid
        _, nxt = pack(best)
        pages, i = [], 0
        while i < n:
            j = nxt[i]
            pages.append(left_units[i:j])
            i = j
        print("DP 分页：最少 %d 页，均衡单页上限 %.1fmm（实测 %d 组高度）" % (K, best, len(H)))

        body_count = len(pages)
        total = body_count + 1

        docs = []
        for i, pg_units in enumerate(pages):
            lh = left_html(pg_units, i == 0)
            rh, cs = pair_right_cards(lh, i == 0)
            doc = (
                "<!DOCTYPE html><html><head><meta charset='utf-8'><style>%s</style></head><body>"
                "<div class='page'><div class='pagehead'><span>%s</span><span>%d / %d</span></div>"
                "<div class='colL'>%s</div><div class='colR'>%s</div></div></body></html>"
                % (CSS, LAY["headname"], i + 1, total, lh, rh)
            )
            docs.append((doc, cs))

        stage1 = out_dir / "stage1_paired.html"
        stage1.write_text("".join(d for d, _ in docs) + build_long_page_doc(total, total), encoding="utf-8")

        pg = b.new_page(viewport={"width": 1200, "height": 900})
        pg.goto(stage1.resolve().as_uri(), wait_until="load")
        metrics = pg.evaluate("""() => {
            const MM = 96 / 25.4;
            return [...document.querySelectorAll('.page')].map((p, i) => {
                const pr = p.getBoundingClientRect();
                const l = p.querySelector('.colL');
                const r = p.querySelector('.colR');
                const bd = p.querySelector('.body');
                return {
                    page: i + 1,
                    left_bottom: l ? (l.getBoundingClientRect().bottom - pr.top) / MM : null,
                    right_bottom: r ? (r.getBoundingClientRect().bottom - pr.top) / MM : null,
                    body_bottom: bd ? (bd.getBoundingClientRect().bottom - pr.top) / MM : null
                };
            });
        }""")

        # Step 2: Balance right column gently per page (shrink if >266mm, roomier if sparse)
        balanced_docs = []
        for i, (doc, cs) in enumerate(docs):
            m_i = metrics[i]
            lb = m_i["left_bottom"] or 268.0
            rb = m_i["right_bottom"] or 268.0
            r_h = rb - 12.0
            l_h = lb - 12.0
            s = 1.0
            if r_h > 262.0:
                # 目标留出 6mm 余量；下限 0.70 保证例句仍可读
                s = max(0.70, min(1.0, 256.0 / r_h))
            elif i < body_count - 1 and r_h < l_h - 35.0 and len(cs) >= 3:
                # 右栏稀疏时舒展现有词卡提升可读性，不新增或重复内容
                s = 1.0 if (i + 1) in getattr(C, "SPARSE_RIGHT_SCALE", {}) else min(
                    1.20, (l_h - 15.0) / max(r_h, 1.0))
            if abs(s - 1.0) > 0.015:
                scale_css = (
                    "\n.vitem{font-size:%.2fpt;line-height:1.30;padding:%.2fmm 1.1mm;margin-bottom:%.2fmm}"
                    "\n.vitem .vw{font-size:%.2fpt}"
                    "\n.vitem .ipa,.vitem .vpos{font-size:%.2fpt}"
                    "\n.vitem .vmean{font-size:%.2fpt}"
                    "\n.vitem .vsc{font-size:%.2fpt}"
                    "\n.vitem .vex{font-size:%.2fpt}"
                ) % (6.4 * s, 0.65 * s, 1.0 * s, 7.3 * s, 6.0 * s, 6.35 * s, 5.95 * s, 5.8 * s)
                doc = doc.replace("</style>", scale_css + "</style>", 1)
            balanced_docs.append(doc)

        stage2 = out_dir / "stage2_balanced.html"
        stage2.write_text("".join(balanced_docs) + build_long_page_doc(total, total), encoding="utf-8")
        pg.goto(stage2.resolve().as_uri(), wait_until="load")
        metrics2 = pg.evaluate("""() => {
            const MM = 96 / 25.4;
            return [...document.querySelectorAll('.page')].map((p, i) => {
                const pr = p.getBoundingClientRect();
                const l = p.querySelector('.colL');
                const r = p.querySelector('.colR');
                const bd = p.querySelector('.body');
                const last = bd && bd.lastElementChild ? bd.lastElementChild : bd;
                return {
                    page: i + 1,
                    left_bottom: l ? Math.round((l.getBoundingClientRect().bottom - pr.top) / MM * 10) / 10 : null,
                    right_bottom: r ? Math.round((r.getBoundingClientRect().bottom - pr.top) / MM * 10) / 10 : null,
                    body_bottom: last ? Math.round((last.getBoundingClientRect().bottom - pr.top) / MM * 10) / 10 : null,
                    right_cards: p.querySelectorAll('.vitem').length
                };
            });
        }""")
        print("=== Stage 2 (before SCOUT / Mind Map) ===")
        for x in metrics2:
            print(x)

        def to_doc(tree):
            s = LH.tostring(tree, encoding="unicode")
            return s if s.lstrip().startswith("<!DOCTYPE") else "<!DOCTYPE html>" + s

        # Step 3: Flow SCOUT per page — insert items one-by-one with real measurement,
        # never exceeding target bottom (left_bottom).
        # 每页先用「本页出现的词」；本页词用完仍空，则允许复用全库未用词（标注为延伸）。
        used_scout = set()
        final_docs = list(balanced_docs)
        probe_seq = [0]

        def sparse_extra_css():
            """稀疏页词卡缩放统一置于文末，避免多页 <style> 串联时相互覆盖。"""
            rules = []
            for pno, s in getattr(C, "SPARSE_RIGHT_SCALE", {}).items():
                sel = ".page:nth-of-type(%d) " % pno
                rules.append(sel + ".vitem{font-size:%.2fpt;line-height:1.30;padding:%.2fmm 1.1mm;"
                             "margin-bottom:%.2fmm}" % (6.4 * s, 0.65 * s, 1.0 * s))
                rules.append(sel + ".vitem .vw{font-size:%.2fpt}" % (7.3 * s))
                rules.append(sel + ".vitem .ipa,.vitem .vpos{font-size:%.2fpt}" % (6.0 * s))
                rules.append(sel + ".vitem .vmean{font-size:%.2fpt}" % (6.35 * s))
                rules.append(sel + ".vitem .vsc{font-size:%.2fpt}" % (5.95 * s))
                rules.append(sel + ".vitem .vex{font-size:%.2fpt}" % (5.8 * s))
            return ("<style>" + "\n".join(rules) + "</style>") if rules else ""

        extra_css = sparse_extra_css()

        def right_bottom_of(doc_str):
            """在与 final.html 相同的多页样式上下文中实测单页右栏底，避免单页探针高估。"""
            probe_seq[0] += 1
            probe = out_dir / ("_probe_%d.html" % probe_seq[0])
            full = ("".join(final_docs[:i]) + doc_str + "".join(final_docs[i + 1:])
                    + build_long_page_doc(total, total) + extra_css)
            probe.write_text(full, encoding="utf-8")
            pg.goto(probe.resolve().as_uri(), wait_until="load")
            pg.evaluate("() => document.fonts.ready")
            return pg.evaluate("""(idx) => {
                const MM = 96 / 25.4;
                const p = document.querySelectorAll(".page")[idx];
                const pr = p.getBoundingClientRect();
                return (p.querySelector(".colR").getBoundingClientRect().bottom - pr.top) / MM;
            }""", i)

        for i in range(body_count):
            m_i = metrics2[i]
            lb = m_i["left_bottom"] or 0.0
            rb = m_i["right_bottom"] or 0.0
            is_last_body = (i == body_count - 1)
            # 末页若要加思维导图，导图从 left_bottom-6mm 起横跨整页，右栏必须让出这段空间
            target_b = (lb - 7.0) if is_last_body else min(278.0, lb + 12.0)
            if target_b - rb < 12.0:
                continue
            tree = LH.fromstring(final_docs[i])
            colL_txt = " ".join(tree.xpath("//div[@class='colL']")[0].text_content().split()).lower()
            page_segs = page_paras_of(final_docs[i])

            # 1) 先放本页配置的专业知识卡（知识卡优先于 SCOUT），逐张实测、逐张放入
            key_boxes = keybox_list_for_page(page_segs)
            cur_doc = final_docs[i]
            for kb in key_boxes:
                trial = LH.fromstring(cur_doc)
                colR = trial.xpath("//div[@class='colR']")[0]
                colR.append(LH.fragment_fromstring(kb))
                trial_doc = to_doc(trial)
                if right_bottom_of(trial_doc) <= target_b + 0.5:
                    cur_doc = trial_doc
                    print(f"Page {i+1}: +KEY CONCEPT")
                else:
                    break

            # 2) 剩余空间用 SCOUT 填，上限 8 条（稀疏页可在配置中定向放宽）
            rb2 = right_bottom_of(cur_doc)
            sparse_gap = getattr(C, "SPARSE_SCOUT_GAP", {}).get(i + 1)
            item_style = (' style="margin-bottom:%.2fmm"' % sparse_gap) if sparse_gap is not None else ""

            def sitem_html(w, mean, note):
                return '<div class="sitem"%s><b>%s</b>　%s<span>　%s</span></div>' % (
                    item_style, esc(w), esc(mean), esc(note))

            if target_b - rb2 >= 6.0:
                on_page = [x for x in C.SCOUT if x[0] not in used_scout and x[0].lower() in colL_txt]
                off_page = [x for x in C.SCOUT if x[0] not in used_scout and x[0].lower() not in colL_txt]
                picks = []
                scout_cap = getattr(C, "EXTRA_SCOUT_PAGES", {}).get(i + 1, SCOUT_MAX_PER_PAGE)
                for cand in (on_page + off_page)[:scout_cap]:
                    trial = picks + [cand]
                    tt = LH.fromstring(cur_doc)
                    panel = tt.xpath("//div[@class='pscout']")
                    if panel:
                        for w, mean, note in [cand]:
                            panel[0].append(LH.fragment_fromstring(sitem_html(w, mean, note)))
                    else:
                        tt.xpath("//div[@class='colR']")[0].append(
                            LH.fragment_fromstring(scout_panel_html(trial, item_style)))
                    td = to_doc(tt)
                    if right_bottom_of(td) <= target_b + 0.5:
                        picks = trial
                    else:
                        continue
                if picks:
                    tt = LH.fromstring(cur_doc)
                    panel = tt.xpath("//div[@class='pscout']")
                    if panel:
                        for w, mean, note in picks:
                            panel[0].append(LH.fragment_fromstring(sitem_html(w, mean, note)))
                    else:
                        tt.xpath("//div[@class='colR']")[0].append(
                            LH.fragment_fromstring(scout_panel_html(picks, item_style)))
                    cur_doc = to_doc(tt)
                    for x in picks:
                        used_scout.add(x[0])
                    print(f"Page {i+1}: +{len(picks)} SCOUT")

            # 3) 仍空则补核心搭配速记（整条放不下时逐级缩短条数）
            rb3 = right_bottom_of(cur_doc)
            if target_b - rb3 >= 8.0:
                for limit in (8, 6, 4, 3):
                    strip = collocation_strip_html(cur_doc, limit)
                    if not strip:
                        break
                    tt = LH.fromstring(cur_doc)
                    tt.xpath("//div[@class='colR']")[0].append(LH.fragment_fromstring(strip))
                    td = to_doc(tt)
                    if right_bottom_of(td) <= target_b + 0.5:
                        cur_doc = td
                        print(f"Page {i+1}: +COLLOCATIONS x{limit}")
                        break
            final_docs[i] = cur_doc

        stage3 = out_dir / "stage3_scout.html"
        stage3.write_text("".join(final_docs) + build_long_page_doc(total, total), encoding="utf-8")
        pg.goto(stage3.resolve().as_uri(), wait_until="load")
        metrics3 = pg.evaluate("""() => {
            const MM = 96 / 25.4;
            return [...document.querySelectorAll('.page')].map((p, i) => {
                const pr = p.getBoundingClientRect();
                const l = p.querySelector('.colL');
                const r = p.querySelector('.colR');
                const bd = p.querySelector('.body');
                const last = bd && bd.lastElementChild ? bd.lastElementChild : bd;
                return {
                    page: i + 1,
                    left_bottom: l ? Math.round((l.getBoundingClientRect().bottom - pr.top) / MM * 10) / 10 : null,
                    right_bottom: r ? Math.round((r.getBoundingClientRect().bottom - pr.top) / MM * 10) / 10 : null,
                    body_bottom: last ? Math.round((last.getBoundingClientRect().bottom - pr.top) / MM * 10) / 10 : null
                };
            });
        }""")

        # 安全网：任何页右栏超过 281mm，就对该页单独注入缩放并复测
        for i in range(body_count):
            rb = metrics3[i]["right_bottom"] or 0.0
            if rb <= 281.0:
                continue
            f = max(0.70, 264.0 / max(rb - 12.0, 1.0))
            css_fix = (
                "\n.vitem{font-size:%.2fpt;line-height:1.30;padding:%.2fmm 1.1mm;margin-bottom:%.2fmm}"
                "\n.vitem .vw{font-size:%.2fpt}\n.vitem .ipa,.vitem .vpos{font-size:%.2fpt}"
                "\n.vitem .vmean{font-size:%.2fpt}\n.vitem .vsc{font-size:%.2fpt}\n.vitem .vex{font-size:%.2fpt}"
            ) % (6.4 * f, 0.65 * f, 1.0 * f, 7.3 * f, 6.0 * f, 6.35 * f, 5.95 * f, 5.8 * f)
            final_docs[i] = final_docs[i].replace("</style>", css_fix + "</style>", 1)
            print("Page %d: 右栏 %.1fmm 超限，注入缩放 x%.3f" % (i + 1, rb, f))

        # Step 4: 末页知识卡（如缺）+ 思维导图
        last_i = body_count - 1
        lb_last = metrics3[last_i]["left_bottom"] or 0.0
        rb_last = metrics3[last_i]["right_bottom"] or 0.0
        if lb_last - rb_last >= 22.0:
            for kb in keybox_list_for_page(page_paras_of(final_docs[last_i])):
                tree = LH.fromstring(final_docs[last_i])
                tree.xpath("//div[@class='colR']")[0].append(LH.fragment_fromstring(kb))
                td = to_doc(tree)
                probe_seq[0] += 1
                probe = out_dir / ("_probe_%d.html" % probe_seq[0])
                probe.write_text(td, encoding="utf-8")
                pg.goto(probe.resolve().as_uri(), wait_until="load")
                nb = pg.evaluate("""() => {
                    const MM = 96/25.4;
                    const pr = document.querySelector(".page").getBoundingClientRect();
                    return (document.querySelector(".colR").getBoundingClientRect().bottom - pr.top)/MM;
                }""")
                if nb <= lb_last + 0.5:
                    final_docs[last_i] = td
                    print(f"-> 末页 +KEY CONCEPT -> right_bottom={nb:.1f}mm")
                else:
                    break

        last_max_b = metrics3[last_i]["left_bottom"] or 0.0
        residual_mm = 285.0 - last_max_b
        print(f"Last body page ({last_i+1}) bottom={last_max_b:.1f}mm, residual={residual_mm:.1f}mm")
        if residual_mm >= 45.0:
            mm_html = mindmap_html(last_max_b - 6.0)
            if mm_html:
                tree = LH.fromstring(final_docs[last_i])
                tree.xpath("//div[@class='page']")[0].append(LH.fragment_fromstring(mm_html))
                final_docs[last_i] = to_doc(tree)
                print(f"-> Added Tree Mind Map on page {last_i + 1}")

        final_html = out_dir / "final.html"
        final_html.write_text("".join(final_docs) + build_long_page_doc(total, total) + extra_css,
                              encoding="utf-8")

        pg.goto(final_html.resolve().as_uri(), wait_until="load")
        metrics_final = pg.evaluate("""() => {
            const MM = 96 / 25.4;
            return [...document.querySelectorAll('.page')].map((p, i) => {
                const pr = p.getBoundingClientRect();
                const l = p.querySelector('.colL');
                const r = p.querySelector('.colR');
                const bd = p.querySelector('.body');
                const last = bd && bd.lastElementChild ? bd.lastElementChild : bd;
                return {
                    page: i + 1,
                    left_bottom: l ? Math.round((l.getBoundingClientRect().bottom - pr.top) / MM * 10) / 10 : null,
                    right_bottom: r ? Math.round((r.getBoundingClientRect().bottom - pr.top) / MM * 10) / 10 : null,
                    body_bottom: last ? Math.round((last.getBoundingClientRect().bottom - pr.top) / MM * 10) / 10 : null
                };
            });
        }""")
        b.close()

    print("=== Final Spatial Audit ===")
    for x in metrics_final:
        print(x)
    (out_dir / "space_final.json").write_text(json.dumps(metrics_final, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    run_build(OUT_ROOT / os.environ.get("WAIKAN_WORKDIR", "run"))
