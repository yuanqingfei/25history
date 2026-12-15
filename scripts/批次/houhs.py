"""汉书侯表立传通用流程（卷15上下 王子侯表，及其后功臣表、外戚恩泽侯表）。

  · 已立传者（多为史记侯表中人）：本表所在格补为互见；
  · 其余首封、嗣侯在此立传：正文为“属”格与本人所在格；卒年取表中明言之年、子嗣位之前一年或在位年数；
  · 侯表嗣侯世系无列传叙事，依编写规范暂不立家族。
"""
import os, re, sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from corpus import juan_paras, ROOT
from lizhuan import mark_built
from stubkit import W, L, load_ids, built, dz, WEIPING
from addhx import add
from hanbiao import ce


def epoch(y):
    if y is None:
        return None
    return ("西汉初" if y < -179 else "西汉文景时" if y < -140 else "西汉武帝时" if y < -86 else "西汉昭宣时" if y < -48
            else "西汉元成时" if y < -6 else "西汉哀平时" if y < 9 else "新莽时" if y < 25 else "东汉初")


def bc(y):
    """公元整数 → dz 用年（正为前，负为后）"""
    return -y


def where(nm):
    for b in ("史记", "汉书"):
        if os.path.exists(ROOT / "人物" / b / f"{nm}.md"):
            return b
    return None


def daibu(name, locs):
    """登记待本传立传时并入的互见"""
    p = ROOT / "docs" / "待补互见.tsv"
    lines = p.read_text(encoding="utf-8").splitlines()
    have = set(lines)
    add_ = [f"{name}\t{l}" for l in locs if f"{name}\t{l}" not in have]
    if add_:
        p.write_text("\n".join(lines + add_) + "\n", encoding="utf-8")
    return len(add_)


def run(juan, ps, res, roster, prefix, start=0, NAME=None, NOTE=None, 身份="宗室", sur="刘", other_rosters=(), DEFER=None):
    """DEFER：{序号: (正名, 本传说明, 已有编号或 None)}——他卷有本传者，只编号（或沿用旧号），表格单元格登记为待补互见"""
    DEFER = DEFER or {}
    """ps/res：hanbiao.parse_hou 之结果及已立传对应（文件名或 None）。返回 (立传数, 互见数, 末号)"""
    T = juan_paras("汉书", juan)
    NAME, NOTE = NAME or {}, NOTE or {}

    def cell(pn, k):
        return L("汉书", juan, pn, T[pn - 1].split("｜")[k])

    # 定名
    names = {}
    for i, (d, r) in enumerate(zip(ps, res)):
        if r:
            continue
        if i in DEFER:
            names[i] = DEFER[i][0]; continue
        if i in NAME:
            names[i] = NAME[i]; continue
        nm = d["名"]
        if d.get("复家"):
            f = d["他"][0]
            fn = re.sub(r"（.*?）$", "", res[f] or names.get(f) or (ps[f].get("姓", "") + ps[f]["名"]))
            names[i] = f"{d.get('姓', '')}{nm}（{fn}{d['关系']}）"
            continue
        hao = d["号"] or (ps[d["父"]]["号"] if d["父"] is not None else "")
        names[i] = (f"{d.get('姓') or sur}{nm}（{hao}侯）" if nm else f"{hao}{d['谥']}侯")
    # 编号：沿用旧表
    rp = ROOT / "人物" / roster
    old = {}
    if rp.exists():
        for ln in rp.read_text(encoding="utf-8").splitlines()[1:]:
            c = ln.split("\t")
            if len(c) > 1 and c[0].startswith(prefix):
                old[c[1]] = c[0]
    k = max([start] + [int(v.split("-")[1]) for v in old.values()])
    rows, ids = [], {}
    for i in sorted(names):
        n = names[i]
        if n in ids:
            continue
        if i in DEFER and DEFER[i][2]:   # 已有编号（他表），不另编
            ids[n] = DEFER[i][2]; continue
        if n in old:
            ids[n] = old[n]
        else:
            k += 1; ids[n] = f"{prefix}-{k:03d}"
        d = ps[i]
        if i in DEFER:
            rows.append(f"{ids[n]}\t{n}\t{(d['号'] or '') + d['谥'] + '侯'}\t{DEFER[i][1]}\t待立传\t"); continue
        rows.append(f"{ids[n]}\t{n}\t{d['称'] if d.get('复家') else (d['号'] or '') + d['谥'] + '侯'}\t{'复家' if d.get('复家') else '首封' if d['世'] == 1 else '嗣侯'}\t待立传\t")
    rp.write_text("编号\t正名\t本卷称谓\t备注\t状态\t文件\n" + "\n".join(rows) + "\n", encoding="utf-8")
    load_ids(roster, *other_rosters)

    n_new = n_hx = 0
    for i, (d, r) in enumerate(zip(ps, res)):
        pn = d["段"]
        locs = []
        if d["世"] == 1 and d["父"] is None and d["他"] is None and d["栏"] >= 2:
            c = T[pn - 1].split("｜")
            if c[1].strip():
                locs.append(cell(pn, 1))
        if T[pn - 1].split("｜")[d["栏"]].strip():
            locs.append(cell(pn, d["栏"]))
        if r:
            n_hx += add(r, *locs, book=where(r) or "汉书")
            continue
        if i in DEFER:
            n_hx += daibu(DEFER[i][0], locs)
            continue
        nm = names[i]
        hao = d["号"]
        meta = dict(别称=sorted({f"{hao}侯"} | ({f"{hao}{d['谥']}侯"} if d["谥"] else set())), 身份=身份, **WEIPING)
        root = i
        while ps[root]["父"] is not None:
            root = ps[root]["父"]
        if d.get("复家"):
            f = d["他"][0]
            fn = re.sub(r"（.*?）$", "", res[f] or names.get(f) or "")
            meta["备注"] = f"{fn}之{d['关系']}；表载“{d['称']}”"
            meta["别称"] = []
            meta["身份"] = "士民"
        elif d["世"] == 1 and d["父"] is None and d["他"] is None:
            meta["备注"] = (f"{d['属']}；" if d.get("属") else "") + f"封{hao}侯" + (f"，谥{d['谥']}" if d["谥"] else "")
        else:
            pi = d["父"] if d["父"] is not None else (d["他"][0] if d["他"] else None)
            pn_ = (res[pi] or names.get(pi)) if pi is not None else None
            pnm = re.sub(r"（.*?）$", "", pn_) if pn_ else "前侯"
            if d["父"] is not None:
                meta["备注"] = f"{pnm}之子（据表列世次），嗣为{hao}侯"
            elif d["他"] and d["他"][1] and d["他"][1] != "同格相继":
                meta["备注"] = f"以{d['他'][1]}继{pnm}为{hao}侯"
            else:
                meta["备注"] = f"继{pnm}为{hao}侯"
            if d["谥"]:
                meta["备注"] += f"，谥{d['谥']}"
        if i in NOTE:
            meta["备注"] += "；" + NOTE[i]
        if d["卒年"] is not None:
            y = d["卒年"]
            if d["卒据"] == "格中明言":
                tx = d["格"]
                cut = min([tx.find(x) for x in ("薨", "自杀", "诛", "死", "所杀", "要斩", "弃市") if x in tx] or [len(tx)]) + 1
                meta["生卒"] = {"生": None, "卒": dz(bc(y), tx[:cut].strip("，"), f"表中明言其年，即{ce(y)}", cell(pn, d["栏"]))}
            elif d["卒据"] == "子嗣位之前一年":
                kid = next(x for x in ps[i + 1:i + 3] if x["父"] == i)
                meta["生卒"] = {"生": None, "卒": dz(bc(y), "嗣侯元年之前一年", f"表中{kid['称']}嗣于{ce(kid['始年'])}，则{re.sub(r'（.*?）$', '', nm)}卒于其前一年", cell(kid["段"], kid["栏"]))}
            elif d["卒据"] == "在位年数" and d["始年"] is not None:
                meta["生卒"] = {"生": None, "卒": dz(bc(y), f"{d['年数']}年薨", f"{'封' if d['世'] == 1 else '嗣'}于{ce(d['始年'])}，在位{d['年数']}年，卒于{ce(y)}", cell(pn, d["栏"]))}
        if d.get("复家"):
            meta["检索词"] = [nm.split("（")[0]]
        elif "（" in nm:
            meta["检索词"] = ([f"{hao}侯{d['名']}"] + ([f"{hao}侯{d['姓']}{d['名']}"] if d.get("姓") else [])) if d["名"] else [f"{hao}侯"]
        else:
            meta["检索词"] = [nm]
        t = epoch(d["始年"])
        if not t:
            j, g = i, 0
            while j is not None and ps[j]["始年"] is None:
                j = ps[j]["父"] if ps[j]["父"] is not None else (ps[j]["他"][0] if ps[j]["他"] else None); g += 1
            t = epoch(ps[j]["始年"] + 25 * g) if j is not None else None
        if "今见" in d["格"] or "建武" in d["格"]:
            t = "东汉初"
        elif "王莽" in d["格"] or (d["卒年"] is not None and d["卒年"] > 0 and d["卒年"] < 9):
            t = "西汉末"
        t = t or "西汉"
        W(nm, meta, main=locs, 时代=t, first="汉书", scan_note="无")
        n_new += 1
    mark_built(roster, built)
    return n_new, n_hx, k
