"""根据 YAML 自动生成的两种区块（不要手改，reanchor.py 会重写，verify.py 会检查）：

1. 人物传记标题下的“信息栏”：生、卒（公元）、身份、品评、家族（链接）。
2. 家族文件的“世系图”（Mermaid，GitHub 直接显示为树状图）与成员表（链接到各人传记）。

家族归属只在家族文件的“成员”里登记；人物信息栏中的家族链接由此反查生成。
"""
import os, re
from pathlib import Path
import yaml
from corpus import ROOT

BEGIN, END = "<!-- 自动生成：开始（勿手改，运行 scripts/reanchor.py 更新） -->", "<!-- 自动生成：结束 -->"
BLOCK = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END) + r"\n?", re.S)


_Loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def load_meta(p: Path):
    return yaml.load(p.read_text(encoding="utf-8").split("---\n", 2)[1], Loader=_Loader)


def person_files():
    """{id: 文件路径}"""
    out = {}
    for p in (ROOT / "人物").rglob("*.md"):
        if not p.name.startswith("_"):
            out[load_meta(p)["id"]] = p
    return out


def roster():
    """{id: 姓名}，来自各卷人物表"""
    out = {}
    for t in (ROOT / "人物").rglob("_*人物表.tsv"):
        for ln in t.read_text(encoding="utf-8").splitlines()[1:]:
            if ln.startswith("#") or "\t" not in ln:
                continue
            c = ln.split("\t"); out[c[0]] = c[1]
    return out


_FAM = {}


def families():
    """[(家族文件, meta)]。按文件修改时间缓存：每个人物的信息栏都要查一遍家族，不缓存会反复解析全部家族文件"""
    ps = sorted((ROOT / "家族").glob("*.md"))
    key = tuple((p, p.stat().st_mtime_ns) for p in ps)
    if _FAM.get("key") != key:
        _FAM["key"], _FAM["val"] = key, [(p, load_meta(p)) for p in ps]
    return _FAM["val"]


def rel(src: Path, dst: Path):
    return os.path.relpath(dst, src.resolve().parent).replace(os.sep, "/")


def _date(d):
    return (d or {}).get("公元") or "" if isinstance(d, dict) else (d or "")


def info_block(path: Path, meta, fams=None):
    fams = families() if fams is None else fams
    sz = meta.get("生卒") or {}
    links = [f"[{fm['家族']}（{fm.get('郡望', '')}）]({rel(path, fp)})".replace("（）", "")
             for fp, fm in fams if any(m.get("id") == meta["id"] for m in fm.get("成员") or [])]
    row = [_date(sz.get("生")), _date(sz.get("卒")), meta.get("身份", ""), meta.get("品评", ""), "、".join(links) or "—"]
    return "\n".join([BEGIN, "", "| 生 | 卒 | 身份 | 品评 | 家族 |", "|---|---|---|---|---|",
                      "| " + " | ".join(row) + " |", "", END]) + "\n"


SAME_GEN = {"夫", "妻", "妃", "兄", "弟", "姊", "妹", "庶兄", "庶弟"}
COLLATERAL = re.compile(r"^(季父|叔|伯父|从|舅|姑|姨|妻父|兄子|弟子|甥|侄|婿|壻)")


def family_block(path: Path, meta, pf=None, names=None):
    """世系图：同一世代排在同一水平线（左侧“第N代”标尺以不可见连线定层）；
    夫妻、兄弟写在节点内，不画连线（连线会把同辈挤到不同层）；帝王用金色标出。"""
    pf = person_files() if pf is None else pf
    names = roster() if names is None else names
    mem = meta.get("成员") or []
    ids = {m["id"]: m for m in mem}
    nid = lambda i: "N" + re.sub(r"\W", "_", i)
    gen = lambda m: int(m["世代"]) if str(m.get("世代", "")).lstrip("-").isdigit() else None
    shenfen = {}
    for m in mem:
        p = pf.get(m["id"])
        if p:
            try:
                shenfen[m["id"]] = load_meta(p).get("身份")
            except Exception:
                pass
    lines = ["```mermaid", "graph TD", "  classDef gen fill:none,stroke:none,color:#999",
             "  classDef di fill:#fde68a,stroke:#b45309,stroke-width:2px,color:#7c2d12,font-weight:bold",
             "  classDef wei fill:#f3f4f6,stroke:#bbb,color:#888"]
    known = [gen(m) for m in mem if gen(m) is not None]
    # 标尺连续：中间没有成员的世代也要占一层，否则“玄孙”等跨代关系会被压扁，无父母的配偶也找不到锚点
    gens = list(range(min(known), max(known) + 1)) if known else []
    if gens:   # 顶端多留一格空标尺，让最上一代中无父母可挂的配偶也能对齐
        gens = [gens[0] - 1] + gens + [gens[-1] + 1]   # 底端也多留一格，用于从下方定层
    for g in gens:
        lines.append(f'  G{g}["{"第" + str(g) + "代" if g not in (gens[0], gens[-1]) else " "}"]:::gen'.replace("G-", "Gm"))
    for g1, g2 in zip(gens, gens[1:]):
        lines.append(f"  G{g1} ~~~ G{g2}".replace("G-", "Gm"))
    edges, di, wei = [], [], []
    for m in mem:
        extra = []
        for r in m.get("其他关系") or []:
            o = ids.get(r.get("对象"))
            if not o:
                continue
            # 旁系（叔伯、舅、姑、从亲、姻亲）只写在名下，不画连线：线只表示直系传承
            if r["关系"] in SAME_GEN or (gen(m) is not None and gen(m) == gen(o)) or COLLATERAL.match(r["关系"]):
                extra.append(f'{r["关系"]}：{o["姓名"]}')
            elif gen(m) is not None and gen(o) is not None:
                # 两端世代已知：关系写进节点，连线不带文字（带文字的连线会多占一层），由长辈指向晚辈
                extra.append(f'{r["关系"]}：{o["姓名"]}')
                a, b = (o, m) if gen(o) < gen(m) else (m, o)
                edges.append(f'  {nid(a["id"])} -.-> {nid(b["id"])}')
            else:
                # 箭头由长辈指向晚辈：关系写的是对象之于本人，对象为祖、父辈时反向
                a, b = (o, m) if re.match(r"^(父|母|远祖|始祖|先祖|祖|曾祖|高祖)", r["关系"]) else (m, o)
                edges.append(f'  {nid(a["id"])} -. {r["关系"]} .-> {nid(b["id"])}')
        label = m["姓名"] + "".join(f"<br/><small>{x}</small>" for x in extra)
        lines.append(f'  {nid(m["id"])}["{label}"]')
        if shenfen.get(m["id"]) == "帝王":
            di.append(nid(m["id"]))
        elif m["id"] not in pf:
            wei.append(nid(m["id"]))
        g = gen(m)
        # 无父母的配偶、兄弟：以对方之父为不可见锚点，使其靠近对方；否则挂在世代标尺上
        anchor = None
        if not (m.get("父") in ids or m.get("母") in ids):
            for r in m.get("其他关系") or []:
                o = ids.get(r.get("对象"))
                if o and gen(o) == g and (o.get("父") in ids or o.get("母") in ids):
                    anchor = o.get("父") if o.get("父") in ids else o.get("母")
                    break
        if anchor:
            lines.append(f"  {nid(anchor)} ~~~ {nid(m['id'])}")
        elif g is not None and g - 1 in gens:
            lines.append(f"  G{g - 1} ~~~ {nid(m['id'])}".replace("G-", "Gm"))
        # 从下方再定一次层：否则无父母者会被虚线拉到晚辈的上一层（如召公被拉到惠侯之上）
        if g is not None and g + 1 in gens:
            lines.append(f"  {nid(m['id'])} ~~~ G{g + 1}".replace("G-", "Gm"))
        if m.get("父") in ids:
            edges.append(f'  {nid(m["父"])} --> {nid(m["id"])}')
        if m.get("母") in ids:   # 母系连线另着颜色（见下 linkStyle）
            edges.append(f'  {nid(m["母"])} --> {nid(m["id"])}  %%母')
    lines += edges
    # mermaid 的 linkStyle 按连线（含不可见的 ~~~）出现次序编号
    k, mu = 0, []
    for ln in lines:
        if re.search(r"(-->|-\.->|-\. .* \.->|~~~)", ln):
            if ln.endswith("%%母"):
                mu.append(str(k))
            k += 1
    lines = [ln[:-len("  %%母")] if ln.endswith("  %%母") else ln for ln in lines]
    if mu:
        lines.append(f"  linkStyle {','.join(mu)} stroke:#d0587e,stroke-width:1.5px")
    if di:
        lines.append("  class " + ",".join(di) + " di")
    if wei:
        lines.append("  class " + ",".join(wei) + " wei")
    lines.append("```")
    note = "图例：金色为帝王；灰色为尚未立传；同一水平线为同一世代；名字下方的小字“称谓：某人”表示某人是本人的该称谓（如“夫：大业”即大业是其夫，“高祖：若木”即若木是其高祖）；黑线连父、红线连母；虚线为推定、世数未定或隔代的关系。"
    table = ["| 世代 | 成员 | 关系 |", "|---|---|---|"]
    for m in sorted(mem, key=lambda m: (gen(m) is None, gen(m) or 0)):
        p = pf.get(m["id"])
        name = f"[{m['姓名']}]({rel(path, p)})" if p else f"{m['姓名']}（未立传）"
        if shenfen.get(m["id"]) == "帝王":
            name = f"**{name}**"
        table.append(f"| {m.get('世代', '')} | {name} | {m.get('关系', '')} |")
    return "\n".join([BEGIN, "", "## 世系图", ""] + lines + ["", note, "", "## 成员", ""] + table + ["", END]) + "\n"


def insert_block(body: str, block: str):
    """把自动生成区块放在第一个“# 标题”行之后（已有则替换）。"""
    body = BLOCK.sub("", body)
    m = re.search(r"^# .*\n", body, re.M)
    i = m.end() if m else 0
    return body[:i] + "\n" + block + "\n" + body[i:].lstrip("\n")


def strip_block(body: str):
    return BLOCK.sub("", body)
