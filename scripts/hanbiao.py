"""汉书诸表（诸侯王表、王子侯表、功臣表、外戚恩泽侯表）解析：表按世代分栏（始封、子、孙、曾孙……），逐格列出各王/侯。

  parse(卷, head_cols) → [{段, 栏, 世, 国, 谥, 名, 称, 格, 始年, 年数, 卒年, 去位, 父: 序号或 None, 关系}]
  年份一律用公元纪年整数：前 206 年记 -206，公元 5 年记 5（无公元 0 年）。
"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from corpus import juan_paras
from houbiao import cnum

ERA = {  # 年号元年（公元，前为负）
    "高祖": -206, "高帝": -206, "孝惠": -194, "高后": -187, "孝文": -179, "孝景": -156,
    "建元": -140, "元光": -134, "元朔": -128, "元狩": -122, "元鼎": -116, "元封": -110, "太初": -104, "天汉": -100, "太始": -96, "征和": -92, "后元": -88,
    "始元": -86, "元凤": -80, "元平": -74, "本始": -73, "地节": -69, "元康": -65, "神爵": -61, "五凤": -57, "甘露": -53, "黄龙": -49,
    "初元": -48, "永光": -43, "建昭": -38, "竟宁": -33, "建始": -32, "河平": -28, "阳朔": -24, "鸿嘉": -20, "永始": -16, "元延": -12, "绥和": -8,
    "建平": -6, "元寿": -2, "元始": 1, "居摄": 6, "初始": 8, "始建国": 9}
SUB = {"孝文": {"后": -163}, "孝景": {"中": -149, "后": -143}}   # 文景之中元、后元
REIGNS = ["高祖", "高帝", "孝惠", "高后", "孝文", "孝景"]
NUM = "元一二三四五六七八九十"
TIME = re.compile(r"(高祖|高帝|孝惠|高后|孝文|孝景)?(后元|始建国|" + "|".join(k for k in ERA if len(k) == 2 and k not in REIGNS) + r"|前|中|后)?([" + NUM + r"]+)年")


def add(y, n):
    """公元年 y 加 n 年（跨公元前后时跳过 0 年）"""
    z = y + n
    if y < 0 <= z:
        z += 1
    return z


def ce(y):
    """公元年整数 → 显示（前206年 / 5年）"""
    return f"前{-y}年" if y < 0 else f"{y}年"


class Clock:
    """逐格推进纪年：记住上一处的君主/年号，以解读只写“四年”“中六年”者"""
    def __init__(self, reign="高祖"):
        self.reign, self.era, self.last = reign, None, None

    def mark_head(self, base_reign=None):
        """本行第一格（始封或别支始封）：先恢复上一行首格的纪年语境；base_reign 则复位为本表之君"""
        if base_reign:
            self.reign, self.era = base_reign, None
            self.last = getattr(self, "f_year", None)
        else:   # 别支首格：沿用上一行读完时的君主/年号语境；只有月日者先取上一行首格之年
            self.last = getattr(self, "head_year", self.last)

    def save_head(self):
        self.head_reign, self.head_era, self.head_year = self.reign, self.era, self.last

    MD = re.compile(r"([正一二三四五六七八九十]+月(?:[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])?)")

    def scan(self, txt):
        """读完一格后，以格中最后提到的君主/年号为后续“某年”的语境"""
        for m in TIME.finditer(txt):
            if m.group(1):
                self.reign, self.era = m.group(1), None
            if m.group(2) and m.group(2) in ERA:
                self.era = m.group(2)
            elif m.group(2) in SUB.get(self.reign, {}):
                pass

    def read(self, txt):
        if not hasattr(self, "md"):
            self.md = {}
        head = re.split(r"(?:王|侯)[^，。]{0,4}?(?:嗣|以|绍封)|立", txt, 1)[0]
        m = TIME.search(head)
        md = self.MD.search(head)
        if not m:
            hit = self.md.get(md.group(1)) if md and len(md.group(1)) > 2 else None
            if hit is not None:
                self.last, self.reign, self.era = hit
            self.scan(txt)
            return self.last, txt
        reign, era, n = m.group(1), m.group(2), cnum(m.group(3))
        if reign:
            self.reign, self.era = reign, None
        if era in SUB.get(self.reign, {}):
            base = SUB[self.reign][era]
        elif era in ("前",):
            base = ERA[self.reign]
        elif era and era in ERA:
            self.era = era; base = ERA[era]
        elif self.era:
            base = ERA[self.era]
        else:
            base = ERA[self.reign]
        if era and era in ERA:
            self.era = era
        self.last = add(base, (n or 1) - 1)
        if md and len(md.group(1)) > 2:
            self.md[md.group(1)] = (self.last, self.reign, self.era)
        self.scan(txt)
        return self.last, txt[m.end():]


NAME = re.compile(r"(?:^|，|。)([^，。、]{0,2}?)(王|侯)([^，。、以]{1,4}?)(嗣|以|立|绍封)")
GENLBL = re.compile(r"^([六七八九十]+)世")
PREFIX = re.compile(r"^([^，。年月]{1,3}?)(?=(?:高祖|高帝|孝惠|高后|孝文|孝景|始建国|" + "|".join(k for k in ERA if len(k) == 2) + r"|前|中|后|[" + NUM + r"]+年|[正一二三四五六七八九十]+月))")


def cell_info(txt, clock):
    """一格 → (国前缀, 谥, 名, 始年, 年数, 去位, 关系)"""
    t = GENLBL.sub("", txt)
    guo = ""
    m = PREFIX.match(t)
    if m and not TIME.match(t):
        guo = m.group(1); t = t[m.end():]
    y, rest = clock.read(t)
    nm = NAME.search(t)
    shi, name, rel = "", "", ""
    if nm:
        shi, name = nm.group(1), nm.group(3)
        after = t[nm.end():]
        if nm.group(4) == "以":
            rel = re.split(r"[立绍]", after)[0]
    n = None
    m2 = re.search(r"(?:凡)?([" + NUM[1:] + r"]+)年(?:薨|，)", t[nm.end():] if nm else t)
    if m2:
        n = cnum(m2.group(1))
    m3 = re.search(r"凡([" + NUM[1:] + r"]+)年", t)
    if m3:
        n = cnum(m3.group(1))
    end = ""
    for k in ("薨", "自杀", "诛", "废", "为皇帝", "为皇太子", "贬为公", "死"):
        if k in t:
            end = k; break
    return guo, shi, name, y, n, end, rel


REL_GEN = [("玄孙之曾孙", 7), ("玄孙之孙", 6), ("玄孙之子", 5), ("玄孙", 4), ("曾孙", 3), ("从父弟子", 1), ("庶孙", 2), ("孙", 2), ("小子", 1), ("少子", 1), ("子", 1), ("弟", 0)]


def rel_parent(rel, people, block, prefer=()):
    rel = rel.replace("悼王子", "悼惠王子")
    """“以悼惠王子”“以孝王玄孙之子”“以惠王曾孙戴王子”→ (所指之王/侯序号, 隔代数, 是否直系)"""
    m = re.search(r"([^，。]{1,2}?)(王|侯)(子|孙|曾孙|玄孙|小子|少子|庶孙|玄孙之子|玄孙之孙|玄孙之曾孙)$", rel)
    segs = [m] if m else []
    if not segs:
        for k, d in REL_GEN:
            i = rel.find(k)
            if i > 0:
                segs = [re.match(r"^(.*?)(王|侯)?$", rel[:i])]
                kk = k
                break
        else:
            return None, None, True
        who, dg = re.sub(r"(王|侯)$", "", rel[:rel.find(kk)]), dict(REL_GEN)[kk]
    else:
        who, dg = m.group(1), dict(REL_GEN)[m.group(3)]
    direct = not ("从父" in rel or rel.endswith("弟") or "昆弟" in rel)
    order = list(prefer) + [j for j in reversed(block) if j not in prefer]
    for exact in (True, False):
        for j in order:
            x = people[j]
            if x["谥"] and (who in (x["谥"], x["国"] + x["谥"]) if exact else who.endswith(x["谥"])):
                return j, dg, direct
    return None, None, direct


def parse(juan, guo_names=()):
    P = juan_paras("汉书", juan)
    people, block, s = [], [], 1
    base = "高祖"
    clock = Clock()
    for pn, line in enumerate(P, 1):
        c = line.split("｜")
        if len(c) < 3:
            continue
        if c[0] in ("号谥", "号谥姓名", "号谥名"):
            s = c.index("始封") if "始封" in c else 1
            title = P[pn - 2] if pn >= 2 else ""
            rg = next((r for r in ("高祖", "孝文", "孝景", "孝武", "孝宣", "孝元") if title.startswith(r)), "高祖")
            base = {"孝武": "高祖", "孝宣": "高祖", "孝元": "高祖"}.get(rg, rg)
            block, clock = [], Clock(base)
            clock.f_year = None
            continue
        if c[0].startswith("右"):
            continue
        prev = None
        cont = not c[0] and bool(GENLBL.match(next((x for x in c if x.strip()), "")))
        if cont:
            saved = (clock.reign, clock.era, clock.last)
        if c[0]:   # 本行首格为始封者
            m = re.match(r"^(.*?)(王|侯)(.*)$", c[0])
            guo, shi = "", ""
            head = m.group(1) if m else c[0]
            for g in sorted(guo_names, key=len, reverse=True):
                if head.startswith(g):
                    guo, shi = g, head[len(g):]; break
            nm = m.group(3) if m else ""
            clock.mark_head(base)
            info = cell_info(c[s], clock) if s < len(c) else ("", "", "", None, None, "", "")
            clock.f_year = clock.last
            clock.save_head()
            d = dict(段=pn, 栏=s, 世=1, 国=guo, 谥=shi, 名=nm, 称=c[0], 格=c[s] if s < len(c) else "", 始年=info[3], 年数=info[4], 去位=info[5], 父=None, 关系="", 他=None)
            people.append(d); block.append(len(people) - 1); prev = len(people) - 1
            start = s + 1
        else:
            start = 1
        for k in range(start, len(c)):
            t = c[k].strip()
            if not t or not re.search(r"(王|侯)[^，。]{0,4}?(嗣|以|立|绍封)", t):
                continue
            first_in_row = prev is None and not c[0] and not GENLBL.match(t)
            if first_in_row:
                clock.mark_head()
            guo, shi, name, y, n, end, rel = cell_info(t, clock)
            if first_in_row:
                clock.save_head()
            if not name:
                continue
            par, gen = None, None
            gl = GENLBL.match(t)
            other = None
            if rel:
                rowfirst = [j for j in block if people[j]["段"] == pn]
                guo_row = people[rowfirst[0]]["国"] if rowfirst else ""
                pref = rowfirst + [j for j in reversed(block) if people[j]["国"] in (guo, guo_row) and j not in rowfirst]
                pi, dg, direct = rel_parent(rel, people, block, pref)
                if pi is not None:
                    if direct:
                        par, gen = pi, people[pi]["世"] + dg
                        if dg > 1:   # 隔代：只记关系，不作父
                            other, par = (pi, rel), None
                    else:
                        other, gen = (pi, rel), people[pi]["世"] + dg
                    if par is None and other:
                        prev = None
                else:
                    prev = None; other = (None, rel)
            if par is None and other is None and prev is not None:
                par, gen = prev, people[prev]["世"] + 1
            if gl:
                gen = cnum(gl.group(1))
            if par is None and other is None and not rel:
                g0 = gen or (k - s + 1)
                cand = [j for j in block if people[j]["世"] == g0 - 1]
                par, gen = (cand[-1] if cand else None), g0
            gq = guo or (people[par]["国"] if par is not None and (prev is not None or not rel) else "")
            if guo == "" and par is not None and prev is None and rel:
                gq = people[par]["国"]
            if prev is not None and not guo:
                gq = people[prev]["国"]
            d = dict(段=pn, 栏=k, 世=gen, 国=gq, 谥=shi, 名=name, 称=f"{gq}{shi}王{name}", 格=t, 始年=y, 年数=n, 去位=end, 父=par, 关系=rel, 他=other)
            people.append(d); block.append(len(people) - 1); prev = len(people) - 1
        if cont:
            clock.reign, clock.era, clock.last = saved
    DEAD = ("薨", "自杀", "诛", "死", "所杀")
    for i, d in enumerate(people):
        d["卒年"], d["卒据"] = None, ""
        if d["去位"] not in DEAD:
            continue
        t = d["格"]
        # 1) 格中明言：死事之前最后一个带君主或年号的纪年（“元始三年，有罪，废，徙汉中，自杀”“高后七年，徙赵，其年自杀”）
        body0 = t[t.find(d["名"]) + len(d["名"]):] if d["名"] and d["名"] in t else t
        mm = re.search(r"嗣|立|绍封", body0)
        body0 = body0[mm.end():] if mm else body0
        cut = min([body0.find(k) for k in DEAD if k in body0] or [len(body0)])
        dated = [m for m in TIME.finditer(body0[:cut]) if m.group(1) or (m.group(2) and m.group(2) != "前")]
        if dated and re.search(r"[" + NUM[1:] + r"]+年", body0[dated[-1].end():cut]):
            dated = []   # 其后又记年数（如“孝文元年，徙燕，二年薨”），非死年
        if dated:
            m = dated[-1]
            c = Clock("高祖")
            tx = m.group(0)
            if tx.startswith("后") and not tx.startswith("后元") and d["始年"] and -140 <= d["始年"] < -86:
                tx = "后元" + tx[1:]
            elif re.match(r"(中|后)[" + NUM + r"]+年", tx) and d["始年"] and d["始年"] < -140:
                tx = ("孝景" if d["始年"] >= -156 else "孝文") + tx
            y, _ = c.read(tx)
            if y is not None:
                d["卒年"], d["卒据"] = y, "格中明言"
                continue
        # 2) 同行下一格之子嗣位之前一年
        kids = [x for x in people[i + 1:i + 3] if x["父"] == i and x["段"] == d["段"] and x["始年"] is not None]
        if kids and d["去位"] == "薨":
            d["卒年"], d["卒据"] = kids[0]["始年"] - 1 - (1 if kids[0]["始年"] == 1 else 0), "子嗣位之前一年"
            continue
        # 3) 在位年数（徙国者合计）
        if d["始年"] is not None:
            body = t[t.find(d["名"]) + len(d["名"]):] if d["名"] and d["名"] in t else t
            body = re.split(r"嗣|立|绍封", body, 1)[-1] if re.search(r"嗣|立|绍封", body) else body
            cnts = [cnum(x) for x in re.findall(r"(?<![高祖帝惠后文景元光朔狩鼎封初汉始和凤平节康爵五露龙永昭宁建河嘉延绥寿摄中])([" + NUM[1:] + r"]+)年", body)]
            cnts = [x for x in cnts if x]
            m2 = re.search(r"凡([" + NUM[1:] + r"]+)年", t)
            if m2:
                n = cnum(m2.group(1))
            elif "徙" in body and len(cnts) > 1:   # 徙国者：后一数大于前一数则为通计，否则相加
                n = cnts[-1] if cnts[-1] > cnts[0] else sum(cnts)
            else:
                n = cnts[0] if cnts else None
            if n:
                d["年数"] = n
                d["卒年"], d["卒据"] = add(d["始年"], n - 1), "在位年数"
    return people
