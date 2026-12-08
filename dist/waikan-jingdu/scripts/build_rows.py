# -*- coding: utf-8 -*-
"""行式对齐排版：每段原文(左)与该段注释(右)同行同页、顶部对齐。
用法:
  python build_rows.py measure   -> 生成 measure_a.html / measure_b.html（供浏览器测高）
  python build_rows.py build     -> 读取 heights_a.json / heights_b.json，DP 分页，生成 version_a.html / version_b.html
"""
import sys, os, re, json
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import importlib
try:
    import content as C
except ImportError:      # 由引擎在运行时注入
    C = None
if os.environ.get("WAIKAN_CONTENT"):
    C = importlib.import_module(os.environ["WAIKAN_CONTENT"])
    globals()["C"] = C

IMG = os.path.join(HERE, "assets", "header.png").replace("\\", "/")
PHOTO = getattr(C, "PHOTO", IMG)

# ---------- 编号 ----------
NUM = {}
_i = 0
for _c in C.TITLE_CARDS:
    if _c.get("no_num"):
        continue
    _i += 1; NUM[_c["id"]] = _i
for _p in C.PARAS:
    for _c in _p["cards"]:
        _i += 1; NUM[_c["id"]] = _i

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def en_markup(s, ph_sups=None):
    s = esc(s)
    s = re.sub(r"\[\[(.+?)\|(.+?)\]\]",
               lambda m: '<span class="w">%s<sup>%d</sup></span>' % (m.group(1), NUM[m.group(2)]), s)

    def _ph(m):
        txt = m.group(1)
        n = (ph_sups or {}).get(txt.strip())
        if n:
            return '<span class="ph">%s<sup>%d</sup></span>' % (txt, n)
        return '<span class="ph">%s</span>' % txt

    s = re.sub(r"\(\((.+?)\)\)", _ph, s)
    return s

# ---------- 词汇卡 ----------
def card_html(c, mode):
    n = NUM[c["id"]]
    ipa = ('<span class="ipa">%s</span>' % esc(c["ipa"])) if c["ipa"] else ""
    tag = ('<span class="tag">%s</span>' % esc(c["tag"])) if (mode == "b" and c.get("tag")) else ""
    extra = ""
    if mode == "b":
        ex = c.get("extra") or ""
        if c.get("syn"):
            ex = (ex + "　近义 " + c["syn"]) if ex else ("近义 " + c["syn"])
        if ex:
            extra = '<div class="cextra">%s</div>' % esc(ex)
    line2 = c.get("note") or c.get("col") or ""
    if mode == "b" and c.get("col") and c.get("note") and c["col"] not in c["note"]:
        line2 = c["note"] + " ｜ " + c["col"]
    syn = ""
    return (
        '<div class="card">'
        '<div class="chead"><span class="cnum">%d</span><b>%s</b>%s<i>%s</i>%s</div>'
        '<div class="cmean">%s</div>%s'
        '<div class="cnote">%s</div>%s'
        '</div>'
    ) % (n, esc(c["word"]), ipa, esc(c["pos"]), tag,
         esc(c["mean"]), extra, esc(line2), syn)

def ex_list(cards):
    lines = []
    for c in cards:
        lines.append('<div class="exline"><span class="cnum">%d</span>'
                     '<span class="exen">%s</span><span class="exzh">%s</span></div>'
                     % (NUM[c["id"]], esc(c["ex_en"]), esc(c["ex_zh"])))
    return '<div class="exs"><div class="exhead">例句</div>%s</div>' % "".join(lines)

def phrase_strip(cards):
    ph = [c for c in cards if c["pos"] == "phr."]
    if not ph:
        return ""
    lines = []
    for c in ph:
        col = ('<span class="pcol">%s</span>' % esc(c["col"])) if c.get("col") else ""
        lines.append('<div class="pline"><span class="cnum">%d</span><b>%s</b> %s%s</div>'
                     % (NUM[c["id"]], esc(c["word"]), esc(c["mean"]), col))
    return '<div class="pstrip"><div class="phead">短语</div>%s</div>' % "".join(lines)

# ---------- 行 ----------
def title_row(mode):
    m = C.META
    brand = "外刊精读" if mode != "b" else "外刊精读 · 超越版"
    left = (
        '<div class="brandline"><span class="brand">%s</span><span class="src">%s</span></div>'
        '<div class="t1">%s</div><div class="tz">%s</div>'
        '<div class="t2">%s</div><div class="t2z">%s</div>'
        '<div class="stand">%s<br><span class="standz">%s</span></div>'
        '<img class="photo" src="file:///%s">'
        '<div class="cap">WHSmith 门店场景 · 示意图（AI 生成）</div>'
    ) % (brand, esc(m["source"]), esc(m["title_en"]), esc(m["title_zh"]),
         esc(m["subtitle_en"]), esc(m["subtitle_zh"]),
         esc(m["standfirst_en"]), esc(m["standfirst_zh"]), PHOTO)
    tcards = "".join(card_html(c, mode) for c in C.TITLE_CARDS)
    left += ex_list(C.TITLE_CARDS)
    right = (
        '<div class="intro"><div class="ihead">导读</div><div class="ibody">%s</div>'
        '<div class="imeta">全文 %d 词 · 9 段 · 注释 %d 条</div></div>'
        '<div class="rlabel">标题词汇</div>%s'
    ) % (esc(m["intro"]), m["word_count"], C.VOCAB_COUNT, tcards)
    return row("r_title", left, right)

# 无 [[id]] 标记的卡（短语/变形词）按特征子串定位所在句
LOC = {
    "p1_style": "styles itself", "p2_realterms": "in real terms", "p2_upforsale": "up for sale",
    "p3_tipinto": "tipped it into", "p3_yoy": "year on year", "p4_pileup": "piled up",
    "p4_oflate": "of late", "p5_underway": "under way", "p6_soar": "soaring",
    "p6_thelike": "the like", "p6_string": "a string of", "p7_pp": "percentage points",
    "p8_payoff": "pay off", "p8_rollout": "rolled out", "p8_tickup": "ticked up",
    "p9_takeover": "took over",
}

def partition(w, k):
    """连续 k 段划分，最小化最大段和；返回切分点列表"""
    n = len(w)
    pre = [0]
    for x in w:
        pre.append(pre[-1] + x)
    # dp[i][j] = 前 i 项分 j 段的最小最大段和
    INF = float("inf")
    dp = [[INF] * (k + 1) for _ in range(n + 1)]
    cut = [[0] * (k + 1) for _ in range(n + 1)]
    dp[0][0] = 0
    for i in range(1, n + 1):
        for j in range(1, min(k, i) + 1):
            for t in range(j - 1, i):
                v = max(dp[t][j - 1], pre[i] - pre[t])
                if v < dp[i][j]:
                    dp[i][j] = v; cut[i][j] = t
    cuts, i, j = [], n, k
    while j > 0:
        t = cut[i][j]; cuts.append(t); i, j = t, j - 1
    return sorted(cuts)

def split_para(p, max_chunks=4, threshold=75):
    sents = re.split(r"(?<=[.!?])\s+", p["en"])
    if len(sents) < 2:
        return [(sents, p["cards"])]
    assign = [[] for _ in sents]
    for c in p["cards"]:
        idx = None
        for i, s in enumerate(sents):
            if ("|%s]]" % c["id"]) in s or (c["id"] in LOC and LOC[c["id"]] in s):
                idx = i; break
        if idx is None:
            idx = len(sents) - 1
        assign[idx].append(c)
    w = [len(s) / 10.0 + 14 * len(a) for s, a in zip(sents, assign)]
    best = None
    for k in range(2, min(max_chunks, len(sents)) + 1):
        cuts = partition(w, k)
        mx = max(sum(w[a:b]) for a, b in zip([0] + cuts, cuts + [len(sents)]))
        if best is None or mx < best[0]:
            best = (mx, cuts)
        if mx <= threshold:
            break
    cuts = [t for t in best[1] if t > 0]
    bounds = [0] + cuts + [len(sents)]
    return [(sents[a:b], [c for aa in assign[a:b] for c in aa]) for a, b in zip(bounds, bounds[1:])]

def para_rows(p, mode, lay=None):
    n = p["n"]
    tag = '<span class="ptag">%s</span>' % esc(PARA_TAGS[n]) if mode == "b" else ""
    lay = lay or {}
    chunks = split_para(p, lay.get("maxchunks", 4), lay.get("chunk_threshold", 75))
    out = []
    for ci, (sents, cards) in enumerate(chunks):
        head = ('<div class="phead"><span class="pnum">¶ %d</span>%s</div>' % (n, tag)) if ci == 0 else \
               ('<div class="phead"><span class="pnum cont">¶ %d · 续</span></div>' % n)
        dc = ' dropcap' if (n == 1 and ci == 0) else ''
        left = head + '<div class="en%s">%s</div>' % (dc, en_markup(" ".join(sents)))
        words = [c for c in cards if c["pos"] != "phr."]
        lab = "第 %d 段 · 词汇" % n if ci == 0 else "第 %d 段 · 词汇（续）" % n
        right = '<div class="rlabel">%s</div>%s%s' % (lab, "".join(card_html(c, mode) for c in words), phrase_strip(cards))
        rid = "r_p%d%s" % (n, chr(ord("a") + ci) if len(chunks) > 1 else "")
        out.append(row(rid, left, right))
    exs = "".join(
        '<div class="exline"><span class="cnum">%d</span><span class="exen">%s</span><span class="exzh">%s</span></div>'
        % (NUM[c["id"]], esc(c["ex_en"]), esc(c["ex_zh"])) for c in p["cards"])
    out.append(row("r_p%dt" % n,
                   '<div class="trans"><div class="tlab">¶ %d · 译文</div><div class="tzh">%s</div>'
                   '<div class="lnote"><b>语言点</b>%s</div></div>' % (n, esc(p["zh"]), esc(C.LEFT_NOTES[n])),
                   full=True))
    out.append(row("r_p%de" % n,
                   '<div class="exwrap"><div class="exhead">¶ %d · 例句</div><div class="exgrid">%s</div></div>' % (n, exs),
                   full=True))
    return out

PARA_TAGS = {1: "叙事开场", 2: "转折·转型", 3: "数据暴雷", 4: "归因·收购", 5: "归因·会计",
             6: "归因·战争", 7: "归因·租金", 8: "转机微光", 9: "结语·韧性"}

def row(rid, left, right=None, full=False):
    if full:
        return '<div class="row full" id="%s"><div class="colF">%s</div></div>' % (rid, left)
    return '<div class="row" id="%s"><div class="colL">%s</div><div class="colR">%s</div></div>' % (rid, left, right)

# ---------- 学习块（整宽行） ----------
def sec_head(t, sub=""):
    s = '<div class="sechead"><span class="sect">%s</span>' % esc(t)
    if sub:
        s += '<span class="secsub">%s</span>' % esc(sub)
    return s + '</div>'

def summary_block():
    out = []
    for i in range(0, 9, 3):
        items = "".join('<div class="sumline">%s</div>' % esc(s) for s in C.PARA_SUMMARY[i:i + 3])
        head = sec_head("段落大意", "Structure") if i == 0 else ""
        out.append(row("r_sum%d" % (i // 3 + 1), head + '<div class="sumbox">%s</div>' % items, full=True))
    return out

def background_block():
    out = []
    for i, (t, b) in enumerate(C.BACKGROUND):
        head = sec_head("背景知识", "Context") if i == 0 else ""
        out.append(row("r_bg%d" % (i + 1), head + '<div class="bgitem"><b>%s</b><span>%s</span></div>' % (esc(t), esc(b)), full=True))
    return out

def writing_block():
    out = []
    for i, (t, b, tip) in enumerate(C.WRITING):
        head = sec_head("写作技巧", "Craft") if i == 0 else ""
        out.append(row("r_wr%d" % (i + 1), head + '<div class="writem"><b>%s</b><span>%s</span><div class="wrtip">迁移：%s</div></div>' % (esc(t), esc(b), esc(tip)), full=True))
    return out

DISCUSSION = [
    "WHSmith 的困境中，哪些是外部冲击（战争、疫情），哪些是自身决策失误？哪一类更致命？",
    "如果你是新帅 Leo Quinn，会优先关店止血，还是继续投资一站式门店？为什么？",
    "从驿站马车到蒸汽火车再到航空时代，老企业靠什么穿越周期？举一个你熟悉的例子。",
]

def discussion_block():
    items = "".join('<div class="dq">%d. %s</div>' % (i + 1, esc(q)) for i, q in enumerate(DISCUSSION))
    return row("r_disc", sec_head("思辨讨论", "Think & Speak") + items, full=True)

FLOW = [("1792", "卖报起家"), ("2000s", "高街衰落"), ("2018", "北美并购"),
        ("2025-26", "四重暴雷"), ("Now", "新帅重置")]

def flow_block():
    nodes = []
    for i, (t, s) in enumerate(FLOW):
        if i:
            nodes.append('<span class="farrow">→</span>')
        nodes.append('<span class="fnode"><b>%s</b>%s</span>' % (esc(t), esc(s)))
    return row("r_flow", sec_head("全文脉络", "Timeline") + '<div class="flow">%s</div>' % "".join(nodes), full=True)

def quiz_block():
    q = C.QUIZ
    bank = " ".join('<span class="bw">%s</span>' % esc(w) for w in q["bank"])
    def qi(i, t):
        return '<div class="qi">%d. %s</div>' % (i + 1, esc(t).replace("______", '<span class="blank"></span>'))
    first = "".join(qi(i, t) for i, (t, a) in enumerate(q["items"][:5]))
    second = "".join(qi(i + 5, t) for i, (t, a) in enumerate(q["items"][5:]))
    ans = " · ".join("%d %s" % (i + 1, a) for i, (t, a) in enumerate(q["items"]))
    return [
        row("r_quiz1", sec_head("词汇自测", "Cloze") + '<div class="bank">%s</div>%s' % (bank, first), full=True),
        row("r_quiz2", second + '<div class="ans">答案：%s</div>' % esc(ans), full=True),
    ]

def sent_block(s):
    _rmap = {"主语": "S", "谓语": "V", "宾语": "O", "状语": "ADV", "定语": "ATT",
             "插入": "PAREN", "补语": "C", "表语": "C"}
    def _color(r):
        return C.ROLE_COLORS.get(_rmap.get(r, r))
    segs = "".join(
        ('<span style="color:%s;font-weight:700">%s</span>' % (_color(r), esc(t)))
        if _color(r) else esc(t) for r, t in s["segs"])
    pts = "".join('<div class="sp"><b style="color:%s">%s</b>%s</div>'
                  % (C.ROLE_COLORS.get({"主语": "S", "谓语": "V", "宾语": "O", "状语": "ADV",
                                        "定语": "ATT", "插入": "PAREN", "补语": "C"}.get(k, ""), "#333"),
                     esc(k), esc(v)) for k, v in s["points"])
    return [row("r_sent%d" % s["no"],
                '<div class="senthead">长难句 %d</div>'
                '<div class="sent">%s</div><div class="sentzh">%s</div>'
                % (s["no"], segs, esc(s["zh"])), full=True),
            row("r_sent%dp" % s["no"], pts, full=True)]

def legend_block():
    chips = "".join('<span class="lg" style="color:%s">■ %s</span>' % (col, C.ROLE_NAMES[k])
                    for k, col in C.ROLE_COLORS.items())
    return row("r_legend", '<div class="legend">%s</div>' % chips, full=True)

# ---------- CSS ----------
def css(mode):
    if mode == "a":
        navy, accent, cardbg, cardbd, blue = "#1f3864", "#c0392b", "#eef4fb", "#2f6fb0", "#1a5fb4"
        enpt, enlh, zhpt, zhlh = "10.6pt", "1.62", "9.5pt", "1.6"
        topbar = ""
    else:
        navy, accent, cardbg, cardbd, blue = "#12263f", "#b3402a", "#f4f7fa", "#c9a227", "#12263f"
        enpt, enlh, zhpt, zhlh = "10.6pt", "1.6", "9.6pt", "1.6"
        topbar = ".brand{letter-spacing:.22em;font-size:11.5pt}\n.card{padding:.8mm 1.6mm;margin-bottom:.8mm}\n.cmean{font-size:7.5pt}\n.cextra{font-size:6.8pt;line-height:1.25}\n.cnote{font-size:6.9pt}\n.chead b{font-size:9pt}"
    return """
*{margin:0;padding:0;box-sizing:border-box}
@page{size:A4;margin:0}
html,body{background:#fff}
body{font-family:'Noto Sans SC',sans-serif;color:#222;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.page{width:210mm;height:297mm;position:relative;overflow:hidden;page-break-after:always;background:#fff}
.page:last-child{page-break-after:auto}
.body{position:absolute;top:10mm;left:14mm;right:14mm;bottom:12mm}
.row{display:flex;gap:6mm;align-items:flex-start;margin-bottom:3.5mm}
.row.full{display:block}
.colL{width:104mm;flex:none}
.colR{width:72mm;flex:none}
.colF{width:182mm}
.brandline{display:flex;justify-content:space-between;align-items:baseline;border-bottom:2.2pt solid %(navy)s;padding-bottom:1.6mm;margin-bottom:3mm}
.brand{font-family:'Source Han Serif SC','Noto Serif SC',serif;font-weight:900;font-size:13pt;color:%(navy)s;letter-spacing:.2em}
.src{font-size:7.5pt;color:#667}
.t1{font-family:Georgia,'Noto Serif SC',serif;font-weight:700;font-size:16.5pt;color:%(navy)s;line-height:1.2}
.tz{font-family:'Source Han Serif SC','Noto Serif SC',serif;font-weight:900;font-size:12pt;color:%(accent)s;margin:1mm 0 2mm}
.t2{font-family:Georgia,serif;font-style:italic;font-size:9.6pt;color:#333;line-height:1.4}
.t2z{font-size:8.8pt;color:#555;margin:.6mm 0 1.6mm}
.stand{font-size:8.8pt;color:%(blue)s;line-height:1.5;border-left:2.5pt solid %(accent)s;padding-left:2.4mm;margin-bottom:2.6mm}
.standz{color:#555;font-size:8.4pt}
.photo{width:104mm;height:40mm;object-fit:cover;border-radius:1.2mm;display:block}
.cap{font-size:7pt;color:#889;margin-top:1mm}
.intro{background:%(cardbg)s;border:1pt solid %(cardbd)s;border-radius:1.6mm;padding:2.2mm 2.6mm;margin-bottom:2.4mm}
.ihead{font-weight:700;font-size:9pt;color:%(navy)s;margin-bottom:1mm}
.ibody{font-size:8pt;line-height:1.55;color:#333;text-align:justify}
.imeta{font-size:7.2pt;color:#667;margin-top:1.2mm;border-top:.6pt dashed %(cardbd)s;padding-top:1mm}
.rlabel{font-size:8pt;font-weight:700;color:%(navy)s;letter-spacing:.15em;margin:0 0 1.4mm;border-bottom:.8pt solid %(cardbd)s;padding-bottom:.8mm}
.phead{display:flex;align-items:center;gap:2mm;margin-bottom:1.4mm}
.pnum{font-family:Georgia,serif;font-weight:700;font-size:10pt;color:#fff;background:%(navy)s;border-radius:1mm;padding:.4mm 2mm}
.pnum.cont{background:#8a93a6;font-size:8.6pt}
.ptag{font-size:7.4pt;color:%(accent)s;border:.7pt solid %(accent)s;border-radius:3mm;padding:.2mm 2mm}
.en{font-family:Georgia,'Noto Serif SC',serif;font-size:%(enpt)s;line-height:%(enlh)s;color:#1a1a1a;text-align:justify}
.en.dropcap::first-letter{font-size:26pt;font-weight:700;color:%(accent)s;float:left;line-height:1;padding:.6mm 1.4mm 0 0}
.zh{font-size:%(zhpt)s;line-height:%(zhlh)s;color:#444;text-align:justify;margin-top:1.8mm;padding-top:1.6mm;border-top:.6pt dashed #bbc}
.w{color:%(accent)s;font-weight:700}
.w sup{font-size:6.5pt;color:%(blue)s;margin-left:.3mm}
.ph{font-weight:700;border-bottom:1pt solid %(blue)s}
.lnote{margin-top:1.8mm;background:#f6f3ea;border-left:2.2pt solid %(accent)s;padding:1.4mm 2mm;font-size:7.8pt;line-height:1.5;color:#555}
.lnote b{color:%(accent)s;margin-right:1.4mm;font-size:7.4pt}
.card{background:%(cardbg)s;border:.8pt solid %(cardbd)s;border-left:2.2pt solid %(cardbd)s;border-radius:1.2mm;padding:1mm 1.8mm;margin-bottom:1mm}
.chead{font-size:8.6pt;line-height:1.28;color:%(navy)s}
.chead b{font-family:Georgia,serif;font-size:9.2pt}
.cnum{display:inline-block;min-width:3.6mm;text-align:center;background:%(accent)s;color:#fff;border-radius:.8mm;font-size:6.8pt;font-weight:700;padding:.2mm .6mm;margin-right:1.2mm;vertical-align:.3mm}
.ipa{color:#667;font-size:7.4pt;margin-left:1.2mm}
.chead i{font-style:normal;color:#667;font-size:7.4pt;margin-left:1.2mm}
.tag{float:right;font-size:6.4pt;color:%(blue)s;border:.6pt solid %(blue)s;border-radius:2.4mm;padding:0 1.4mm}
.cmean{font-size:7.7pt;line-height:1.3;color:#222;margin-top:.4mm}
.cextra{font-size:7pt;line-height:1.28;color:#556;margin-top:.3mm}
.cnote{font-size:7.1pt;line-height:1.3;color:%(blue)s;margin-top:.3mm}
.csyn{font-size:6.9pt;color:#667;margin-top:.2mm}
.exs{margin-top:1.6mm;background:#fbfaf7;border:.6pt solid #e2ddd2;border-radius:1.2mm;padding:1.2mm 2mm}
.exhead{font-size:7.4pt;font-weight:700;color:%(navy)s;letter-spacing:.2em;margin:1.2mm 0 .7mm}
.exline{font-size:6.9pt;line-height:1.42;color:#333;margin-bottom:.4mm;break-inside:avoid}
.exline:last-child{margin-bottom:0}
.exen{font-family:Georgia,serif}
.exzh{color:#778;margin-left:1.6mm}
.trans{background:#fbfaf7;border:.7pt solid #e2ddd2;border-left:2.2pt solid %(accent)s;border-radius:1.4mm;padding:1.8mm 2.6mm}
.tlab{font-size:8pt;font-weight:700;color:%(navy)s;letter-spacing:.15em;margin-bottom:1mm}
.tzh{font-size:9.2pt;line-height:1.6;color:#444;text-align:justify}
.exgrid{column-count:2;column-gap:7mm}
.exwrap{background:#fbfaf7;border:.7pt solid #e2ddd2;border-radius:1.4mm;padding:1.4mm 2.6mm}
.exwrap .exhead{margin:0 0 .8mm}
.lnote{margin-top:1.6mm;background:#f6f3ea;border-left:2.2pt solid %(accent)s;padding:1.2mm 2mm;font-size:7.6pt;line-height:1.45;color:#555}
.pstrip{background:#fff;border:.8pt dashed %(cardbd)s;border-radius:1.2mm;padding:1.2mm 2mm;margin-top:.4mm}
.phead{font-size:7.6pt;font-weight:700;color:%(navy)s;letter-spacing:.2em;margin-bottom:.8mm}
.pline{font-size:7.4pt;line-height:1.4;color:#333;margin-bottom:.6mm}
.pline b{font-family:Georgia,serif;color:%(navy)s}
.pcol{color:#667;font-size:7pt}
.pcol::before{content:"｜";color:#aab;margin:0 1.2mm}
.sechead{display:flex;align-items:baseline;gap:2.4mm;border-bottom:1.6pt solid %(navy)s;padding-bottom:1.2mm;margin-bottom:2.2mm}
.sect{font-family:'Source Han Serif SC','Noto Serif SC',serif;font-weight:900;font-size:12pt;color:%(navy)s}
.secsub{font-family:Georgia,serif;font-style:italic;font-size:8.4pt;color:#889}
.sumbox{background:%(cardbg)s;border-radius:1.6mm;padding:2.4mm 3mm}
.sumline{font-size:8.6pt;line-height:1.62;color:#333;padding:.7mm 0;border-bottom:.5pt dotted %(cardbd)s}
.sumline:last-child{border-bottom:none}
.bgitem,.writem{margin-bottom:2.2mm;font-size:8.6pt;line-height:1.6;color:#333;text-align:justify}
.bgitem b,.writem b{display:block;color:%(navy)s;font-size:9.2pt;margin-bottom:.5mm}
.wrtip{font-size:8pt;color:%(accent)s;margin-top:.6mm}
.flow{display:flex;align-items:center;gap:1.6mm;flex-wrap:wrap}
.fnode{background:%(cardbg)s;border:.8pt solid %(cardbd)s;border-radius:1.4mm;padding:1.6mm 2.4mm;font-size:8pt;color:#445;text-align:center}
.fnode b{display:block;font-family:Georgia,serif;color:%(navy)s;font-size:9pt}
.farrow{color:%(accent)s;font-weight:700}
.dq{font-size:8.8pt;line-height:1.6;color:#333;margin-bottom:1.6mm}
.bank{background:%(cardbg)s;border-radius:1.4mm;padding:1.8mm 2.4mm;margin-bottom:2mm;font-size:8.4pt;line-height:1.8}
.bw{display:inline-block;border:.7pt solid %(cardbd)s;border-radius:1mm;padding:0 1.8mm;margin:.4mm .8mm;font-family:Georgia,serif;color:%(navy)s}
.qi{font-size:8.6pt;line-height:1.7;color:#333;font-family:Georgia,'Noto Sans SC',serif;margin-bottom:.8mm}
.blank{display:inline-block;width:16mm;border-bottom:.9pt solid %(accent)s}
.ans{font-size:7.6pt;color:#667;margin-top:1.4mm;border-top:.6pt dashed #bbc;padding-top:1mm}
.senthead{font-weight:900;font-family:'Source Han Serif SC','Noto Serif SC',serif;font-size:10.5pt;color:%(navy)s;margin-bottom:1.4mm}
.sentsrc{font-size:7.6pt;color:#889;font-weight:400;margin-left:2mm}
.sent{font-family:Georgia,serif;font-size:10.4pt;line-height:1.85;background:%(cardbg)s;border-radius:1.4mm;padding:2.2mm 2.8mm;text-align:justify}
.sentzh{font-family:Georgia,'Noto Serif SC',serif;font-size:9.2pt;line-height:1.75;color:#334e68;margin:1.6mm 0 1.6mm;border-left:2pt solid #b03a42;padding-left:2.6mm}
.sp{font-size:8.2pt;line-height:1.55;color:#333;margin-bottom:.8mm}
.sp b{margin-right:1.6mm}
.legend{font-size:8pt;display:flex;gap:3.4mm;flex-wrap:wrap;margin-bottom:1mm}
.foot{position:absolute;left:14mm;right:14mm;bottom:5mm;display:flex;justify-content:space-between;font-size:7pt;color:#889;border-top:.6pt solid #ccd;padding-top:1.2mm}
%(topbar)s
""" % dict(navy=navy, accent=accent, cardbg=cardbg, cardbd=cardbd, blue=blue,
           enpt=enpt, enlh=enlh, zhpt=zhpt, zhlh=zhlh, topbar=topbar)

# ---------- A 版迭代版式（v2/v3/v4） ----------
BASE_COLORS = {"#1f3864": "navy", "#c0392b": "accent", "#eef4fb": "cardbg",
               "#2f6fb0": "cardbd", "#1a5fb4": "blue"}

LAYOUTS = {
    "a2": dict(label="v2 紧凑版", navy="#1f3864", accent="#c0392b", cardbg="#eef4fb",
               cardbd="#2f6fb0", blue="#1a5fb4",
               enpt="10.1pt", enlh="1.5", zhpt="9.0pt", zhlh="1.46",
               top=8.5, sides=12.5, bottom=10.5, colL=106, colR=75, colgap=5, photo=32,
               gap=2.6, cardpad=".8mm 1.5mm", cardmb=".65mm",
               chead="8.3pt", cheadb="8.9pt", cmean="7.4pt", cextra="6.7pt", cnote="6.8pt",
               expt="6.6pt", exlh="1.34", maxchunks=5, chunk_threshold=68, spread=4.5,
               extra_css=".sechead{border-bottom-width:2.2pt}\n.rlabel{border-bottom-width:1.1pt}"),
    "a3": dict(label="v3 均衡版", navy="#1f3864", accent="#b3402a", cardbg="#f1f6fb",
               cardbd="#3c78b5", blue="#1a5fb4",
               enpt="10.05pt", enlh="1.485", zhpt="8.95pt", zhlh="1.455",
               top=8.5, sides=12.5, bottom=10.5, colL=106, colR=75, colgap=5, photo=30,
               gap=2.55, cardpad=".75mm 1.45mm", cardmb=".6mm",
               chead="8.2pt", cheadb="8.8pt", cmean="7.3pt", cextra="6.6pt", cnote="6.7pt",
               expt="6.5pt", exlh="1.32", maxchunks=5, chunk_threshold=68, spread=4.2,
               extra_css=(".sechead{background:#f1f6fb;border:none;border-left:3pt solid #b3402a;"
                          "padding:1mm 2mm;border-radius:1.2mm}\n"
                          ".rlabel{border-bottom-width:1.2pt}\n"
                          ".foot{border-top:1pt solid #1f3864;padding-top:1mm}\n")),
    "a4": dict(label="v4 精品版", navy="#16294d", accent="#a8402c", cardbg="#f3f7fb",
               cardbd="#9db4cc", blue="#16294d",
               enpt="9.9pt", enlh="1.46", zhpt="8.8pt", zhlh="1.43",
               top=8, sides=12.5, bottom=10, colL=106, colR=75, colgap=5, photo=28,
               gap=2.4, cardpad=".7mm 1.4mm", cardmb=".55mm",
               chead="8.1pt", cheadb="8.7pt", cmean="7.2pt", cextra="6.5pt", cnote="6.6pt",
               expt="6.4pt", exlh="1.3", maxchunks=6, chunk_threshold=60, spread=3.5,
               extra_css=(".sechead{background:#f3f7fb;border-bottom:2pt solid #16294d;"
                          "padding:1.2mm 2.2mm;border-radius:1.6mm}\n"
                          ".sect{font-size:12.5pt}\n.card{border-left-width:2.6pt}\n"
                          ".rlabel{letter-spacing:.2em;border-bottom:1pt solid #a8402c}\n"
                          ".foot{border-top:1pt solid #16294d}\n.brand{letter-spacing:.26em}\n")),
    "a5": dict(label="v5 精品优化版", struct="para", navy="#16294d", accent="#a8402c",
               cardbg="#f3f7fb", cardbd="#9db4cc", blue="#16294d",
               enpt="9.8pt", enlh="1.44", zhpt="8.7pt", zhlh="1.4",
               top=9, sides=12.5, bottom=10, colL=120, colR=60, colgap=5, photo=26,
               gap=1.4, cardpad=".7mm 1.4mm", cardmb=".55mm",
               chead="8.1pt", cheadb="8.7pt", cmean="7.2pt", cextra="6.5pt", cnote="6.6pt",
               expt="6.6pt", exlh="1.32", maxchunks=1, chunk_threshold=0, spread=3.5,
               extra_css="""
.enblock{margin-bottom:1mm}
.enblock .en{display:block;margin-top:.5mm}
.pnum2{display:inline-block;background:#16294d;color:#fff;font-family:Georgia,serif;font-weight:700;
  font-size:8pt;border-radius:.8mm;padding:0 1.4mm;margin-right:1.6mm;vertical-align:.3mm}
.phblock{margin-top:.8mm;background:#f3f7fb;border-left:2pt solid #9db4cc;padding:.7mm 1.4mm}
.phlbl{font-size:6.8pt;font-weight:700;color:#16294d;margin-right:1.2mm}
.phline{font-size:6.9pt;line-height:1.35;color:#333}
.phline b{font-family:Georgia,serif;color:#16294d}
.phline .pcol{color:#667;font-size:6.6pt}
.zhblock{margin-top:1mm;border-left:2.2pt solid #a8402c;padding:.4mm 0 .4mm 1.8mm}
.zlbl{font-size:6.8pt;font-weight:700;color:#a8402c;margin-right:1mm}
.tzh2{font-size:8.7pt;line-height:1.42;color:#444;text-align:justify}
.lpblock{margin-top:.6mm;font-size:6.8pt;line-height:1.32;color:#667}
.llbl{font-weight:700;color:#16294d;margin-right:.8mm}
.exblock{margin-top:.8mm;background:#fbfaf7;border:.5pt solid #e2ddd2;border-radius:1mm;padding:.6mm 1.4mm}
.exlbl{font-size:6.6pt;font-weight:700;color:#16294d;letter-spacing:.12em;margin-right:1mm}
.exl{font-size:6.6pt;line-height:1.32;color:#333;margin:.2mm 0}
.vitem{padding:.5mm 0;border-bottom:.4pt dotted #c9d3de;font-size:7pt;line-height:1.28}
.vitem:last-child{border-bottom:none}
.vitem .cnum{min-width:3.2mm;font-size:6.4pt;padding:.1mm .5mm}
.vitem b{font-family:Georgia,serif;color:#16294d;font-size:7.6pt}
.vitem .ipa{color:#667;font-size:6.6pt;margin-left:.6mm}
.vpos{color:#667;font-size:6.6pt;margin-left:.6mm}
.vmean{color:#222;margin-top:.1mm}
.vnote{color:#556;font-size:6.5pt;margin-top:.1mm}
.rlabel{font-size:7.2pt;margin-bottom:.8mm;padding-bottom:.5mm}
.tzh2{font-size:8.2pt;line-height:1.34}
.exl{font-size:6.2pt;line-height:1.26}
.exblock{padding:.4mm 1.3mm;margin-top:.5mm}
.zhblock{margin-top:.7mm}
.lpblock{margin-top:.4mm}
"""),
}

LAYOUTS["a6"] = dict(LAYOUTS["a5"])
LAYOUTS["a6"].update(
    label="v6 精品优化版", struct="chunk", maxchunks=3, chunk_threshold=95,
    gap=1.7, photo=24,
    extra_css=LAYOUTS["a5"]["extra_css"] +
    "\n.leftonly{width:120mm}\n.enblock{margin-bottom:.6mm}\n.rlabel{margin-bottom:.5mm}\n"
    ".tzh2{font-size:8.4pt;line-height:1.37}\n.exblock{padding:.5mm 1.4mm;margin-top:.5mm}\n"
    ".exl{font-size:6.4pt;line-height:1.28}\n.lpblock{margin-top:.4mm}\n")

LAYOUTS["a7"] = dict(LAYOUTS["a5"])
LAYOUTS["a7"].update(
    label="v7 精品优化版", struct="chunk_tail", maxchunks=3, chunk_threshold=100,
    gap=1.7, photo=26, colL=124, colR=56,
    extra_css=LAYOUTS["a5"]["extra_css"] +
    "\n.vitem{padding:.3mm 0;font-size:6.7pt;line-height:1.22}\n"
    ".vitem b{font-size:7.2pt}\n.vnote{font-size:6.2pt}\n"
    ".rlabel{font-size:6.9pt;margin-bottom:.4mm}\n")

LAYOUTS["a8"] = dict(LAYOUTS["a5"])
LAYOUTS["a8"].update(label="v8 精品优化版", struct="core_tail", gap=2.0, photo=26)

LAYOUTS["a9"] = dict(LAYOUTS["a5"])
LAYOUTS["a9"].update(
    label="v9 精品优化版", struct="para3", gap=1.4, photo=20, colL=118, colR=62,
    enpt="9.3pt", enlh="1.36", zhpt="8.2pt", zhlh="1.32",
    extra_css=LAYOUTS["a5"]["extra_css"] + """
.enblock{border-top:.6pt solid #dbe3ec;padding-top:1mm;margin-bottom:.5mm}
.zhblock{border-left:2.2pt solid #a8402c;padding:.3mm 0 .3mm 1.5mm;margin-top:.6mm}
.zhblock .tzh2{font-size:8.2pt;line-height:1.32;color:#444}
.lpblock{font-size:6.3pt;line-height:1.26;color:#667;margin-top:.3mm}
.phblock{background:#f4f8fc;border-left:2pt solid #9db4cc;padding:.45mm 1.1mm;margin-top:.5mm}
.phline{font-size:6.6pt;line-height:1.28;color:#333;margin:.15mm 0}
.phex{margin-left:3.2mm;font-size:6pt;line-height:1.2;color:#667}
.vex{margin:.1mm 0 0 2.8mm;font-size:5.4pt;line-height:1.16;color:#556}
.vitem{padding:.3mm 0;border-bottom:.4pt dotted #d3dbe5;font-size:6.4pt;line-height:1.2}
.vitem b{font-size:7pt}
.vmean{font-size:6.6pt}
.vnote{font-size:6pt}
.t1{font-size:14.5pt}.tz{font-size:10.5pt}
""")

LAYOUTS["a10"] = dict(LAYOUTS["a9"])
LAYOUTS["a10"].update(
    label="v10 精品优化版", struct="para4", gap=1.0, photo=14, colL=106, colR=74,
    top=9, bottom=10, safety=2.0,
    enpt="8.5pt", enlh="1.27", zhpt="7.6pt", zhlh="1.25",
    extra_css=LAYOUTS["a9"]["extra_css"] + """
.vw{color:#1a5fb4}
.vnum{color:#c0392b;font-size:5.8pt;font-weight:700;vertical-align:super;margin-left:.2mm}
.vitem{padding:.55mm 0;border-bottom:.4pt dotted #d5dde7;font-size:6.8pt;line-height:1.28}
.vitem .ipa{color:#667;font-size:6.3pt;margin-left:1mm}
.vpos{color:#889;font-size:6.3pt;margin-left:.8mm}
.vmean{color:#222;margin-top:.15mm}
.vextra{color:#556;font-size:6.1pt;line-height:1.24;margin-top:.1mm}
.vsyn{color:#2f6fb0;font-size:6.2pt;line-height:1.24;margin-top:.1mm}
.vcol{color:#2f6fb0;font-size:6.2pt;line-height:1.24;margin-top:.1mm}
.vsc{color:#2f6fb0;font-size:6.1pt;line-height:1.22;margin-top:.1mm}
.vex{margin:.15mm 0 0 0;font-size:5.8pt;line-height:1.2;color:#556}
.plabel{text-align:center;font-size:6.9pt;color:#667;letter-spacing:.25em;
  border-bottom:.5pt dashed #cbd6e2;padding-bottom:.5mm;margin-bottom:.8mm}
.w sup{color:#c0392b}
.ph sup{color:#c0392b;font-size:6pt}
.vextra{font-size:5.6pt;line-height:1.16}
.vex{font-size:5.2pt;line-height:1.14}
.vitem{font-size:6.2pt;line-height:1.18}
.vmean{font-size:6.2pt}
.vsc{font-size:5.8pt;line-height:1.18}
.t1{font-size:12pt}
.ibody{font-size:7pt;line-height:1.4}
.ihead{font-size:8pt}
.imeta{font-size:6.6pt}
""")

LAYOUTS["a11"] = dict(LAYOUTS["a10"])
LAYOUTS["a11"].update(
    label="v11 精品优化版", struct="para5", gap=1.4, photo=30, colL=102, colR=78,
    top=9, bottom=10, safety=2.5,
    enpt="9.4pt", enlh="1.34", zhpt="8.4pt", zhlh="1.32",
    extra_css=LAYOUTS["a10"]["extra_css"] + """
.vitem{background:#f5f9ff;border-left:2pt solid #cfe0f2;border-bottom:none;
  padding:.7mm 1.2mm .7mm 1.5mm;margin-bottom:.5mm;font-size:7.6pt;line-height:1.34}
.vitem:nth-child(even){background:#eef5fd}
.vw{font-size:8.4pt}
.vnum{font-size:7pt}
.vitem .ipa{font-size:7.2pt;color:#5b6b7f}
.vpos{font-size:7.2pt;color:#7a8899}
.vmean{font-size:7.5pt;color:#26323f}
.vsc{font-size:7pt;color:#2f6fb0}
.vex{font-size:7pt;color:#5a6b7c}
.vex .exen{color:#1f5fa8;font-style:italic}
.zhblock .tzh2{font-size:8.8pt;line-height:1.38}
.poly{background:#f7faff;border-left:2.5pt solid #1f5fa8;padding:1.2mm 1.8mm;
  margin-bottom:1.6mm;font-size:8pt;line-height:1.5;color:#333}
.polyw{color:#1a5fb4;font-size:9pt}
.polyc{color:#778;font-size:7.6pt;margin-left:1.6mm}
.parrow{color:#c0392b;margin:0 1.2mm}
.polyh{color:#1a5fb4}
.polynote{color:#445;font-size:7.6pt;margin:.4mm 0}
.polyex{font-size:7.4pt;color:#556}
.polyex .exen{font-family:Georgia,serif;font-style:italic;color:#1f5fa8}
.reuse{background:#fff;border-left:2.5pt solid #c0392b;padding:1.2mm 1.8mm;margin-bottom:1.6mm}
.repat{color:#1a5fb4;font-size:8.6pt;font-weight:700}
.reuseuse{font-size:7.8pt;color:#445;margin:.4mm 0}
.reuseex{font-size:7.5pt;color:#556}
.reuseex .exen{font-family:Georgia,serif;font-style:italic;color:#1f5fa8}
.vitem{font-size:7.0pt;padding:.6mm 1.1mm;line-height:1.3}
.vw{font-size:7.8pt}
.vnum{font-size:6.8pt}
.vitem .ipa{font-size:6.9pt}
.vpos{font-size:6.9pt}
.vmean{font-size:7.2pt}
.vsc{font-size:6.8pt}
.vex{font-size:6.8pt}
""")

LAYOUTS["a12"] = dict(LAYOUTS["a11"])
LAYOUTS["a12"].update(
    label="v12 护眼版", struct="flow", gap=1.1, photo=34, colL=102, colR=80,
    top=12, bottom=10, safety=2.5, headname="OverHorizon外刊精读",
    enpt="9.8pt", enlh="1.36", zhpt="8.8pt", zhlh="1.32",
    extra_css=LAYOUTS["a11"]["extra_css"] + """
.page{background:#f2f8f4}
.pagehead{position:absolute;top:3mm;left:12.5mm;right:12.5mm;display:flex;
  justify-content:space-between;font-size:7.2pt;color:#6b7c93;letter-spacing:.08em;
  border-bottom:.5pt solid #d6e2dc;padding-bottom:1mm}
.headbar{display:flex;justify-content:space-between;font-size:7.2pt;color:#6b7c93;margin-bottom:2mm}
.titlewrap{background:linear-gradient(180deg,#e3eefc 0%,#f7fbf8 100%);
  border-radius:1.4mm;padding:2.4mm 3mm 2.6mm;margin-bottom:2mm}
.t1{color:#12263f;font-size:17pt}
.tz{color:#b3402a}
.t2{color:#12263f}
.photo{height:34mm;border-radius:1.2mm}
.vw{color:#1a5fb4;font-size:8.4pt}
.vnum{color:#1a5fb4;font-size:7.2pt}
.vitem{background:#f2f8ff;border-left:2pt solid #9cc3e8;padding:.75mm 1.2mm;
  margin-bottom:.5mm;font-size:7.6pt;line-height:1.34}
.vitem:nth-child(even){background:#eaf4ff}
.vitem .ipa{font-size:7.4pt;color:#5b6b7f}
.vpos{font-size:7.2pt;color:#7a8899}
.vmean{font-size:7.8pt;color:#26323f}
.vsc{font-size:7.2pt;color:#1f5fa8}
.vex{font-size:7.2pt;color:#5a6b7c}
.vex .exen{color:#1f5fa8;font-style:italic}
.zhblock .tzh2{font-size:9.4pt;line-height:1.42;color:#333}
.phblock{background:#eaf3ff;border-left:2pt solid #9cc3e8;padding:.7mm 1.4mm;margin-top:.8mm}
.phline{font-size:7.4pt;line-height:1.34}
.phex{font-size:7pt;line-height:1.24}
.plabel{font-size:7.2pt;color:#6b7c93}
""")

LAYOUTS["a13"] = dict(LAYOUTS["a12"])
LAYOUTS["a13"].update(label="v13 护眼整段版", struct="para6", top=12, bottom=10, safety=2.5)

LAYOUTS["a14"] = dict(LAYOUTS["a13"])
LAYOUTS["a14"].update(
    label="v14 羊皮纸版",
    extra_css=LAYOUTS["a13"]["extra_css"] + """
.page{background:#f4ecd9}
.titlewrap{background:linear-gradient(180deg,#efe1c4 0%,#fbf7ec 100%);
  border:.6pt solid #e2d3b3}
.pagehead{color:#8a7a5a;border-bottom-color:#d8c9a8}
.t1{color:#2a2418}
.vitem{background:#fbf7ec;border-left-color:#b9cfe3}
.vitem:nth-child(even){background:#f7f0df}
.phblock{background:#f8f1e0;border-left-color:#b9cfe3}
.vex .exen{color:#1f5fa8}
""")

LAYOUTS["a15"] = dict(LAYOUTS["a14"])
LAYOUTS["a15"].update(
    label="v15 羊皮纸浅色版", struct="flow2", gap=1.0, page_penalty=9000.0,
    top=9.5, bottom=9.5,
    enpt="9.8pt", enlh="1.36", zhpt="8.8pt", zhlh="1.32",
    extra_css=LAYOUTS["a14"]["extra_css"] + """
.page{background:#faf6ee}
.titlewrap{background:linear-gradient(180deg,#f6ecd9 0%,#fdfbf6 100%);border:.5pt solid #eadfc8}
.vitem{background:#fdfaf3;border-left-color:#c7d8e8}
.vitem:nth-child(even){background:#f9f3e6}
.phblock{background:#f6efdf;border-left-color:#c7d8e8}
.pno{display:inline-block;background:#efe3c9;color:#8a6d3b;font-size:7.4pt;
  padding:.1mm 1.2mm;border-radius:.8mm;margin-right:1.8mm;vertical-align:.4mm}
""")

LAYOUTS["a16"] = dict(LAYOUTS["a13"])
LAYOUTS["a16"].update(
    label="v16 白底整段版", struct="para6", top=12, bottom=10, safety=2.5,
    extra_css=LAYOUTS["a13"]["extra_css"] + """
.page{background:#ffffff}
.titlewrap{background:linear-gradient(180deg,#e8f1fb 0%,#fbfdff 100%);border:.5pt solid #e2eaf3}
.pnum{display:inline-block;color:#b3402a;font-size:8pt;font-weight:700;
  margin-right:1.6mm;vertical-align:.2mm}
.vitem{background:#f7faff;border-left-color:#c7d8e8}
.vitem:nth-child(even){background:#eef5fd}
.phblock{background:#f4f8fd;border-left-color:#c7d8e8}
.pnum{display:inline;background:none;color:#b3402a;font-weight:700;font-size:8.4pt;
  margin-right:1.4mm;padding:0;border-radius:0}
""")

LAYOUTS["a18"] = dict(LAYOUTS["a16"])
LAYOUTS["a18"].update(
    label="v18 白底整段版（段号行内）", struct="para6", top=12, bottom=10, safety=2.5,
    extra_css=LAYOUTS["a16"]["extra_css"] + """
.enblock .en{display:inline}
.enblock{text-indent:0}
.pnum{display:inline;background:none;color:#b3402a;font-weight:700;font-size:8.6pt;
  margin-right:1.4mm;padding:0;border-radius:0}
""")

LAYOUTS["a20"] = dict(LAYOUTS["a16"])
LAYOUTS["a20"].update(label="v20 首段并入标题版", struct="para7", top=12, bottom=10, safety=2.5)

LAYOUTS["a30"] = dict(LAYOUTS["a18"])
LAYOUTS["a30"].update(
    label="v30 同页注释版（段落原子块）", struct="para12", top=12, bottom=10, safety=2.5,
    extra_css=LAYOUTS["a18"]["extra_css"] + """
.photo{height:58mm;width:100%;display:block;object-fit:cover}
.photoph{height:58mm;width:100%;box-sizing:border-box;border:1px dashed #b9cfe3;
  background:#f7fbff;display:flex;align-items:center;justify-content:center;
  color:#8aa0b8;font-size:8pt}
.vitem{padding:.8mm 1.3mm;margin-bottom:.8mm;font-size:7pt;line-height:1.28}
.vitem .vw{font-size:8pt}
.vitem .exen,.vitem .exzh{font-size:6.1pt;line-height:1.22}
.vex{margin-top:.35mm}
.vlist .vitem:nth-child(even){background:#f4f9ff}
""")

DENSITY_CSS = """
.colL,.colR,.colF{display:flow-root}
.trans{padding:1.2mm 2.2mm}
.exwrap{padding:1mm 2.2mm}
.exs{padding:1mm 1.8mm}
.lnote{padding:.9mm 1.8mm;margin-top:1.2mm}
.exwrap .exhead{margin:0 0 .6mm}
.sumbox{padding:1.8mm 2.6mm}
.sumline{padding:.5mm 0}
.bgitem,.writem{margin-bottom:1.6mm}
.sent{padding:1.6mm 2.4mm}
.sp{margin-bottom:.6mm}
.sechead{margin-bottom:1.6mm}
"""

def css_variant(lay):
    s = css("a")
    reps = [
        ("top:10mm;left:14mm;right:14mm;bottom:12mm",
         "top:%smm;left:%smm;right:%smm;bottom:%smm" % (lay["top"], lay["sides"], lay["sides"], lay["bottom"])),
        ("gap:6mm;align-items:flex-start;margin-bottom:3.5mm",
         "gap:%smm;align-items:flex-start;margin-bottom:%smm" % (lay["colgap"], lay["gap"])),
        (".colL{width:104mm;flex:none}", ".colL{width:%smm;flex:none}" % lay["colL"]),
        (".colR{width:72mm;flex:none}", ".colR{width:%smm;flex:none}" % lay["colR"]),
        (".colF{width:182mm}", ".colF{width:%smm}" % (210 - 2 * lay["sides"])),
        (".photo{width:104mm;height:40mm", ".photo{width:%smm;height:%smm" % (lay["colL"], lay["photo"])),
        ("font-size:10.6pt;line-height:1.62", "font-size:%s;line-height:%s" % (lay["enpt"], lay["enlh"])),
        (".zh{font-size:9.5pt;line-height:1.6;", ".zh{font-size:%s;line-height:%s;" % (lay["zhpt"], lay["zhlh"])),
        (".card{background:#eef4fb;border:.8pt solid #2f6fb0;border-left:2.2pt solid #2f6fb0;"
         "border-radius:1.2mm;padding:1mm 1.8mm;margin-bottom:1mm}",
         ".card{background:#eef4fb;border:.8pt solid #2f6fb0;border-left:2.2pt solid #2f6fb0;"
         "border-radius:1.2mm;padding:%s;margin-bottom:%s}" % (lay["cardpad"], lay["cardmb"])),
        (".chead{font-size:8.6pt;line-height:1.28;", ".chead{font-size:%s;line-height:1.28;" % lay["chead"]),
        (".chead b{font-family:Georgia,serif;font-size:9.2pt}",
         ".chead b{font-family:Georgia,serif;font-size:%s}" % lay["cheadb"]),
        (".cmean{font-size:7.7pt;line-height:1.3;", ".cmean{font-size:%s;line-height:1.3;" % lay["cmean"]),
        (".cextra{font-size:7pt;line-height:1.28;", ".cextra{font-size:%s;line-height:1.28;" % lay["cextra"]),
        (".cnote{font-size:7.1pt;line-height:1.3;", ".cnote{font-size:%s;line-height:1.3;" % lay["cnote"]),
        (".exline{font-size:6.9pt;line-height:1.42;", ".exline{font-size:%s;line-height:%s;" % (lay["expt"], lay["exlh"])),
        (".foot{position:absolute;left:14mm;right:14mm;bottom:5mm;",
         ".foot{position:absolute;left:%smm;right:%smm;bottom:4.5mm;" % (lay["sides"], lay["sides"])),
    ]
    for old, new in reps:
        if s.count(old) != 1:
            raise SystemExit("css_variant replace miss (%d): %r" % (s.count(old), old))
        s = s.replace(old, new)
    for old, key in BASE_COLORS.items():
        s = s.replace(old, lay[key])
    return s + DENSITY_CSS + lay.get("extra_css", "")

# ---------- v5 段落整块（左栏=原文/短语/译文/语言点/例句，右栏=逐行词汇） ----------
def compact_card(c):
    n = NUM[c["id"]]
    ipa = ('<span class="ipa">%s</span>' % esc(c["ipa"])) if c["ipa"] else ""
    note = c.get("note") or c.get("col") or ""
    note_html = ('<span class="vnote">%s</span>' % esc(note)) if note else ""
    return ('<div class="vitem"><span class="cnum">%d</span><b>%s</b>%s<span class="vpos">%s</span>'
            '<span class="vmean">%s</span>%s</div>'
            % (n, esc(c["word"]), ipa, esc(c["pos"]), esc(c["mean"]), note_html))

def phrase_block(cards):
    ph = [c for c in cards if c["pos"] == "phr."]
    if not ph:
        return ""
    lines = []
    for c in ph:
        col = ('<span class="pcol">%s</span>' % esc(c["col"])) if c.get("col") else ""
        lines.append('<div class="phline"><span class="cnum">%d</span><b>%s</b> %s%s</div>'
                     % (NUM[c["id"]], esc(c["word"]), esc(c["mean"]), col))
    return '<div class="phblock"><span class="phlbl">短语</span>%s</div>' % "".join(lines)

def example_block(cards):
    lines = "".join(
        '<div class="exl"><span class="cnum">%d</span><span class="exen">%s</span>'
        '<span class="exzh">%s</span></div>' % (NUM[c["id"]], esc(c["ex_en"]), esc(c["ex_zh"]))
        for c in cards)
    return '<div class="exblock"><span class="exlbl">例句</span>%s</div>' % lines

def para_block(p, mode):
    n = p["n"]
    left = ('<div class="enblock"><span class="pnum2">¶ %d</span>'
            '<span class="en">%s</span></div>' % (n, en_markup(p["en"])))
    left += phrase_block(p["cards"])
    left += '<div class="zhblock"><span class="zlbl">译</span><span class="tzh2">%s</span></div>' % esc(p["zh"])
    left += '<div class="lpblock"><span class="llbl">点</span>%s</div>' % esc(C.LEFT_NOTES[n])
    left += example_block(p["cards"])
    words = [c for c in p["cards"] if c["pos"] != "phr."]
    right = '<div class="rlabel">第 %d 段 · 词汇</div><div class="vlist">%s</div>' % (
        n, "".join(compact_card(c) for c in words))
    return row("r_pb%d" % n, left, right)

def title_row_compact(mode):
    m = C.META
    left = (
        '<div class="brandline"><span class="brand">外刊精读</span><span class="src">%s</span></div>'
        '<div class="t1">%s</div><div class="tz">%s</div>'
        '<div class="t2">%s</div><div class="t2z">%s</div>'
        '<div class="stand">%s<br><span class="standz">%s</span></div>'
        '<img class="photo" src="file:///%s">'
    ) % (esc(m["source"]), esc(m["title_en"]), esc(m["title_zh"]),
         esc(m["subtitle_en"]), esc(m["subtitle_zh"]),
         esc(m["standfirst_en"]), esc(m["standfirst_zh"]), PHOTO)
    left += ex_list(C.TITLE_CARDS)
    right = (
        '<div class="intro"><div class="ihead">导读</div><div class="ibody">%s</div>'
        '<div class="imeta">全文 %d 词 · 9 段 · 注释 %d 条</div></div>'
        '<div class="vlist">%s</div>'
    ) % (esc(m["intro"]), m["word_count"], C.VOCAB_COUNT,
         "".join(compact_card(c) for c in C.TITLE_CARDS))
    return row("r_title", left, right)

def chunk_rows(p, mode, lay):
    """v6: one row per sentence chunk; that chunk and its vocab cards stay on one page."""
    n = p["n"]
    chunks = split_para(p, lay.get("maxchunks", 4), lay.get("chunk_threshold", 75))
    out = []
    for ci, (sents, cards) in enumerate(chunks):
        head = '<span class="pnum2">¶ %d%s</span>' % (n, "" if ci == 0 else " · 续")
        left = '<div class="enblock">%s<span class="en">%s</span></div>' % (head, en_markup(" ".join(sents)))
        left += phrase_block(cards)
        words = [c for c in cards if c["pos"] != "phr."]
        lab = "第 %d 段 · 词汇" % n if ci == 0 else "第 %d 段 · 词汇（续）" % n
        right = '<div class="rlabel">%s</div><div class="vlist">%s</div>' % (
            lab, "".join(compact_card(c) for c in words))
        rid = "r_p%d%s" % (n, chr(ord("a") + ci) if len(chunks) > 1 else "")
        out.append(row(rid, left, right))
    return out

def tail_row(p):
    n = p["n"]
    lines = "".join(
        '<div class="exl"><span class="cnum">%d</span><span class="exen">%s</span>'
        '<span class="exzh">%s</span></div>' % (NUM[c["id"]], esc(c["ex_en"]), esc(c["ex_zh"]))
        for c in p["cards"])
    left = ('<div class="leftonly">'
            '<div class="zhblock"><span class="zlbl">译</span><span class="tzh2">%s</span></div>'
            '<div class="lpblock"><span class="llbl">点</span>%s</div>'
            '<div class="exblock"><span class="exlbl">例句</span>%s</div>'
            '</div>') % (esc(p["zh"]), esc(C.LEFT_NOTES[n]), lines)
    return row("r_p%dt" % n, left, full=True)

def chunk_tail_rows(p, mode, lay):
    n = p["n"]
    chunks = split_para(p, lay.get("maxchunks", 4), lay.get("chunk_threshold", 75))
    out = []
    for ci, (sents, cards) in enumerate(chunks):
        last = ci == len(chunks) - 1
        head = '<span class="pnum2">¶ %d%s</span>' % (n, "" if ci == 0 else " · 续")
        left = '<div class="enblock">%s<span class="en">%s</span></div>' % (head, en_markup(" ".join(sents)))
        left += phrase_block(cards)
        if last:
            exs = "".join(
                '<div class="exl"><span class="cnum">%d</span><span class="exen">%s</span>'
                '<span class="exzh">%s</span></div>' % (NUM[c["id"]], esc(c["ex_en"]), esc(c["ex_zh"]))
                for c in p["cards"])
            left += ('<div class="zhblock"><span class="zlbl">译</span><span class="tzh2">%s</span></div>'
                     '<div class="lpblock"><span class="llbl">点</span>%s</div>'
                     '<div class="exblock"><span class="exlbl">例句</span>%s</div>'
                     % (esc(p["zh"]), esc(C.LEFT_NOTES[n]), exs))
        words = [c for c in cards if c["pos"] != "phr."]
        lab = "第 %d 段 · 词汇" % n if ci == 0 else "第 %d 段 · 词汇（续）" % n
        right = '<div class="rlabel">%s</div><div class="vlist">%s</div>' % (
            lab, "".join(compact_card(c) for c in words))
        rid = "r_p%d%s" % (n, chr(ord("a") + ci) if len(chunks) > 1 else "")
        out.append(row(rid, left, right))
    return out

def core_tail_rows(p, mode, lay):
    """v8: row1 = EN + phrases + all vocab cards (atomic); row2 = translation + language point + examples (left only)."""
    n = p["n"]
    left = ('<div class="enblock"><span class="pnum2">¶ %d</span>'
            '<span class="en">%s</span></div>' % (n, en_markup(p["en"])))
    left += phrase_block(p["cards"])
    words = [c for c in p["cards"] if c["pos"] != "phr."]
    right = '<div class="rlabel">第 %d 段 · 词汇</div><div class="vlist">%s</div>' % (
        n, "".join(compact_card(c) for c in words))
    exs = "".join(
        '<div class="exl"><span class="cnum">%d</span><span class="exen">%s</span>'
        '<span class="exzh">%s</span></div>' % (NUM[c["id"]], esc(c["ex_en"]), esc(c["ex_zh"]))
        for c in p["cards"])
    tail = ('<div class="leftonly">'
            '<div class="zhblock"><span class="zlbl">译</span><span class="tzh2">%s</span></div>'
            '<div class="lpblock"><span class="llbl">点</span>%s</div>'
            '<div class="exblock"><span class="exlbl">例句</span>%s</div></div>'
            % (esc(p["zh"]), esc(C.LEFT_NOTES[n]), exs))
    return [row("r_p%da" % n, left, right), row("r_p%dt" % n, tail, full=True)]

def phrase_sups_for(p):
    groups = re.findall(r"\(\((.*?)\)\)", p["en"])
    out = {}
    for c in p["cards"]:
        key = LOC.get(c["id"]) or c["word"]
        for g in groups:
            if key.lower() in g.lower():
                out[g.strip()] = NUM[c["id"]]
                break
    return out

def compact_card_ex(c):
    n = NUM[c["id"]]
    ipa = ('<span class="ipa">%s</span>' % esc(c["ipa"])) if c["ipa"] else ""
    note = c.get("note") or c.get("col") or ""
    note_html = ('<span class="vnote">%s</span>' % esc(note)) if note else ""
    return ('<div class="vitem"><span class="cnum">%d</span><b>%s</b>%s<span class="vpos">%s</span>'
            '<span class="vmean">%s</span>%s'
            '<div class="vex"><span class="exen">%s</span><span class="exzh">%s</span></div></div>'
            % (n, esc(c["word"]), ipa, esc(c["pos"]), esc(c["mean"]), note_html,
               esc(c["ex_en"]), esc(c["ex_zh"])))

def phrase_block_ex(cards):
    ph = [c for c in cards if c["pos"] == "phr."]
    if not ph:
        return ""
    lines = []
    for c in ph:
        col = ('<span class="pcol">%s</span>' % esc(c["col"])) if c.get("col") else ""
        lines.append('<div class="phline"><span class="cnum">%d</span><b>%s</b> %s%s'
                     '<div class="phex"><span class="exen">%s</span><span class="exzh">%s</span></div></div>'
                     % (NUM[c["id"]], esc(c["word"]), esc(c["mean"]), col,
                        esc(c["ex_en"]), esc(c["ex_zh"])))
    return '<div class="phblock">%s</div>' % "".join(lines)

def para_block_final(p, mode):
    n = p["n"]
    left = '<div class="enblock"><span class="en">%s</span></div>' % en_markup(p["en"], phrase_sups_for(p))
    left += phrase_block_ex(p["cards"])
    left += '<div class="zhblock"><span class="tzh2">%s</span></div>' % esc(p["zh"])
    left += '<div class="lpblock">· %s</div>' % esc(C.LEFT_NOTES[n])
    words = [c for c in p["cards"] if c["pos"] != "phr."]
    right = '<div class="vlist">%s</div>' % "".join(compact_card_ex(c) for c in words)
    return row("r_p%d" % n, left, right)

def compact_card_rich(c):
    n = NUM.get(c["id"])
    num = ('<span class="vnum">%d</span>' % n) if n else ""
    ipa = ('<span class="ipa">%s</span>' % esc(c["ipa"])) if c["ipa"] else ""
    col = c.get("note") or c.get("col") or ""
    pair = []
    if c.get("syn"):
        pair.append("近义：%s" % c["syn"])
    if col:
        pair.append(col)
    pairh = ('<div class="vsc">%s</div>' % esc(" ｜ ".join(pair))) if pair else ""
    return ('<div class="vitem"><b class="vw">%s</b>%s%s'
            '<span class="vpos">%s</span><div class="vmean">%s</div>%s'
            '<div class="vex"><span class="exen">%s</span><span class="exzh">%s</span></div></div>'
            % (esc(c["word"]), num, ipa, esc(c["pos"]), esc(c["mean"]), pairh,
               esc(c["ex_en"]), esc(c["ex_zh"])))

def phrase_block_rich(cards):
    ph = [c for c in cards if c["pos"] == "phr."]
    if not ph:
        return ""
    lines = []
    for c in ph:
        col = ('<span class="pcol">%s</span>' % esc(c["col"])) if c.get("col") else ""
        lines.append('<div class="phline"><b>%s</b><span class="vnum">%d</span> %s%s'
                     '<div class="phex"><span class="exen">%s</span><span class="exzh">%s</span></div></div>'
                     % (esc(c["word"]), NUM[c["id"]], esc(c["mean"]), col,
                        esc(c["ex_en"]), esc(c["ex_zh"])))
    return '<div class="phblock">%s</div>' % "".join(lines)

def title_row_final(mode):
    m = C.META
    left = (
        '<div class="brandline"><span class="brand">外刊精读</span><span class="src">%s</span></div>'
        '<div class="t1">%s</div><div class="tz">%s</div>'
        '<div class="t2">%s</div><div class="t2z">%s</div>'
        '<div class="stand">%s<br><span class="standz">%s</span></div>'
        '<img class="photo" src="file:///%s">'
    ) % (esc(m["source"]), esc(m["title_en"]), esc(m["title_zh"]),
         esc(m["subtitle_en"]), esc(m["subtitle_zh"]),
         esc(m["standfirst_en"]), esc(m["standfirst_zh"]), PHOTO)
    right = (
        '<div class="intro"><div class="ihead">导读</div><div class="ibody">%s</div>'
        '<div class="imeta">全文 %d 词 · 9 段 · 注释 %d 条</div></div>'
        '<div class="vlist">%s</div>'
    ) % (esc(m["intro"]), m["word_count"], C.VOCAB_COUNT,
         "".join(compact_card_rich(c) for c in C.TITLE_CARDS))
    return row("r_title", left, right)

def para_block_v10(p, mode):
    n = p["n"]
    left = ('<div class="enblock"><span class="pnum">%d</span>'
            '<span class="en">%s</span></div>' % (n, en_markup(p["en"], phrase_sups_for(p))))
    left += phrase_block_rich(p["cards"])
    left += '<div class="zhblock"><span class="tzh2">%s</span></div>' % esc(p["zh"])
    left += '<div class="lpblock">· %s</div>' % esc(C.LEFT_NOTES[n])
    words = [c for c in p["cards"] if c["pos"] != "phr."]
    right = '<div class="vlist">%s</div>' % "".join(compact_card_rich(c) for c in words)
    return row("r_p%d" % n, left, right)

def poly_block():
    items = "".join(
        '<div class="poly"><b class="polyw">%s</b><span class="polyc">常见：%s</span>'
        '<span class="parrow">→</span><span class="polyh">文中：%s</span>'
        '<div class="polynote">%s</div>'
        '<div class="polyex"><span class="exen">%s</span><span class="exzh">%s</span></div></div>'
        % (esc(d["word"]), esc(d["common"]), esc(d["here"]), esc(d["note"]),
           esc(d["ex_en"]), esc(d["ex_zh"])) for d in C.POLY)
    return row("r_poly", sec_head("熟词僻义 · 多义词", "Key words") + items, full=True)

def reuse_block():
    items = "".join(
        '<div class="reuse"><div class="repat">%s</div><div class="reuseuse">%s</div>'
        '<div class="reuseex"><span class="exen">%s</span><span class="exzh">%s</span></div></div>'
        % (esc(d["pattern"]), esc(d["use"]), esc(d["ex_en"]), esc(d["ex_zh"]))
        for d in C.REUSEABLE)
    return row("r_reuse", sec_head("可复用结构", "Reusable") + items, full=True)

def title_row_v12(mode):
    m = C.META
    left = (
        '<div class="titlewrap">'
        '<div class="t1">%s</div><div class="tz">%s</div>'
        '<div class="t2">%s</div><div class="t2z">%s</div>'
        '<div class="stand">%s<br><span class="standz">%s</span></div>'
        '</div>'
        '<img class="photo" src="file:///%s">'
    ) % (esc(m["title_en"]), esc(m["title_zh"]),
         esc(m["subtitle_en"]), esc(m["subtitle_zh"]),
         esc(m["standfirst_en"]), esc(m["standfirst_zh"]), PHOTO)
    right = (
        '<div class="intro"><div class="ihead">导读</div><div class="ibody">%s</div>'
        '<div class="imeta">全文 %d 词 · 9 段 · 注释 %d 条</div></div>'
        '<div class="vlist">%s</div>'
    ) % (esc(m["intro"]), m["word_count"], C.VOCAB_COUNT,
         "".join(compact_card_rich(c) for c in C.TITLE_CARDS))
    return row("r_title", left, right)

def chunk_rows_v12(p, mode):
    n = p["n"]
    chunks = split_para(p, 4, 80)
    out = []
    for ci, (sents, cards) in enumerate(chunks):
        left = '<div class="enblock"><span class="en">%s</span></div>' % en_markup(" ".join(sents), phrase_sups_for(p))
        left += phrase_block_rich(cards)
        words = [c for c in cards if c["pos"] != "phr."]
        label = ('<div class="plabel">第 %d 段</div>' % n) if ci == 0 else ""
        right = '%s<div class="vlist">%s</div>' % (
            label, "".join(compact_card_rich(c) for c in words))
        rid = "r_p%d%s" % (n, chr(ord("a") + ci) if len(chunks) > 1 else "")
        out.append(row(rid, left, right))
    return out

def trans_row_v12(p):
    left = ('<div class="leftonly"><div class="zhblock"><span class="tzh2">%s</span></div>'
            '<div class="lpblock">· %s</div></div>' % (esc(p["zh"]), esc(C.LEFT_NOTES[p["n"]])))
    return row("r_p%dt" % p["n"], left, full=True)

def chunk_rows_v15(p, mode):
    n = p["n"]
    chunks = split_para(p, 4, 80)
    out = []
    for ci, (sents, cards) in enumerate(chunks):
        pno = ('<span class="pno">第 %d 段</span>' % n) if ci == 0 else ""
        left = ('<div class="enblock">%s<span class="en">%s</span></div>'
                % (pno, en_markup(" ".join(sents), phrase_sups_for(p))))
        left += phrase_block_rich(cards)
        words = [c for c in cards if c["pos"] != "phr."]
        right = '<div class="vlist">%s</div>' % "".join(compact_card_rich(c) for c in words)
        rid = "r_p%d%s" % (n, chr(ord("a") + ci) if len(chunks) > 1 else "")
        out.append(row(rid, left, right))
    return out

def title_para1(mode, p):
    m = C.META
    left = ('<div class="titlewrap"><div class="t1">%s</div><div class="tz">%s</div>'
            '<div class="t2">%s</div><div class="t2z">%s</div>'
            '<div class="stand">%s<br><span class="standz">%s</span></div></div>'
            '<img class="photo" src="file:///%s">'
            '<div class="enblock"><span class="pnum">1</span><span class="en">%s</span></div>'
            ) % (esc(m["title_en"]), esc(m["title_zh"]), esc(m["subtitle_en"]),
                 esc(m["subtitle_zh"]), esc(m["standfirst_en"]), esc(m["standfirst_zh"]),
                 IMG, en_markup(p["en"], phrase_sups_for(p)))
    left += phrase_block_rich(p["cards"])
    left += '<div class="zhblock"><span class="tzh2">%s</span></div>' % esc(p["zh"])
    left += '<div class="lpblock">· %s</div>' % esc(C.LEFT_NOTES[1])
    right = ('<div class="intro"><div class="ihead">导读</div><div class="ibody">%s</div>'
             '<div class="imeta">全文 %d 词 · 9 段 · 注释 %d 条</div></div>'
             '<div class="vlist">%s</div>'
             '<div class="vlist">%s</div>') % (
        esc(m["intro"]), m["word_count"], C.VOCAB_COUNT,
        "".join(compact_card_rich(c) for c in C.TITLE_CARDS),
        "".join(compact_card_rich(c) for c in p["cards"] if c["pos"] != "phr."))
    return row("r_title", left, right)

# ---------- 行序列 ----------
def rows_for(mode, lay=None):
    lay = lay or {}
    if lay.get("struct") == "para12":
        rows = [title_row_v12(mode)]
        for p in C.PARAS:
            rows.append(para_block_v10(p, mode))
        return rows
    if lay.get("struct") == "flow2":
        rows = [title_row_v12(mode)]
        for p in C.PARAS:
            rows += chunk_rows_v15(p, mode)
            rows.append(trans_row_v12(p))
        rows.append(legend_block())
        for s in C.SENTENCES:
            rows += sent_block(s)
        rows += background_block()
        return rows
    if lay.get("struct") == "para7":
        rows = [title_para1(mode, C.PARAS[0])]
        for p in C.PARAS[1:]:
            rows.append(para_block_v10(p, mode))
        rows.append(legend_block())
        for s in C.SENTENCES:
            rows += sent_block(s)
        rows += background_block()
        return rows
    if lay.get("struct") == "para6":
        rows = [title_row_v12(mode)]
        for p in C.PARAS:
            rows.append(para_block_v10(p, mode))
        rows.append(legend_block())
        for s in C.SENTENCES:
            rows += sent_block(s)
        rows += background_block()
        return rows
    if lay.get("struct") == "flow":
        rows = [title_row_v12(mode)]
        for p in C.PARAS:
            rows += chunk_rows_v12(p, mode)
            rows.append(trans_row_v12(p))
        rows.append(legend_block())
        for s in C.SENTENCES:
            rows += sent_block(s)
        rows += background_block()
        return rows
    if lay.get("struct") == "para5":
        rows = [title_row_final(mode)]
        for p in C.PARAS:
            rows.append(para_block_v10(p, mode))
        rows.append(legend_block())
        for s in C.SENTENCES:
            rows += sent_block(s)
        rows += [reuse_block(), poly_block()]
        return rows
    if lay.get("struct") == "para4":
        rows = [title_row_final(mode)]
        for p in C.PARAS:
            rows.append(para_block_v10(p, mode))
        rows += summary_block() + background_block() + writing_block()
        rows.append(legend_block())
        for s in C.SENTENCES:
            rows += sent_block(s)
        return rows
    if lay.get("struct") == "para3":
        rows = [title_row_compact(mode)]
        for p in C.PARAS:
            rows.append(para_block_final(p, mode))
        rows += summary_block() + background_block() + writing_block()
        rows.append(legend_block())
        for s in C.SENTENCES:
            rows += sent_block(s)
        return rows
    if lay.get("struct") == "core_tail":
        rows = [title_row_compact(mode)]
        for p in C.PARAS:
            rows += core_tail_rows(p, mode, lay)
        rows += summary_block() + background_block() + writing_block()
        rows.append(legend_block())
        for s in C.SENTENCES:
            rows += sent_block(s)
        return rows
    if lay.get("struct") == "chunk_tail":
        rows = [title_row_compact(mode)]
        for p in C.PARAS:
            rows += chunk_tail_rows(p, mode, lay)
        rows += summary_block() + background_block() + writing_block()
        rows.append(legend_block())
        for s in C.SENTENCES:
            rows += sent_block(s)
        return rows
    if lay.get("struct") == "chunk":
        rows = [title_row_compact(mode)]
        for p in C.PARAS:
            rows += chunk_rows(p, mode, lay)
            rows.append(tail_row(p))
        rows += summary_block() + background_block() + writing_block()
        rows.append(legend_block())
        for s in C.SENTENCES:
            rows += sent_block(s)
        return rows
    if lay.get("struct") == "para":
        rows = [title_row_compact(mode)]
        for p in C.PARAS:
            rows.append(para_block(p, mode))
        rows += summary_block() + background_block() + writing_block()
        rows.append(legend_block())
        for s in C.SENTENCES:
            rows += sent_block(s)
        return rows
    rows = [title_row(mode)]
    for p in C.PARAS:
        rows += para_rows(p, mode, lay)
    if mode == "b":
        rows.append(flow_block())
    rows += summary_block() + background_block() + writing_block()
    if mode == "b":
        rows += quiz_block() + [discussion_block()]
    rows.append(legend_block())
    for s in C.SENTENCES:
        rows += sent_block(s)
    return rows

def measure_html(mode, lay=None):
    style = css_variant(lay) if lay else css(mode)
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'><style>%s\n"
            ".page{height:auto;overflow:visible}.body{position:static}</style></head>"
            "<body><div class='page'><div class='body'>%s</div></div></body></html>"
            ) % (style, "".join(rows_for(mode, lay)))

# ---------- 分页 ----------
CAP = 275.0   # mm 可用高度（297 - 10 - 12 = 275）
GAP = 3.5     # 行间距 mm

def build(mode, lay=None):
    lay = lay or {}
    cap = 297.0 - lay.get("top", 10) - lay.get("bottom", 12) if lay else CAP
    if lay:
        cap -= lay.get("safety", 2.5)
    gap = lay.get("gap", GAP)
    spread_cap = lay.get("spread", 6.0)
    with open(os.path.join(HERE, "heights_%s.json" % mode), encoding="utf-8") as f:
        H = json.load(f)
    rows = rows_for(mode, lay)
    ids = re.findall(r'id="(r_[a-z0-9]+)"', "".join(rows))
    h = [H[r] + gap for r in ids]
    n = len(h)
    pre = [0.0]
    for x in h:
        pre.append(pre[-1] + x)
    # DP：最小化 每页空白平方和 + 每页固定罚（偏好更少页）
    INF = float("inf"); P = lay.get("page_penalty", 2500.0)
    dp = [INF] * (n + 1); cut = [0] * (n + 1); dp[0] = 0.0
    for i in range(1, n + 1):
        for j in range(i - 1, -1, -1):
            s = pre[i] - pre[j]
            if s > cap:
                break
            gap_pen = max(0.0, cap - s - spread_cap * (i - j - 1))
            # 最后一页的空白不惩罚：让前面的页尽量填满，尾部吸收剩余
            c = dp[j] + (gap_pen * gap_pen if i < n else 0.0) + P
            if c < dp[i]:
                dp[i] = c; cut[i] = j
    bounds, i = [], n
    while i > 0:
        j = cut[i]; bounds.append((j, i)); i = j
    bounds.reverse()
    pages = [[rows[k] for k in range(a, b)] for a, b in bounds]
    total = len(pages)
    brand = "外刊精读 · 模仿版" if mode != "b" else "外刊精读 · 超越版"
    if lay.get("label"):
        brand += " · " + lay["label"]
    out = []
    for i, pg in enumerate(pages):
        used = sum(H[r] for r in re.findall(r'id="(r_[a-z0-9]+)"', "".join(pg)))
        free = max(0.0, cap - used - gap * (len(pg) - 1))
        spread = min(spread_cap, free / max(1, len(pg) - 1))
        body = []
        for k, html in enumerate(pg):
            mb = gap + spread if k < len(pg) - 1 else 0.0
            body.append(html.replace('<div class="row', '<div style="margin-bottom:%.2fmm" class="row' % mb, 1))
        out.append("<div class='page'><div class='body'>%s</div>"
                   "<div class='foot'><span>%s · Alas Smith and Jones</span>"
                   "<span>The Economist · 2026.11.21</span><span>%d / %d</span></div></div>"
                   % ("".join(body), brand, i + 1, total))
        if lay.get("headname"):
            headname = lay["headname"]
            out[-1] = ("<div class='page'><div class='pagehead'><span>%s</span>"
                       "<span>%d / %d</span></div><div class='body'>%s</div></div>"
                       % (headname, i + 1, total, "".join(body)))
    style = css_variant(lay) if lay else css(mode)
    html = ("<!DOCTYPE html><html><head><meta charset='utf-8'><style>%s</style></head>"
            "<body>%s</body></html>") % (style, "".join(out))
    path = os.path.join(HERE, "version_%s.html" % mode)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("mode", mode, "pages:", total, "used mm:",
          [round(sum(H[r] + gap for r in re.findall(r'id="(r_[a-z0-9]+)"', "".join(pg))), 1) for pg in pages])

if __name__ == "__main__":
    act = sys.argv[1] if len(sys.argv) > 1 else "measure"
    modes = sys.argv[2:] or ["a", "b"]
    for mode in modes:
        lay = LAYOUTS.get(mode)
        if act == "measure":
            p = os.path.join(HERE, "measure_%s.html" % mode)
            with open(p, "w", encoding="utf-8") as f:
                f.write(measure_html(mode, lay))
            print("wrote", p)
        else:
            build(mode, lay)