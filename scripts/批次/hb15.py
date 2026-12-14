"""汉书卷15上下 王子侯表：解析结果与已立传人物对应"""
import sys, glob, re, os
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from hanbiao import parse_hou

FIX = {"15上": {62: [("五年乙巳", "五月乙巳")]}}


def rows():
    R = []
    for f in glob.glob("人物/*/_*人物表.tsv"):
        for l in open(f, encoding="utf-8").read().splitlines()[1:]:
            c = l.split("\t")
            if len(c) >= 5 and not l.startswith("#"):
                R.append(dict(id=c[0], 正名=c[1], 称=c[2], 备注=c[3], 状态=c[4], 表=f))
    return R


def base(n):
    return re.sub(r"（.*?）$", "", n)


def sim(a, b):
    return a == b or (len(a) == len(b) and len(a) >= 2 and sum(x == y for x, y in zip(a, b)) >= len(a) - 1)


def resolve(juan, OVR=None):
    ps = parse_hou(juan, weici=(juan == "15上"), fix=FIX.get(juan))
    R = rows()
    by = {}
    for r in R:
        by.setdefault(base(r["正名"]), []).append(r)
    res = []
    for i, d in enumerate(ps):
        if OVR and i in OVR:
            res.append(OVR[i]); continue
        nm = d["名"]
        full = nm if nm.startswith(("傅",)) else "刘" + nm
        hao = d["号"]
        cands = [r for r in by.get(full, []) if r["状态"] == "已立传"]
        good = []
        for r in cands:
            m = re.search(r"（(.*?)侯）", r["正名"])
            keys = [m.group(1)] if m else []
            keys.append(re.sub(r"[^侯]?侯$", "", r["称"]).rstrip("侯"))
            keys.append(r["称"].split("侯")[0])
            if any(k and (sim(k, hao) or sim(k[:-1], hao) or k.startswith(hao)) for k in keys):
                good.append(r)
        res.append(good[0]["正名"] if len(good) == 1 else (good if good else None))
    return ps, res


if __name__ == "__main__":
    j = sys.argv[1]
    ps, res = resolve(j)
    for i, (d, r) in enumerate(zip(ps, res)):
        if isinstance(r, list) or (r is None and (d["始年"] is None or d["始年"] < -100) ) or "-v" in sys.argv:
            print(i, d["段"], d["世"], d["号"] + d["谥"] + "侯" + d["名"], d["始年"], "→", [x["正名"] for x in r] if isinstance(r, list) else r)
    print("已有", sum(1 for r in res if isinstance(r, str)), "新", sum(1 for r in res if r is None), "歧", sum(1 for r in res if isinstance(r, list)))


# ───── 与史记侯表对齐（史汉名、号多异文，按属、号、名、封年综合打分）─────
NORM = str.maketrans({"歳": "岁", "臯": "皋", "玆": "兹", "閒": "间", "闲": "间", "彊": "强", "釐": "厘", "淯": "育", "䜌": "栾"})


def nz(s):
    return (s or "").translate(NORM).rstrip("。")


def sj_people():
    import importlib, io, contextlib
    out = []
    for b in ("batch23", "batch25"):
        src = open(f"scripts/批次/{b}.py", encoding="utf-8").read()
        src = src.split("n, h, _ = houzhuan.run(cfg)")[0].split("houzhuan.run(cfg)")[0]
        g = {}
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(src, b, "exec"), g)
        import houzhuan
        for r in houzhuan.people(g["cfg"]):
            sh = r["格"][1]
            out.append(dict(卷=g["cfg"]["juan"], 段=r["段"], 国=nz(r["国"]), 属=nz(sh), 人=[dict(名=nz(p["full"][1:] if p["full"].startswith("刘") else p["full"]), 文件=p["文件"], 元年=p["元年"]) for p in r["人"]]))
    return out


def score(a, b):
    s = 0
    if a["属"] and nz(b["属"]) and (a["属"] == nz(b["属"]) or a["属"].replace("子", "") in nz(b["属"]) ):
        s += 3
    h1, h2 = a["国"], nz(b["号"])
    if h1 == h2:
        s += 2
    elif len(h1) == len(h2) and sum(x == y for x, y in zip(h1, h2)) >= 1:
        s += 1
    n1, n2 = a["人"][0]["名"], nz(b["名"])
    if n1 == n2:
        s += 2
    elif n1 and n2 and (n1[0] == n2[0] or n1[-1] == n2[-1] or n1 in n2 or n2 in n1):
        s += 1
    y1, y2 = a["人"][0]["元年"], b["始年"]
    if y1 and y2 and -y1 == y2:
        s += 1
    return s


FORCE = {13: ("19", "瓜丘"), 37: ("19", "沈犹"), 55: ("21", "秩阳"), 116: ("21", "五㯫"), 117: ("21", "富"), 154: ("21", "运平"), 160: ("21", "广陵"),
         164: ("21", "高平"), 166: ("21", "千钟"), 188: ("21", "安郭"), 204: ("21", "石洛"), 205: ("21", "扶㴆"), 223: ("21", "甘井"), 224: ("21", "襄陵")}
NOFORCE = {21}


def align(ps):
    A = sj_people()
    rowsB = {}
    for i, d in enumerate(ps):
        rowsB.setdefault(d["行"], []).append(i)
    pairs = []
    for rid, idx in rowsB.items():
        b = ps[idx[0]]
        for ai, a in enumerate(A):
            sc = score(a, b)
            if sc >= 5:
                pairs.append((sc, rid, ai))
    pairs = [x for x in pairs if ps[rowsB[x[1]][0]]["段"] not in NOFORCE | set(FORCE)]
    for rid, idx in rowsB.items():
        f = FORCE.get(ps[idx[0]]["段"])
        if f:
            ai = next(k for k, a in enumerate(A) if a["卷"] == f[0] and a["国"] == f[1])
            pairs.append((99, rid, ai))
    pairs.sort(reverse=True)
    usedA, usedB, M = set(), set(), {}
    for sc, rid, ai in pairs:
        if rid in usedB or ai in usedA:
            continue
        usedA.add(ai); usedB.add(rid); M[rid] = (A[ai], sc)
    out = {}
    for rid, (a, sc) in M.items():
        idx = rowsB[rid]
        sjp = a["人"]
        out[idx[0]] = sjp[0]["文件"]
        rest = sjp[1:]
        for i in idx[1:]:
            n2 = nz(ps[i]["名"])
            hit = next((p for p in rest if p["名"] == n2), None) or next((p for p in rest if len(p["名"]) == len(n2) and sum(x == y for x, y in zip(p["名"], n2)) >= len(n2) - 1 and len(n2) > 1), None)
            if not hit and ps[i]["始年"]:
                hit = next((p for p in rest if p["元年"] and -p["元年"] == ps[i]["始年"]), None)
            if hit:
                out[i] = hit["文件"]; rest.remove(hit)
    return out, M, A


NAMEOK = {"15上": {7, 22, 26}}
PIDX = {"15上": {0: "刘信", 1: "刘仲", 2: "刘濞"}}
ROWHEIR = {"15上": {36: {"登": "刘澄", "嘉": "刘发（红侯）", "章": "刘章（红侯）"}}}


def final(juan):
    ps = parse_hou(juan, weici=(juan == "15上"), fix=FIX.get(juan))
    res = [None] * len(ps)
    if juan == "15上":
        out, M, A = align(ps)
        for i, f in out.items():
            res[i] = f
    _, byname = resolve(juan)
    how = {}
    for i, d in enumerate(ps):
        if res[i]:
            how[i] = "对齐"
        elif isinstance(byname[i], str) and d["段"] in NAMEOK.get(juan, ()):
            res[i] = byname[i]; how[i] = "同名"
        h = ROWHEIR.get(juan, {}).get(d["段"], {})
        if d["名"] in h:
            res[i] = h[d["名"]]; how[i] = "指定"
        if i in PIDX.get(juan, {}):
            res[i] = PIDX[juan][i]; how[i] = "指定"
    return ps, res, how
