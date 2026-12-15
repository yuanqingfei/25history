"""汉书功臣表（卷16、17）、外戚恩泽侯表（卷18）与史记侯表已立传者对齐"""
import sys, re, io, contextlib
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from hanbiao import parse_hou
from hb15 import nz


def sj_people(batches):
    import houzhuan
    out = []
    for b in batches:
        src = open(f"scripts/批次/{b}.py", encoding="utf-8").read()
        src = re.split(r"\n[^\n]*houzhuan\.run\(cfg\)", src)[0]
        g = {}
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(src, b, "exec"), g)
        for r in houzhuan.people(g["cfg"]):
            out.append(dict(卷=g["cfg"]["juan"], 段=r["段"], 国=nz(r["国"]), 人=[dict(名=nz(p["full"]), 文件=p["文件"], 元年=p["元年"]) for p in r["人"]]))
    return out


HEIR_FORCE = {}


def surname_of(a):
    from hanbiao import surname
    return surname(a["人"][0]["名"])


def nsim(a, b):
    return a == b or (len(a) == len(b) and len(a) >= 2 and sum(x == y for x, y in zip(a, b)) >= len(a) - 1)


def score(a, b):
    s = 0
    h1, h2 = a["国"], nz(b["号"])
    if h1 == h2 or h1.startswith(h2) or h2.startswith(h1):
        s += 2
    elif len(h1) == len(h2) and sum(x == y for x, y in zip(h1, h2)) >= 1:
        s += 1
    n1, n2 = a["人"][0]["名"], nz(b["姓"] + b["名"])
    if n1 == n2:
        s += 3
    elif nsim(n1, n2) or (n1[1:] == n2[1:] and len(n1) > 1):
        s += 2
    y1, y2 = a["人"][0]["元年"], b["始年"]
    if y1 and y2 and -y1 == y2:
        s += 1
    return s


def align(ps, batches, FORCE=None, NOFORCE=(), th=4):
    A = sj_people(batches)
    rowsB = {}
    for i, d in enumerate(ps):
        rowsB.setdefault(d["行"], []).append(i)
    pairs = []
    for rid, idx in rowsB.items():
        b = ps[idx[0]]
        if b["段"] in NOFORCE or b["段"] in (FORCE or {}):
            continue
        for ai, a in enumerate(A):
            sc = score(a, b)
            if sc >= th:
                pairs.append((sc, rid, ai))
    for rid, idx in rowsB.items():
        f = (FORCE or {}).get(ps[idx[0]]["段"])
        if f:
            ai = next(k for k, a in enumerate(A) if a["卷"] == f[0] and a["国"] == f[1] and (len(f) < 3 or a["人"][0]["名"] == f[2]))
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
        out[idx[0]] = a["人"][0]["文件"]
        rest = list(a["人"][1:])
        seen = {}
        heirs = [i for i in idx[1:] if not ps[i].get("复家")]
        fx = nz(a["人"][0]["名"])[:len(ps[idx[0]]["姓"])] if ps[idx[0]]["姓"] else ""
        sjx = lambda p: p["名"][len(surname_of(a)):] if p["名"].startswith(surname_of(a)) else p["名"][1:]
        for rnd in (1, 2, 3):
            for i in heirs:
                if i in out:
                    continue
                n2 = nz(ps[i]["姓"] + ps[i]["名"]); g2 = nz(ps[i]["名"])
                if (ps[idx[0]]["段"], g2) in HEIR_FORCE:
                    out[i] = HEIR_FORCE[(ps[idx[0]]["段"], g2)]; continue
                if g2 in seen:
                    out[i] = seen[g2]; continue
                hit = None
                if rnd == 1:
                    hit = next((p for p in rest if p["名"] == n2), None) or next((p for p in rest if nsim(p["名"], n2) and len(n2) > 2), None)
                elif rnd == 2 and ps[i]["始年"]:
                    hit = next((p for p in rest if p["元年"] and abs(-p["元年"] - ps[i]["始年"]) <= 1), None)
                elif rnd == 3:
                    hit = next((p for p in rest if sjx(p) and g2 and (g2.endswith(sjx(p)) or sjx(p).endswith(g2))), None)
                if hit:
                    out[i] = hit["文件"]; rest.remove(hit); seen[g2] = hit["文件"]
    return out, M, A
