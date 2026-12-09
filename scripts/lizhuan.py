"""立传辅助：按“规格”生成人物文件（YAML 头 + 正文定位符），供逐人立传时调用。

规格中的引文用 S(书, 卷, 段, 起始字串[, 结束字串]) 生成：取起始字串所在整句（到结束字串所在句为止）。
全史扫描结果由 scan.py 计算后写入 YAML。写完后统一运行 reanchor.py / verify.py。

用法（在 Python 中）：
    from lizhuan import S, P, write_person
    write_person("史记", dict(id=..., 姓名=..., ...), main=[S(...)], houshi=[...], pingping=[...], huxian=[...])
"""
import re, sys
from pathlib import Path
import yaml
sys.path.insert(0, str(Path(__file__).parent))
from corpus import ROOT, juan_paras
from scan import sentence, scan

ORDER = ["id", "姓名", "无名", "别称", "籍贯", "时代", "生卒", "身份", "类传", "品评", "品评依据类型", "推断理由", "备注",
         "出现卷", "已查", "检索词", "检索排除", "全史扫描", "异文", "消歧", "待补", "校对状态"]


class _D(yaml.SafeDumper):
    pass


_D.add_representer(list, lambda d, x: d.represent_sequence(
    "tag:yaml.org,2002:seq", x, flow_style=all(isinstance(i, (int, str)) and len(str(i)) < 12 for i in x)))


def S(b, j, pn, k1, k2=None):
    """起始字串所在整句（至结束字串所在句）的定位符"""
    paras = juan_paras(b, j)
    p = paras[pn - 1]
    i = p.find(k1)
    assert i >= 0, (b, j, pn, k1)
    a, e = sentence(p, i, i + len(k1))
    if k2:
        i2 = p.find(k2, i)
        assert i2 >= 0, (b, j, pn, k2)
        _, e = sentence(p, i2, i2 + len(k2))
    s, ps = p[a:e], str(pn)
    if e == len(p) and p[-1] not in "。！？﹖”’）" and pn < len(paras):   # 底本误断段：接到下一段句末
        nxt = paras[pn]
        k = min([x for x in (nxt.find(c) for c in "。！？﹖") if x >= 0] or [len(nxt) - 1])
        while k + 1 < len(nxt) and nxt[k + 1] in "”’）":
            k += 1
        s, ps = s + nxt[:k + 1], f"{pn}-{pn + 1}"
    while s and s[0] in "”’":
        s = s[1:]
    return f"{b}·{j}·{ps}｜{s}"


def P(b, j, pn):
    """整段"""
    return f"{b}·{j}·{pn}｜{juan_paras(b, j)[pn - 1]}"


def juans_of(locs):
    out = {}
    for l in locs:
        b, j = l.split("·")[:2]
        out.setdefault(b, [])
        if j not in out[b]:
            out[b].append(j)
    return out


# 学说推演而非史实记载的段落：只入互见，不入正文（见编写规范 3c）
#   汉书律历志《世经》以五德相生排列古帝（汉书·21下·172—183）
def is_theory(loc):
    b, j, pn = loc.split("｜")[0].split("·")[:3]
    try:
        n = int(pn.split("-")[0])
    except ValueError:
        return False
    return b == "汉书" and j == "21下" and 172 <= n <= 183


def H(title):
    """正文分节小标题（按人生阶段或事件），写作“### 标题”"""
    return "### " + title


# 他人言谈中的引述、他篇的概括复述：只入互见，不入正文（见编写规范 3d-4）
YINSHU = {   # (书, 卷, 段): 言者（对言者本人而言是其言行，仍入正文）
    ("史记", "3", 10): {"汤"}, ("史记", "13", 6): set(), ("史记", "13", 7): set(), ("史记", "28", 4): set(),
    ("史记", "31", 32): {"伍子胥", "伍员", "夫差", "伯嚭", "后缗"}, ("史记", "33", 10): {"周公", "周公旦"}, ("史记", "34", 3): {"周公", "周公旦", "召公", "召公奭"},
    ("史记", "38", 10): {"箕子"}, ("史记", "40", 38): {"伍举", "楚灵王", "灵王（楚）"}, ("史记", "47", 13): {"孔子", "仲尼", "吴使", "防风氏"},
    ("史记", "49", 2): {"末喜"}, ("史记", "83", 8): {"鲁仲连", "夷维子"}}


def is_yinshu(loc, names=()):
    b, j, pn = loc.split("｜")[0].split("·")[:3]
    try:
        k = (b, j, int(pn.split("-")[0]))
    except ValueError:
        return False
    return k in YINSHU and not (YINSHU[k] & set(names))


GENERIC_NOTES = ("侯者年表中人，他书多仅见汉书功臣表", "侯者年表中人，他书多仅见汉书诸侯表", "褚先生补表中人", "褚先生补")
"""以上为批量立传时的统称，并非逐条复核之说明"""


def write_person(first_book, meta, main, houshi=(), pingping=(), huxian=(), scan_note="无", reviewed=None):
    meta = dict(meta)
    heads = [l for l in main if l.startswith("### ")]
    moved = [l for l in main if l not in heads and (is_theory(l) or is_yinshu(l, [meta.get("姓名", "")] + list(meta.get("别称") or [])))]
    main = [l for l in main if l not in moved]
    huxian = moved + [l for l in huxian if l not in moved]
    meta.setdefault("生卒", {"生": None, "卒": None})
    meta.setdefault("校对状态", "据 TLS 中华书局点校本（简体工作文本）；已对校")
    from caiding import load as _cd_load, apply_ruling as _cd_apply   # 用户改判优先于自动品评
    _cd_apply(meta, _cd_load().get(meta.get("id")))
    from scanreview import merge as _sr_merge   # 全史扫描逐条复核结果（docs/扫描复核.tsv）
    houshi, huxian, scan_note, _rv = _sr_merge(meta.get("id"), houshi, huxian, scan_note)
    if _rv and reviewed is None:
        reviewed = True
    meta["出现卷"] = juans_of([l for l in main if l not in heads] + list(houshi) + list(huxian) + list(pingping))
    meta["已查"] = [first_book, "汉书", "全史"] if first_book == "史记" else [first_book, "全史"]
    path = ROOT / "人物" / first_book / f"{meta['姓名'] if not meta.get('文件名') else meta.pop('文件名')}.md"
    body = [f"# {meta['姓名']}传", ""] + [(f"{l}\n" if l in heads else f"> {l}\n") for l in main]
    if houshi:
        body += ["## 后世", ""] + [f"> {l}\n" for l in houshi]
    if pingping:
        body += ["## 品评依据", ""] + [f"- {l}" for l in pingping] + [""]
    if huxian:
        body += ["## 互见", ""] + [f"- {l}" for l in huxian] + [""]
    head = {k: meta[k] for k in ORDER if k in meta} | {k: v for k, v in meta.items() if k not in ORDER}
    path.write_text("---\n" + yaml.dump(head, Dumper=_D, allow_unicode=True, sort_keys=False, width=1000)
                    + "---\n" + "\n".join(body) + "\n", encoding="utf-8")
    # 全史扫描
    books, hits, dropped = scan(path)
    later = lambda xs: len([h for h in xs if h.split('·')[0] not in ("史记", "汉书")])
    n_hit, n_hs, n_hx = len(hits) + dropped, later(houshi), later(huxian)
    if reviewed is None:   # 未明言者：收了后世或互见，或写了排除说明，即视为已复核
        reviewed = bool(n_hs or n_hx or (scan_note and scan_note != "无" and scan_note not in GENERIC_NOTES))
    head["全史扫描"] = {"范围": f"{books[0]}—{books[-1]}（{len(books)}部）" if books else "无",
                    "命中": n_hit, "收入后世": n_hs, "列入互见": n_hx, "复核": bool(reviewed) or n_hit == 0,
                    "排除": scan_note}
    head = {k: head[k] for k in ORDER if k in head} | {k: v for k, v in head.items() if k not in ORDER}
    path.write_text("---\n" + yaml.dump(head, Dumper=_D, allow_unicode=True, sort_keys=False, width=1000)
                    + "---\n" + "\n".join(body) + "\n", encoding="utf-8")
    return path


def mark_built(roster_file, ids):
    """在人物表中把已立传者标为“已立传”并填文件名"""
    f = ROOT / "人物" / roster_file
    lines = f.read_text(encoding="utf-8").splitlines()
    out = [lines[0]]
    for ln in lines[1:]:
        if ln.startswith("#") or not ln.strip():
            out.append(ln); continue
        c = ln.split("\t") + [""] * 6
        if c[0] in ids:
            c[4] = "已立传"; c[5] = ids[c[0]]
        out.append("\t".join(c[:6]))
    f.write_text("\n".join(out) + "\n", encoding="utf-8")
