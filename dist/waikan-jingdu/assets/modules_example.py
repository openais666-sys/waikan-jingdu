# -*- coding: utf-8 -*-
"""示例模块数据：专业知识卡与思维导图。

KEYBOX_PAGES 的值可以是单个 key，也可以是 key 列表（一页挂多张）。
键是「段落号」，引擎按本页出现的段落号取卡。
"""

KEYBOXES = {
    "transit": (
        '<div class="keybox">'
        '<div class="khead">专业知识 · KEY CONCEPT</div>'
        '<div class="kbody"><b>线路的永久性（permanence）</b>公交可以改线、可以取消，而轨道一旦铺成就很难撤走。因此电车线路向市场传递的信号强度远高于公交：它等于政府公开承诺「这片区域未来几十年都会被服务」。</div>'
        '<div class="kcol"><b>核心搭配</b>　the case for 支持……的理由 · reroute 改线 · car ownership 私家车保有率</div>'
        '</div>'
    ),
    "cost": (
        '<div class="keybox">'
        '<div class="khead">专业知识 · KEY CONCEPT</div>'
        '<div class="kbody"><b>沉没成本与预算超支</b>轨道交通的造价高、周期长，超支几乎成为常态。争论的焦点往往不是「贵不贵」，而是「同样的钱花在别处是否更划算」——这就是本文所说的僵局。</div>'
        '<div class="kcol"><b>核心搭配</b>　overrun its budget 预算超支 · attract scrutiny 受到追问 · stalemate 僵局</div>'
        '</div>'
    ),
}

KEYBOX_PAGES = {1: "transit", 3: "cost"}

MINDMAP_ROOT = "电车归来"

MINDMAP_ITEMS = [
    {"title": "01 重启 ｜ 第1段",
     "zh": "铁轨被埋三十年后重新挖出，头两条线路通车。",
     "en": "Rails buried for thirty years are dug up again."},
    {"title": "02 立论 ｜ 第2段",
     "zh": "电车贵且不能改线，但「长久」本身就是价值。",
     "en": "Trams are costly and rigid, yet permanence is the point."},
    {"title": "03 争议 ｜ 第3段",
     "zh": "预算翻倍，但修路同样超支，争论陷入僵局。",
     "en": "Costs doubled, but road-building overruns too—hence stalemate."},
    {"title": "04 检验 ｜ 第4–5段",
     "zh": "真正的考验是外围城区，以及承诺能否兑现。",
     "en": "The real test is the outer districts and the promise itself."},
]
