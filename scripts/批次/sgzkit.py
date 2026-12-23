"""三国志逐卷立传共用（batch347 起）。一卷一个批次，人物用一行一人的简式书写：

  正名|备注|正文|选项…
  · 正文：空＝自动（本卷含检索称谓的句子，相邻者并为一条）；“2-8,12”＝整段；“5:甲”＝含甲之句；“5:甲~乙”＝甲句至乙句；
    “22/3:甲”＝他卷；“#标题”＝小标题；多项以分号隔开；“*”＝本卷自动所得，“22/*”＝他卷自动所得，“**”＝全书各卷自动所得。
  · 选项：称=本卷称谓（缺省为正名去括注）；检=检索词（逗号分隔，缺省同称谓）；代=时代；身=身份；字=；别=别称（逗号）；歧=消歧；异=异文；无名；寻=仅用于取正文的称谓；
    生=年:原文纪年:推算:定位 ；卒=年:原文纪年:推算:定位（年后加“?”表示存疑；定位写法同正文；推算可空）；排=检索排除（逗号，正则）。
  正名若已在前卷编号而“待立传”，沿用旧号在此立传。
DEFER：“正名=本传卷”以空格分隔——本传在本书后卷者，只编号。
BU：已立传者补正文：“文件名|插在|正文”，首项插在指定处（“首”“末”或“书·卷·段”），以下各项依次相接。
FAM：{家族文件名: 成员简式}：见 fam()。
"""
import sys, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
import yaml
from corpus import ROOT, juan_paras
from lizhuan import mark_built, loc_of, loc_key, H, _D, write_person
from scan import sentence
import stubkit
from stubkit import W, WEIPING, built, load_ids, dz, ID
from addhx import add
from bu import bu
import hxj
from fm import alias
from skipcommon import COMMON

BOOK, PRE = "三国志", "SGZ"
WUZHONG = ("文武（文休子）", "王楷", "李将军（华佗所诊）", "杜氏（郭满妻）", "高望", "张喜", "张恭（中常侍）", "王业（散骑常侍）", "安国（于窴王）", "王章（八厨）", "王谦", "李丰（袁术将）", "王皇后（齐王芳）", "太公望", "周公", "孙云")   # 自动互见常误中者
hxj.ERA = re.compile(r"^(?!.*(西汉|商|秦|前汉)).*(灵|献|三国|魏|蜀|吴|晋|群雄|桓帝|东汉末)")


def sent(j, pn, i, n, i2=None, n2=0, bk=BOOK):
    p = juan_paras(bk, j)[pn - 1]
    a, e = sentence(p, i, i + n)
    if i2 is not None:
        e = max(e, sentence(p, i2, i2 + n2)[1])
    s = p[a:e].lstrip("”’")
    return f"{bk}·{j}·{pn}｜{s}"


def auto(j, names, bk=BOOK, gap=1, cap=None):
    out = []
    for pn, p in enumerate(juan_paras(bk, j), 1):
        pos = sorted((m.start(), len(n)) for n in names for m in re.finditer(re.escape(n), p))
        if not pos:
            continue
        if len(p) <= 130:
            out.append(f"{bk}·{j}·{pn}｜{p}"); continue
        spans = []
        for i, n in pos:
            a, e = sentence(p, i, i + n)
            if spans and a <= spans[-1][1] + 45 * gap:
                spans[-1][1] = max(e, spans[-1][1])
            else:
                spans.append([a, e])
        for a, e in spans:
            s = p[a:e].lstrip("”’")
            if s:
                out.append(f"{bk}·{j}·{pn}｜{s}")
    return out


def spec(txt, J, names):
    out = []
    for it in [x.strip() for x in (txt or "*").split(";") if x.strip()]:
        if it.startswith("#"):
            out.append(H(it[1:])); continue
        bk, j = BOOK, J
        m = re.match(r"^(?:([^\d/]+)/)?(\w+)/(.*)$", it, re.S)
        if m:
            bk, j, it = m.group(1) or BOOK, m.group(2), m.group(3)
        if it == "**":      # 本书各卷自动所得（零星散见者用）
            for k in range(1, 66): out += auto(str(k), names)
            continue
        if it == "*":
            out += auto(j, names, bk); continue
        ps = juan_paras(bk, j)
        if ":" in it:
            pn, kw = it.split(":", 1); pn = int(pn); p = ps[pn - 1]
            if kw == "*":       # “5:*”：该段自动所得
                got = [l for l in auto(j, names, bk) if l.startswith(f"{bk}·{j}·{pn}｜")]
                got = got or auto(j, names, bk); assert got, (j, pn, "*", names); out += got; continue
            k1, _, k2 = kw.partition("~")
            i = p.find(k1); assert i >= 0, (j, pn, k1)
            if "~" in kw and not k2:      # “甲~”：至段末
                a = sentence(p, i, i + len(k1))[0]
                out.append(f"{bk}·{j}·{pn}｜" + p[a:].lstrip("”’"))
            elif k2:
                i2 = p.find(k2, i); assert i2 >= 0, (j, pn, k2)
                out.append(sent(j, pn, i, len(k1), i2, len(k2), bk))
            else:
                out.append(sent(j, pn, i, len(k1), bk=bk))
            continue
        for r in it.split(","):
            a, _, b = r.partition("-")
            for pn in range(int(a), int(b or a) + 1):
                out.append(f"{bk}·{j}·{pn}｜{ps[pn - 1]}")
    seen, res = set(), []
    for l in out:
        if l.startswith("### ") or l not in seen:
            seen.add(l); res.append(l)
    return res


def life(v, J, names, main):
    c = (v.split(":", 3) + ["", "", ""])[:4]
    y = int(c[0].rstrip("?"))
    if c[3]:
        L = spec(c[3], J, names)
    else:
        L = [l for l in main if not l.startswith("### ")][-1:]
    return dz(-y, c[1], c[2] or f"{c[1]}即{y}年", *L, q=c[0].endswith("?"))


def setlife(name, book="后汉书", **kw):
    """给已立传者补生卒：setlife("曹操", 生=dz(...))，仅改文件头"""
    p = ROOT / "人物" / book / f"{name}.md"
    s = p.read_text(encoding="utf-8"); i = s.index("\n---\n", 4)
    y = yaml.safe_load(s[4:i])
    y["生卒"] = {**(y.get("生卒") or {"生": None, "卒": None}), **kw}
    p.write_text("---\n" + yaml.dump(y, Dumper=_D, allow_unicode=True, sort_keys=False, width=1000).rstrip("\n") + s[i:], encoding="utf-8")


def rosters(skip=None):
    old = {}
    for f in sorted((ROOT / "人物").glob("*/_*人物表.tsv")):
        if f == skip:
            continue
        for ln in f.read_text(encoding="utf-8").splitlines()[1:]:
            r = ln.split("\t")
            if len(r) == 6 and r[0].startswith(("SJ", "HS", "HHS", "SGZ")):
                k = Path(r[5]).stem if r[5] else r[1]
                if k not in old or r[5]:
                    old[k] = r
    return old


def find_book(nm):
    for b in (BOOK, "后汉书", "汉书", "史记"):
        if (ROOT / f"人物/{b}/{nm}.md").exists():
            return b


def run(J, title, NEW="", DEFER="", BU="", FAM=None, era="三国魏", SKIP=(), ALIAS=(), LIFE=None, HX=""):
    J = str(J); num = int(J)
    roster = f"{BOOK}/_{title}人物表.tsv"; path = ROOT / "人物" / roster
    (ROOT / "人物" / BOOK).mkdir(exist_ok=True)
    old = rosters(path)
    mine = {}
    if path.exists():
        for ln in path.read_text(encoding="utf-8").splitlines()[1:]:
            r = ln.split("\t"); mine[r[1]] = r[0]
    n = max([0] + [int(v[-3:]) for v in mine.values() if v.startswith(f"{PRE}{num:03d}-")])
    rows, todo = {}, []
    def newid(nm):
        nonlocal n
        if nm in mine and mine[nm].startswith(f"{PRE}{num:03d}-"):
            return mine[nm]
        n += 1
        return f"{PRE}{num:03d}-{n:03d}"
    clash = []
    for ln in NEW.strip().splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("//"):
            continue
        c = ln.split("|")
        nm, note, sp = (c + ["", ""])[:3]
        o = {}
        for x in c[3:]:
            k, _, v = x.partition("="); o[k.strip()] = v.strip() or True
        base = re.sub(r"（.*", "", nm)
        t = o.get("称", base)
        r = old.get(nm)
        if r and r[5] and not (f"/{BOOK}/" in r[5] and nm in mine):
            clash.append(f"{nm}（{r[0]}·{r[3][:20]}）"); continue
        pid = r[0] if r else newid(nm)
        rows[nm] = [pid, nm, t, note, "待立传", ""]
        todo.append((nm, note, sp, o, t))
    for d in DEFER.split():
        nm, _, w = d.partition("=")
        r = old.get(nm)
        if r and r[5]:
            clash.append(f"DEFER {nm} 已立传"); continue
        rows[nm] = list(r) if r else [newid(nm), nm, re.sub(r"（.*", "", nm), (f"本传在{BOOK}卷{w}" if w[0].isdigit() else f"本传在{w}"), "待立传", ""]
    errs = ["重名须加括注：" + " ".join(clash)] if clash else []
    def tryspec(who, *a):
        try:
            if not [l for l in spec(*a) if not l.startswith("### ")]:
                errs.append(f"{who} 正文为空 {a[2]}")
        except Exception as e:
            errs.append(f"{who} {type(e).__name__} {e}")
    for nm, note, sp, o, t in todo:
        look = [t] + [x for k in ("检", "寻") if k in o for x in o[k].split(",") if x != t]
        tryspec(nm, sp, J, look)
        for k in "生卒":
            v = o.get(k)
            if v and len(v.split(":", 3)) == 4 and v.split(":", 3)[3]:
                tryspec(nm + k, v.split(":", 3)[3], J, look)
            if v and not re.match(r"\d+\?*(:|$)", v): errs.append(f"{nm} {k} {v}")
        if o.get("身", "臣属") not in {"帝王", "国王", "后妃", "宗室", "臣属", "将领", "士民", "妇女", "四夷", "方外", "其他"}: errs.append(f"{nm} 身份 {o['身']}")
        bad = set(o) - {"称", "检", "代", "身", "字", "别", "歧", "异", "无名", "生", "卒", "排", "寻"}
        if bad: errs.append(f"{nm} 未知选项 {bad}")
    for ln in BU.strip().splitlines():
        if ln.strip():
            nm, after, sp = ln.strip().split("|", 2)
            if not find_book(nm): errs.append(f"BU 无此人 {nm}")
            tryspec("BU " + nm, sp, J, [re.sub(r"（.*", "", nm)])
    for ln in HX.strip().splitlines():
        if ln.strip():
            nm, sp = ln.strip().split("|", 1)
            if not find_book(nm): errs.append(f"HX 无此人 {nm}")
            tryspec("HX " + nm, sp, J, [nm])
    for a in ALIAS:
        if not find_book(a[0]) and a[0] not in rows: errs.append(f"ALIAS 无此人 {a[0]}")
    allids = set(old) | set(rows)
    for f, t in (FAM or {}).items():
        for ln in t.strip().splitlines():
            if not ln.strip() or ln.strip().startswith("@"): continue
            c = ln.strip().split("|"); o = dict(x.partition("=")[::2] for x in c[2:])
            for x in [c[0], o.get("父"), o.get("母")] + [z.partition(":")[0] for z in o.get("其他", "").split(",")]:
                if x and x not in allids: errs.append(f"FAM {f} 无此人 {x}")
            if "据" in o: tryspec("FAM " + c[0], o["据"], J, [c[0]])
    if errs:
        raise SystemExit("\n".join(errs))
    path.write_text("编号\t正名\t本卷称谓\t备注\t状态\t文件\n" + "\n".join("\t".join(r) for r in sorted(rows.values(), key=lambda r: (not r[0].startswith(f"{PRE}{num:03d}"), r[0]))) + "\n", encoding="utf-8")
    load_ids(roster)
    for nm, note, sp, o, t in todo:
        terms = o["检"].split(",") if "检" in o else [t]
        look = [t] + [x for x in terms + (o["寻"].split(",") if "寻" in o else []) if x != t]
        main = spec(sp, J, look)
        assert [l for l in main if not l.startswith("### ")], ("正文为空", nm, look)
        meta = dict(身份=o.get("身", "臣属"), 备注=note, 检索词=terms, **WEIPING)
        if "无名" in o: meta["无名"] = True
        al = [x for x in (o.get("别") or "").split(",") if x]
        if "字" in o: meta["字"] = o["字"]
        if al: meta["别称"] = al
        for k, f in (("歧", "消歧"), ("异", "异文")):
            if k in o: meta[f] = o[k]
        if "排" in o: meta["检索排除"] = o["排"].split(",")
        if "生" in o or "卒" in o:
            meta["生卒"] = {"生": life(o["生"], J, look, main) if "生" in o else None, "卒": life(o["卒"], J, look, main) if "卒" in o else None}
        W(nm, meta, main=main, 时代=o.get("代", era), first=BOOK)
    mark_built(roster, {k: v.replace("\\", "/") for k, v in built.items()})
    for ln in BU.strip().splitlines():
        if not ln.strip(): continue
        nm, after, sp = ln.strip().split("|", 2)
        head, bk = "", find_book(nm)
        base = re.sub(r"（.*", "", nm)
        for l in spec(sp, J, [base]):
            if l.startswith("### "):
                head = l[4:]; continue
            bu(nm, l, after=after, head=head, book=bk)
            head, after = "", l.split("｜")[0]
    for ln in HX.strip().splitlines():      # “文件名|定位”：已立传之传主，本卷本传诸段列入互见
        if ln.strip():
            nm, sp = ln.strip().split("|", 1)
            add(nm, *spec(sp, J, [re.sub(r"（.*", "", nm)]), book=find_book(nm))
    for a in ALIAS:
        alias(*a[:2], **(a[2] if len(a) > 2 else {}))
    for nm, kw in (LIFE or {}).items():
        setlife(nm, find_book(nm), **{k: life(v, J, [nm], []) for k, v in kw.items()})
    na = hxj.hx_juan(BOOK, J, skip=tuple(x[0] for x in todo) + tuple(SKIP) + COMMON + WUZHONG)[0]
    if FAM:
        for f, t in FAM.items():
            fam(f, t, J)
    print(title, "新立", len(todo), "表", len(rows), "；自动互见：", " ".join(sorted(k[1] for k in na)))


def fam(fname, txt, J=None):
    """家族简式，一行一人：姓名|关系|父=甲|母=乙|其他=对象:称谓,…|代=N|据=定位简式。首行可写“@郡望=…|时代=…|备注=…”。已有家族文件则并入。
    依据缺省：本人正文中同时含其名与亲属字样的首条。"""
    p = ROOT / "家族" / f"{fname}.md"
    ids = {k: r[0] for k, r in rosters().items()}
    y = None
    if p.exists():
        s = p.read_text(encoding="utf-8"); y = yaml.safe_load(s[4:s.index("\n---\n", 4)])
    xing = re.sub(r"（.*", "", fname)
    y = y or {"家族": xing, "郡望": re.search(r"（(.*)）", fname).group(1), "时代": "东汉末—三国", "已查": [BOOK], "家族依据": [], "备注": "", "成员": []}
    if BOOK not in y["已查"]: y["已查"].append(BOOK)
    by = {m["id"]: m for m in y["成员"]}
    last = None
    for ln in txt.strip().splitlines():
        ln = ln.strip()
        if not ln: continue
        if ln.startswith("@"):
            for x in ln[1:].split("|"):
                k, _, v = x.partition("="); y[k] = v
            continue
        c = ln.split("|"); nm = c[0]; o = dict(x.partition("=")[::2] for x in c[2:])
        i = ids[nm]
        m = by.get(i) or {"id": i, "姓名": nm}
        if len(c) > 1 and c[1]: m["关系"] = c[1]
        f = o.get("父") or o.get("母")
        if "代" in o: m["世代"] = int(o["代"]) if o["代"].lstrip("-").isdigit() else o["代"]
        elif f and ids[f] in by and isinstance(by[ids[f]].get("世代"), int): m["世代"] = by[ids[f]]["世代"] + 1
        elif "世代" not in m:
            t = o.get("其他", "").split(",")[0].partition(":")
            g = by.get(ids.get(t[0], ""), {}).get("世代")
            if isinstance(g, int):
                up = {"祖父": 2, "祖": 2, "外祖父": 2, "曾祖": 3, "高祖": 4, "养父": 1, "从父": 1, "叔父": 1, "伯父": 1, "从祖": 2, "父": 1, "岳父": 1, "姑": 1, "舅": 1, "世父": 1, "季父": 1, "嗣父": 1, "继父": 1, "父？（只云“某立”）": 1, "族父": 1, "从祖父": 2, "族祖": 2, "曾祖父": 3, "子": -1, "兄子": -1, "从子": -1, "弟子": -1, "孙": -2, "婿": -1, "婆母": 1, "祖母": 2}
                m["世代"] = g + up.get(t[2], 0)
            else: m["世代"] = 1
        if o.get("父"): m["父"] = ids[o["父"]]
        if o.get("母"): m["母"] = ids[o["母"]]
        if o.get("其他"):
            m["其他关系"] = (m.get("其他关系") or []) + [z for z in ({"对象": ids[a], "关系": b} for a, _, b in (x.partition(":") for x in o["其他"].split(","))) if z not in (m.get("其他关系") or [])]
        if "据" in o or "依据" not in m:
            m["依据"] = short(spec(o["据"], J, [nm])[0]) if "据" in o else yiju(nm, by.get(ids.get(f or "", ""), {}).get("姓名", ""))
        if i not in by:
            y["成员"].append(m); by[i] = m
    if not y["家族依据"]: y["家族依据"] = [y["成员"][0]["依据"]]
    if not y.get("备注"): y["备注"] = "据三国志。"
    keyo = ["家族", "郡望", "时代", "已查", "家族依据", "备注", "成员"]
    y = {k: y[k] for k in keyo if k in y} | {k: v for k, v in y.items() if k not in keyo}
    p.write_text("---\n" + yaml.dump(y, allow_unicode=True, sort_keys=False, width=1000) + f"---\n# {xing}\n", encoding="utf-8")
    ct = ROOT / "docs/家族分类.tsv"; t = ct.read_text(encoding="utf-8")
    if fname not in t:
        ct.write_text(t.rstrip("\n") + f"\n{fname}\t将相臣僚\n", encoding="utf-8")


KIN = re.compile(r"[子父弟兄孙女妻妹姊母侄叔祖嗣曾甥舅婿娶尚夫]")


def short(l, k=None):
    a, t = l.split("｜", 1)
    return a + "｜" + t[:60] if len(t) > 60 else l


def yiju(nm, other=""):
    bk = find_book(nm); base = re.sub(r"（.*", "", nm)
    s = (ROOT / f"人物/{bk}/{nm}.md").read_text(encoding="utf-8")
    ls = [loc_of(l) for l in s.splitlines() if l.startswith(("> ", "- ")) and "·" in l]
    full = []
    for l in ls:
        a, t = l.split("｜", 1)
        if "…" in t:
            b, j, pn = a.split("·"); q = juan_paras(b, j)[int(pn.split("-")[0]) - 1]
            x, z = t.split("…", 1); i = q.find(x); e = q.find(z, i)
            t = q[i:e + len(z)] if i >= 0 and e >= 0 else q
        full.append((a, t))
    best = None
    cand = [base, base[1:]] if len(base) > 1 else [base]
    obs = [x for x in ([re.sub(r"（.*", "", other)] if other else []) if x]; obs += [x[1:] for x in obs if len(x) > 1]
    for a, t in full:
        for sen in re.split(r"(?<=[。；！？])", t):
            for part in ([sen] if len(sen) <= 60 else re.findall(r"[^，]*(?:，[^，]*){0,2}", sen)):
                part = part.strip("“”‘’ ，")
                if not part or not any(c in part for c in cand): continue
                sc = 2 * bool(KIN.search(part)) + bool(any(o in part for o in obs))
                if best is None or sc > best[0]: best = (sc, f"{a}｜{part}")
    return best[1] if best else f"{full[0][0]}｜{full[0][1][:40]}"


def unhx(J, *names):
    """核定为误中的自动互见：从人物文件删去本书本卷的互见，并登记 docs/互见排除.tsv"""
    t = ROOT / "docs/互见排除.tsv"; s = t.read_text(encoding="utf-8")
    for nm in names:
        p = ROOT / f"人物/{find_book(nm)}/{nm}.md"
        L = p.read_text(encoding="utf-8").splitlines(); out = []
        for l in L:
            m = re.match(rf"- \[?({BOOK}·{J}·[\d-]+)｜", l) or re.search(rf"^- .*〔\[({BOOK}·{J}·[\d-]+)\]", l)
            if m:
                if f"{nm}\t{m.group(1)}\t" not in s: s = s.rstrip("\n") + f"\n{nm}\t{m.group(1)}\t同名异人或泛引\n"
            else: out.append(l)
        p.write_text("\n".join(out) + "\n", encoding="utf-8")
    t.write_text(s, encoding="utf-8")
