"""生平时间轴：从引文里取出年份可考的事，按年排列。供 build_site.py 用。

只收原文自带纪年者（“建武二年……”），或在本纪、年表、王莽传、百官公卿表中可承接上文年份者，
以及同段之内句首的“N年”“明年”。没有年份的句子一概不收，不推测；同一年号可指两朝、又无法由其人生卒或时代定夺者也不收。

用法（查看）：python3 scripts/shijian.py 编号…
"""
import functools
import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from corpus import juan_paras


def _era():
    """年号表取自 tools/生卒验算.py（唯一一份）"""
    s = (Path(__file__).resolve().parent / "tools" / "生卒验算.py").read_text(encoding="utf-8")
    g = {}
    exec("import re\n" + s[s.index("# 年号："):s.index("AGE = ")], g)
    return g["ERA"], g["num"]


ERA, num = _era()
N = "[元一二三四五六七八九十]{1,4}"
ERA_RE = "|".join(sorted(ERA, key=len, reverse=True))
# 年号以前的纪年：名 → (元年, 年数)
WANG = {"始皇": (-246, 37), "昭襄王": (-306, 56), "二世": (-209, 3), "高祖": (-206, 12), "孝惠": (-194, 7), "高后": (-187, 8), "文帝": (-179, 16), "文帝后": (-163, 7),
        "景帝": (-156, 7), "景帝中": (-149, 6), "景帝后": (-143, 3)}
W_RE = (r"(?P<w>秦昭(?:襄)?王|秦?始皇(?:帝|皇帝)?|(?:秦)?二世(?:皇帝)?|高祖|高帝|高皇帝|(?<![前后西东蜀秦魏周])汉(?:王|之)?|孝?惠帝?|高后|吕后|孝文(?:皇)?帝?|文帝|孝景(?:皇)?帝?|景帝)"
        r"(?P<s>[前中后]?)(?P<wn>" + N + ")年")
MARK = re.compile(rf"(?P<e>{ERA_RE})(?P<n>{N})年|{W_RE}|(?P<h>(?:^|(?<=[。！？｜”]))(?P<hs>[中后]?)(?P<hn>{N})年(?!之|闲|间))|(?P<m>(?:^|(?<=[。！？]))明年)")
RANGE = {"后汉书": (22, 222), "三国志": (180, 285), "晋书": (184, 422), "汉书": (-210, 25), "史记": (-210, -85)}
JIN = {str(i): x for i, x in enumerate(((180, 251), (251, 265), (265, 290), (290, 307), (306, 317), (317, 326), (325, 345), (344, 371), (371, 396), (396, 420)), 1)}
# 逐年记事、可跨段承接者，及开卷时所处的纪年（史记·7、三国志·32、晋书·1、汉书·99上 叙事跨年而不逐年标出，不在此列）
JI = {("后汉书", x): None for x in "1上 1下 2 3 4 5 6 7 8 9".split()} | {("晋书", x): None for x in JIN if x != "1"} | {("三国志", str(x)): None for x in (1, 2, 3, 4, 33, 47, 48)}
JI |= {("史记", "6"): "始皇", ("史记", "8"): None, ("史记", "9"): "孝惠", ("史记", "10"): "文帝", ("史记", "11"): "景帝"}
JI |= {("汉书", "1上"): "二世", ("汉书", "1下"): "高祖", ("汉书", "2"): "孝惠", ("汉书", "3"): "高后", ("汉书", "4"): "文帝", ("汉书", "5"): "景帝"}
JI |= {("汉书", x): None for x in "6 7 8 9 10 11 12 99中 99下".split()}
NEXT = {"孝惠": "高后", "二世": "高祖", "文帝": "文帝后", "景帝": "景帝中"}
LUN = re.compile("(?:太史公|史臣|赞|评|论|索隐述赞|制)曰|索隐述赞")
MO = re.compile("[崩殂].{0,60}(?:时年|年[一二三四五六七八九十]{2,3}[，。])|(?:^|[。，])葬.{1,5}陵")
BIAO = {("史记", x) for x in ("14", "15", "16", "17", "22")}      # 每行首格为公元前年数
HOU = {("史记", str(x)) for x in range(18, 22)} | {("汉书", x) for x in ("13", "14", "15上", "15下", "16", "17", "18")}   # 侯表：不承接
JINHAO = {"永安": 304, "永兴": 304, "建兴": 313, "太安": 302, "永康": 300, "永宁": 301, "元康": 291, "永和": 345, "太和": 366, "太宁": 323, "咸宁": 275, "永嘉": 307,
          "元兴": 402, "太元": 376, "元熙": 419, "建元": 343, "永昌": 322, "太兴": 318, "泰始": 265, "太始": 265, "隆和": 362, "升平": 357, "建武": 317}
WEI, SHU, WU = ({"甘露": 256, "太和": 227}, {"建兴": 223}, {"建兴": 252, "甘露": 265, "建衡": 269})


def wang(w, s, n):
    k = ("昭襄王" if "昭" in w else "始皇" if "始皇" in w else "二世" if "二世" in w else "孝惠" if "惠" in w else "高后" if "后" in w else
         "文帝" if "文" in w else "景帝" if "景" in w else "高祖")
    if s and s != "前":
        k += s
    if k not in WANG:
        return None
    b, m = WANG[k]
    return (k, b, m) if n <= m else None


def cand(book, juan, e, n):
    """年号 N 年 → 候选 [(年号, 元年, 年数)]"""
    lo, hi = JIN[juan] if book == "晋书" and juan in JIN else RANGE.get(book, (0, 0))
    L = [(e, a, m) for a, m in ERA[e] if n <= m and lo <= a <= hi]
    if len(L) > 1:
        j = int(re.match(r"\d+", juan)[0])
        pref = (WEI if j <= 30 else SHU if j <= 45 else WU) if book == "三国志" else JINHAO if book == "晋书" and 30 < j <= 100 else {}
        if e in pref:
            L = [x for x in L if x[1] == pref[e]]
    return L


def name_of(k, n):
    z = "元" if n == 1 else "".join(("十" if n // 10 == 1 else "一二三四五六七八九"[n // 10 - 1] + "十") if n >= 10 else "") + ("一二三四五六七八九"[n % 10 - 1] if n % 10 else "")
    k = {"始皇": "秦王政", "昭襄王": "秦昭王", "二世": "秦二世", "文帝后": "文帝后", "高后": "吕后", "孝惠": "惠帝", "高祖": "汉"}.get(k, k)
    return k + z + "年"


def plus(b, n):
    y = b + n - 1
    return y + 1 if b < 0 <= y else y


@functools.lru_cache(None)
def speech(book, juan):
    """各段各字是否在诏书、言谈的引号之内（引文跨段者一并计入）"""
    out, inn = [], False
    for p in juan_paras(book, juan):
        L = []
        for ch in p:
            inn = True if ch == "“" else False if ch == "”" else inn
            L.append(inn)
        out.append(L)
    return out


@functools.lru_cache(None)
def marks(book, juan):
    """本卷各段的纪年标记：[[(位置, 候选年 tuple((公元年, 原文纪年)…)), …], …]；位置 0 的标记可由上文承接"""
    P = juan_paras(book, juan)
    carry = (book, juan) in JI
    cur = None                 # 当前纪年 [(k, 元年, 年数)…], n
    if JI.get((book, juan)):
        k = JI[book, juan]
        cur = ([(k, *WANG[k])], 1 if k != "高祖" else 5)
        if k != "高祖":
            cur = (cur[0], 0)
    out = []
    val = lambda c: tuple((plus(b, c[1]), name_of(k, c[1])) for k, b, _ in c[0])
    if (book, juan) in BIAO:
        y = None
        for p in P:
            m = re.match(r"(\d{2,3})｜", p)
            y = -int(m[1]) if m else y
            out.append([(0, ((y, ""),))] if y and "｜" in p else [])
        return out
    if (book, juan) == ("汉书", "19下"):
        for p in P:
            c = p.split("｜")[0]
            h = re.fullmatch(r"(高帝|孝惠|高后|孝文|孝景)", p.strip())
            m = re.fullmatch(rf"({ERA_RE})?(中|后)?({N})年?", c) if "｜" in p else None
            if h:
                k = {"高帝": "高祖", "孝文": "文帝", "孝景": "景帝"}.get(h[1], h[1])
                cur = ([(k, *WANG[k])], 0)
            elif m:
                n = num(m[3])
                if m[1]:
                    L = cand(book, juan, m[1], n)
                    cur = (L, n) if L else None
                elif cur and m[2]:
                    k = cur[0][0][0][:2] + m[2]
                    cur = ([(k, *WANG[k])], n) if k in WANG else None
                elif cur:
                    cur = (cur[0], n) if all(n <= x[2] for x in cur[0]) else None
                out.append([(0, val(cur))] if cur else [])
                continue
            out.append([])
        return out
    lie = None; since = 99     # 列传：只供后几段句首的“N年”承接，遇另一人起传即断
    for p in P:
        if carry and LUN.match(p):
            cur = None
        L = [(0, val(cur))] if carry and cur and cur[1] else []
        since += 1
        if re.match(r"[^，。]{0,14}[字讳][^，。]{1,3}[，。]|[^，。]{2,4}，", p) and not re.match(r"[中后]?" + N + "年", p) or since > 6:
            lie = None
        c = cur if carry else lie
        depth = [0]
        for ch in p:
            depth.append(depth[-1] + (ch in "“‘") - (ch in "”’"))
        for m in MARK.finditer(p):
            ins = depth[m.start()] > 0
            new = None
            if m["e"]:
                n = num(m["n"]); x = cand(book, juan, m["e"], n)
                new = (x, n) if x else None
            elif m["w"]:
                if book not in ("史记", "汉书"):
                    continue
                n = num(m["wn"]); x = wang(m["w"], m["s"], n)
                if not x:
                    continue
                new = ([x], n)
            elif (book, juan) in HOU or ins or not c:
                continue
            elif m["h"]:
                n = num(m["hn"])
                k0 = c[0][0][0]
                if m["hs"]:
                    k = k0[:2] + m["hs"]
                    if k not in WANG or n > WANG[k][1]:
                        continue
                    new = ([(k, *WANG[k])], n)
                elif n == 1:
                    if not carry:
                        c = None
                        continue
                    if c[1] == 0:
                        new = (c[0], 1)
                    elif k0 in NEXT and len(c[0]) == 1 and k0 != "景帝":
                        new = ([(NEXT[k0], *WANG[NEXT[k0]])], 1)
                    else:
                        c = None; cur = None if carry else cur
                        continue
                elif n < c[1] or n > max(x[2] for x in c[0]):      # 已改元而未写明
                    new = None
                else:
                    new = (c[0], n)
            elif m["m"]:
                if not carry and since:      # “明年”只在同段之内承接
                    continue
                n = c[1] + 1
                new = (c[0], n)
                L.append((m.start(), tuple((plus(b, n), name_of(k, n) if n <= mm else "明年") for k, b, mm in c[0])))
                c = new
                if carry:
                    cur = new
                continue
            if not new:
                c = None
                if carry and not m["e"]:
                    cur = None
                L.append((m.start(), ()))
                continue
            L.append((m.start(), val(new)))
            hui = carry and m.start() and p[m.start() - 1] in "以于自至从及"
            if hui and (j := p.find("。", m.end())) > 0:      # 追叙只管本句
                L.append((j + 1, val(cur) if cur and cur[1] else ()))
            if not ins and not hui:   # 诏书言谈、追叙（“以秦昭王四十八年生”）里的年份不影响承接
                c = new
                since = 0
                if carry:
                    cur = new
        lie = c
        if carry and MO.search(p):      # 帝崩以后是追叙与论赞，不再承接
            cur = None
        out.append(L)
    return out


SPAN = {"战国": (-480, -200), "春秋": (-771, -450), "东周": (-771, -250), "西周": (-900, -770), "秦": (-330, -200), "秦末楚汉之际": (-260, -150), "西汉": (-215, 25), "新莽两汉之际": (-20, 60),
        "东汉": (5, 225), "三国": (180, 285), "西晋": (230, 325), "东晋": (290, 425), "十六国": (285, 440)}


def bounds(meta, period):
    z = meta.get("生卒") or {}
    def yr(k):
        m = re.search(r"(前)?(\d+)年", str((z.get(k) or {}).get("公元", "")))
        return m and (-int(m[2]) if m[1] else int(m[2]))
    b, d = yr("生"), yr("卒")
    lo, hi = SPAN.get(period(meta.get("时代", "")), (-900, 450))
    return b if b is not None else max(lo, d - 90) if d is not None else lo, d, hi if d is None else d


def clip(s, keys=(), n=86):
    k = min((s.find(x) for x in keys if x in s), default=0)
    if k > 60:                 # 本人在长句之后，从提到他的那一分句起
        s = "……" + s[max(s.rfind(c, 0, k) for c in "。，；、｜") + 1:]
    s = re.sub(r"（\(.*?\)）|[【】]", "", s).strip("｜ ").replace("｜", " ")
    if len(s) <= n:
        return s
    k = max(s.rfind(c, 20, n) for c in "。！？；")
    return s[:k + 1] + "……" if k > 0 else s[:n] + "……"


def pieces(q):
    """一条引文 → [(候选年, 原文片段, 段号)]"""
    P = juan_paras(q["book"], q["juan"])
    MK = marks(q["book"], q["juan"])
    left = q["text"]
    for pn in range(q["lo"], q["hi"] + 1):
        p = P[pn - 1]
        if q["lo"] == q["hi"]:
            a = p.find(left); b = a + len(left)
            if a < 0:
                return
        else:       # 跨段：逐段切下
            a = 0 if pn > q["lo"] else next((i for i in range(len(p)) if left.startswith(p[i:])), -1)
            if a < 0:
                return
            b = min(len(p), a + len(left)); left = left[b - a:]
        L = MK[pn - 1]
        for i, (pos, ys) in enumerate(L):
            end = L[i + 1][0] if i + 1 < len(L) else len(p)
            if end <= a or pos >= b or pos == end:
                continue
            if pos < a and (q["book"], q["juan"]) not in JI and (q["book"], q["juan"]) not in BIAO and (q["book"], q["juan"]) != ("汉书", "19下"):
                continue      # 列传中承接引文之外的年份，不可靠
            if speech(q["book"], q["juan"])[pn - 1][max(pos, 0):pos + 1] == [True]:
                continue      # 诏书、奏疏、言谈中追述的年份，多不是本人的事
            # 年份前的半句（“以建武二年”“至永平中”）一并带上
            s = max(a, pos)
            while s > a and p[s - 1] not in "。！？；｜，“”":
                s -= 1
            e = min(b, end)
            if e < b and e < len(p) and p[e - 1] not in "。！？；｜”":
                t = max(p.rfind(c, s, e) for c in "。！？；，")
                e = t + 1 if t > s else e
            yield ys, p[s:e], pn


def events(meta, parts, period):
    """→ [(公元年, 纪年, [(片段, 引文)…], 是否身后)]，按年先后"""
    lo, d, hi = bounds(meta, period)
    nm = re.sub(r"（.*", "", meta["姓名"])
    keys = {nm} | {x for x in [*(meta.get("别称") or []), *str(meta.get("字") or "").split("、")] if len(x) > 1}
    rows = {}
    for sec in ("main", "互见"):
        for q in parts.get(sec, []):
            if "h" in q or q["book"] not in RANGE:
                continue
            try:
                L = list(pieces(q))
            except (KeyError, IndexError, FileNotFoundError):
                continue
            key = (q["book"], q["juan"])
            if sec == "互见" and not (key in JI or key in BIAO or key == ("汉书", "19下")):
                continue           # 他人列传、志中提到其名者，年份多属他事
            for ys, t, pn in L:
                if key in BIAO or key == ("汉书", "19下"):
                    X = [x for x in t.split("｜") if len(x) > 4]
                    t = "｜".join([x for x in X if any(k in x for k in keys)] or X)
                    if key in (("史记", "14"), ("史记", "15")):       # 格首是该国君在位年数，不是正文
                        t = "｜".join(re.sub(rf"^{N}(?:。|(?![年月国晋世人月家]))", "", x) for x in t.split("｜"))
                if sec == "互见":
                    p, u = juan_paras(*key)[pn - 1], ""
                    yan = speech(*key)[pn - 1]
                    for x in re.findall(r"[^。！？｜]*[。！？｜]*", t):
                        k = min((x.find(k) for k in keys if k in x), default=-1)
                        if k >= 0:
                            i = p.find(x)
                            if i >= 0 and yan[i + k]:       # 诏书、言谈中提到的，多是追叙
                                t = ""
                            else:
                                u += x
                    if not u and len(q["text"]) > 60:
                        continue
                    t = u or t
                    if not t:
                        continue
                if re.match("[“”]*(?:初|始|先是)[，,]", t) or len(re.sub(rf"({ERA_RE})?{N}年|[一二三四五六七八九十正]+月|[春夏秋冬，。以也]", "", t)) < 2:
                    continue           # 追叙旧事，或只剩年月
                inn = [y for y in ys if lo <= y[0] <= hi]
                after = [y for y in ys if d is not None and d < y[0] <= d + 120] if not inn and sec == "main" else []
                y = inn or after
                if len({x[0] for x in y}) != 1 or not t:
                    continue
                y = y[0]
                R = rows.setdefault(y[0], {"纪年": [], "条": [], "身后": bool(after)})
                if y[1] and y[1] not in R["纪年"] and y[1] != "明年":
                    R["纪年"].append(y[1])
                c = clip(t, keys if sec == "互见" else ())
                if not any(c[:14] in o[0] or o[0][:14] in c for o in R["条"]) and (sec == "main" or sum(o[2] for o in R["条"]) < 2):
                    R["条"].append((c, dict(q, lo=pn, hi=pn), sec == "互见"))
    return [(y, "／".join(r["纪年"][:2]), [x[:2] for x in r["条"]], r["身后"]) for y, r in sorted(rows.items()) if r["条"]]


def show_year(y):
    return f"前{-y}年" if y < 0 else f"{y}年"


CAP = 4


def block(ev, cite, open_=False):
    """人物页上的时间轴；cite(q) → 出处链接"""
    E = html.escape
    n = len(ev)
    out, shen = [], False
    for y, jn, L, after in ev:
        if after and not shen:
            out.append('<li class="tl-sep">身后</li>'); shen = True
        out.append(f'<li><div class="tl-y">{show_year(y)}<small>{E(jn)}</small></div><div class="tl-e">' +
                   "".join(f"<p>{E(t)} {cite(q)}</p>" for t, q in L[:CAP]) +
                   (f'<p class=sub>同年另有 {len(L) - CAP} 条，见下文</p>' if len(L) > CAP else "") + "</div></li>")
    return (f'<details class="tl" data-pagefind-ignore{" open" if open_ else ""}><summary>生平时间轴（{n} 个年份）</summary>'
            f'<p class=sub>只列原文写明年份的事；没有年份的不列，请看下面的传。</p><ol>{"".join(out)}</ol></details>')


if __name__ == "__main__":
    import build_site as B
    want = set(sys.argv[1:])
    for p in sorted((B.ROOT / "人物").glob("*/[!_]*.md")):
        if re.search(r"^id: (\S+)", p.read_text(encoding="utf-8")[:300], re.M)[1] in want:
            meta, body = B.read_doc(p)
            print("##", meta["id"], meta["姓名"])
            for y, jn, L, after in events(meta, B.parse_body(body), B.period):
                for t, q in L:
                    print(" ", "身后" if after else "", show_year(y), jn, t[:70], B.cite_label(q))
