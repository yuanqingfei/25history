"""晋书五分支（js-a…js-e）合并去重。可重复执行：每次都从 main 的状态重起，读各分支最新提交，照 docs/晋书合并裁定.tsv 合并。
用法：python3 scripts/批次/js_hebing.py [--main main] [--branches js-a,js-b,…]     （须在专用工作区 js-m 中运行，会重置 人物/、家族/、docs/*.tsv）
     末尾打印待决清单并写到 /tmp/js_hebing/（不入库）；有未裁定的重名时仍写出结果（待决者暂以“（待决·分支）”区分），但返回码为 2。
步骤：一 取各分支文件；二 按裁定改号、改名、并人；三 人物表与 docs/*.tsv 并集；四 人物文件（旧书文件三方合并）；五 家族；六 待补互见落实；七 检查。
裁定表各行（制表符分隔：类 对象 结果 说明）：
  并  a:甲;c:乙      留存正名   同一人。编号取预编号者，无则取卷次最早者；正文以引文最多者为主，余入互见。“分支:正名”，分支 a—e，m＝main 旧书已有者。
                              对象写“=正名”者，指现有各分支中所有同此正名者。
                              含“m:旧正名”者，并入旧书已有之人（编号、文件从旧）。
  改  d:何松         新正名     异人或须改名者。说明写入该人“消歧”。
  异  名1;名2;…      （空）     同基名而各为一人，已看过（不再列待决）；写的是合并后的正名。
  剔  a:刘肇         45·64      该人误收之处（晋书 卷·段，逗号分隔），自正文互见与出现卷剔除。
  家  旧文件名       新文件名   家族归一；说明为世代加数（新＝旧＋加数），留空则按共同成员自动换算。
  亲  甲             乙:称谓    家族补亲属：甲 的“其他关系”加 乙（说明＝所在家族文件；父、母 写“父”“母”）。
  表  b:某           正名       某分支待立传行、待补互见行之“某”即此正名。
  注  正名           （空）     说明并入该人“消歧”（旧书之人则入“异文”）。"""
import sys, os, re, subprocess, shutil, glob, collections, io, tarfile
from pathlib import Path
import yaml
ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)
sys.path[:0] = [str(ROOT / "scripts/批次"), str(ROOT / "scripts")]
arg = dict(zip(sys.argv[1::2], sys.argv[2::2]))
MAIN = arg.get("--main", "main")
BR = {x[-1]: x for x in arg.get("--branches", "js-a,js-b,js-c,js-d,js-e").split(",")}
TMP = Path("/tmp/js_hebing"); BOOK = "晋书"
CT = ROOT / "docs/晋书合并裁定.tsv"
DOCS = ["补正文", "扫描复核", "待补互见", "互见排除", "家族分类"]
Load = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
D = collections.defaultdict
WARN = []


class _D(yaml.SafeDumper):
    pass


def ydump(o, **k):
    return yaml.dump(o, Dumper=_D, allow_unicode=True, sort_keys=False, width=100000, **k)


def git(*a):
    return subprocess.run(["git", "-c", "core.quotepath=false", *a], check=True, capture_output=True, text=True).stdout


def warn(k, *a):
    WARN.append((k, " ".join(str(x) for x in a)))


def bn(n): return re.sub("（.*", "", n)
def old_of(b, p): return (TMP / b / p)
def rd(p): return Path(p).read_text(encoding="utf-8")


# ---------- 一 取文件 ----------
def fetch():
    shutil.rmtree(TMP, ignore_errors=True); TMP.mkdir(parents=True)
    ref = {"m": MAIN, "0": git("merge-base", MAIN, *[]) if False else None}
    bases = {b: git("merge-base", MAIN, r).strip() for b, r in BR.items()}
    ref = {"m": MAIN, **BR, **{"0" + b: s for b, s in bases.items()}}
    done = {}
    for k, r in ref.items():
        if r in done:
            os.symlink(done[r], TMP / k); continue
        t = subprocess.run(["git", "archive", r, "人物", "家族", "docs", "scripts/批次"], check=True, capture_output=True).stdout
        tarfile.open(fileobj=io.BytesIO(t)).extractall(TMP / k, filter="data"); done[r] = TMP / k
    print("各分支：", {b: git("rev-parse", "--short", r).strip() for b, r in {"m": MAIN, **BR}.items()})


def reset():
    keep = rd(CT) if CT.exists() else ""
    for d in ("人物", "家族", "docs"):
        shutil.rmtree(ROOT / d); shutil.copytree(TMP / "m" / d, ROOT / d)
    if keep: CT.write_text(keep, encoding="utf-8")


# ---------- 人物文件 ----------
BLK = re.compile(r"<!-- 自动生成：开始.*?自动生成：结束 -->\n*", re.S)
SEC = ("互见", "品评依据")


class P:
    """一个人物文件：头 h；正文行 L（去自动区块）；列表节 S{节名:[行]}"""
    def __init__(s, path):
        s.path = str(path); _, h, t = rd(path).split("---\n", 2)
        s.h = yaml.load(h, Loader=Load); t = BLK.sub("", t); s.S = {}
        for n in SEC:
            m = re.search(rf"^## {n}\s*$", t, re.M)
            if m:
                rest = t[m.end():]; e = re.search(r"^## ", rest, re.M); e = e.start() if e else len(rest)
                s.S[n] = [x for x in rest[:e].split("\n") if x.strip()]; t = t[:m.start()] + rest[e:]
        s.L = [x for x in t.split("\n")]

    def write(s, path, name):
        s.h["姓名"] = name
        b = "\n".join(s.L).strip("\n"); b = re.sub(r"^# .*$", f"# {name}传", b, count=1, flags=re.M)
        b = re.sub(r"\n{3,}", "\n\n", b) + "\n"
        for n in ("品评依据", "互见"):
            if s.S.get(n): b += f"\n## {n}\n\n" + "\n".join(s.S[n]) + "\n"
        h = dict(s.h)
        hd = ""
        for k, v in h.items():
            if k == "出现卷": hd += "出现卷:\n" + "".join(f"  {a}: [{', '.join(repr(str(x)) for x in j)}]\n" for a, j in v.items())
            elif k in ("已查", "检索词", "别称") and isinstance(v, list) and all(re.fullmatch(r"[\w·（）]+", str(x)) for x in v): hd += f"{k}: [{', '.join(map(str, v))}]\n"
            else: hd += ydump({k: v})
        Path(path).write_text("---\n" + hd + "---\n" + b, encoding="utf-8")


LOC = re.compile(r"([^·\s\[〔（]+)·([^·\s]+)·(\d+)(?:-\d+)?(?=[｜\]])")


def key(l):
    """行 → (书,卷,段) 或 None"""
    m = LOC.search(l)
    return m.groups() if m else None


def fkey(l):
    """行 → 书卷段＋引文前8字（两种写法同键）"""
    k = key(l)
    if not k: return l.strip()
    t = l.strip().lstrip(">- ")
    t = t.split("｜", 1)[1] if t.startswith("[") and "｜" in t else t.split("〔[")[0].split("｜", 1)[-1]
    return k + (t[:6],)


def as_item(l):
    """正文行 → 互见行（reanchor 会规范）"""
    k = key(l); t = l.strip().lstrip("> ").strip()
    if t.startswith("["): return "- " + re.match(r"\[([^\]]+)\]", t)[1] if "｜" in t.split("]")[0] else None
    if "〔[" in t: a, r = t.rsplit("〔[", 1); return f"- {r.split(']')[0]}｜{a}"
    return "- " + t if k else None


def add_hx(p, items):
    have = {key(x) for x in p.L + p.S.get("互见", []) if key(x)}; n = 0
    for x in items:
        k = key(x)
        if not k or k in have: continue
        have.add(k); p.S.setdefault("互见", []).append(x); n += 1
        J = p.h.setdefault("出现卷", {}).setdefault(k[0], [])
        if k[1] not in [str(j) for j in J]: J.append(k[1])
    return n


def uj(a, b):
    """出现卷并集"""
    for k, js in (b or {}).items():
        c = a.setdefault(k, []); c += [j for j in js if j not in c]


def absorb(p, q):
    """同一人：q 并入 p"""
    main = {key(x) for x in p.L if key(x)}
    its = [as_item(x) for x in q.L if x.startswith(">")] + q.S.get("互见", [])
    add_hx(p, [x for x in its if x and key(x) not in main])
    a, b = p.h, q.h
    uj(a.setdefault("出现卷", {}), b.get("出现卷"))
    for k in ("检索词", "别称"):
        v = [x for x in b.get(k) or [] if x not in (a.get(k) or [])]
        if v: a[k] = (a.get(k) or []) + v
    for k in ("生", "卒"):
        x, y = (a.get("生卒") or {}).get(k) or {}, (b.get("生卒") or {}).get(k) or {}
        if y.get("公元") and not x.get("公元"): a.setdefault("生卒", {})[k] = y
        elif y.get("公元") and x.get("公元") != y.get("公元"): warn("生卒不一", a["姓名"], k, x.get("公元"), y.get("公元"))
    for k, v in b.items():
        if v and not a.get(k) and k not in ("消歧", "歧"): a[k] = v
        elif k == "字" and v and a.get(k) != v: warn("字不一", a["姓名"], a.get(k), v)
    if b.get("异文") and b["异文"] not in (a.get("异文") or ""): a["异文"] = (a["异文"].rstrip("。") + "；" if a.get("异文") else "") + b["异文"]
    if b.get("消歧") and b["消歧"] not in (a.get("消歧") or ""): a["消歧"] = (a["消歧"].rstrip("。") + "；" if a.get("消歧") else "") + b["消歧"]


def three(p, o, q, who):
    """旧书文件三方合并：p 现稿，o 祖本，q 分支本"""
    ko, kq = {fkey(x) for x in o.L if x.strip()}, {fkey(x) for x in q.L if x.strip()}
    kp = {fkey(x) for x in p.L if x.strip()}
    gone = {k for k in ko - kq if isinstance(k, tuple)}
    if gone: p.L = [x for x in p.L if not x.strip() or fkey(x) not in gone]
    prev = None
    for x in q.L:
        if not x.strip(): continue
        k = fkey(x)
        if k not in ko and k not in kp:
            i = next((i for i, y in enumerate(p.L) if y.strip() and fkey(y) == prev), len(p.L) - 1)
            p.L[i + 1:i + 1] = ["", x]; kp.add(k)
        prev = k
    for n in SEC:
        a, b = {fkey(x) for x in o.S.get(n, [])}, {fkey(x): x for x in q.S.get(n, [])}
        cur = p.S.get(n, []); have = {fkey(x) for x in cur}
        cur = [x for x in cur if fkey(x) not in a - set(b)] + [x for k, x in b.items() if k not in a and k not in have]
        if cur: p.S[n] = cur
        else: p.S.pop(n, None)
    for k in dict.fromkeys(list(o.h) + list(q.h)):
        x, y, z = o.h.get(k), q.h.get(k), p.h.get(k)
        if x == y or y == z: continue
        if k == "出现卷":
            uj(p.h.setdefault(k, {}), y)
        elif isinstance(y, list): p.h[k] = [i for i in (z or []) if not (i in (x or []) and i not in y)] + [i for i in y if i not in (z or [])]
        elif z == x or z is None:
            if y is None: p.h.pop(k, None)
            else: p.h[k] = y
        elif isinstance(y, dict):
            for kk, v in y.items():
                if v != (x or {}).get(kk):
                    if z.get(kk) in ((x or {}).get(kk), None): z[kk] = v
                    elif k != "全史扫描": warn("头部冲突", who, k, kk, z.get(kk), v)
        elif k == "备注" and y != x: 
            warn("备注冲突", who, z, "‖", y)
        else: warn("头部冲突", who, k, z, "‖", y)


# ---------- 裁定 ----------
def table(p): return [l.split("\t") for l in rd(p).splitlines()]


def main():
    fetch(); reset()
    # 新人物
    X = {}                                   # (分支, 正名) → P
    for b in BR:
        for f in sorted((TMP / b / "人物" / BOOK).glob("[!_]*.md")):
            if not (TMP / ("0" + b) / "人物" / BOOK / f.name).exists(): X[b, f.stem] = P(f)
    PRE = {c[1]: c[0] for c in table(TMP / "m/人物/晋书/_传主预编人物表.tsv")[1:]}
    idm, nmm = {}, {}                        # 编号→新号；(分支,旧名)→新名
    R = D(list)
    for l in rd(CT).splitlines()[1:]:
        c = (l.split("\t") + [""] * 4)[:4]
        if c[0] and not c[0].startswith("#"): R[c[0]].append(c[1:])
    num = lambda i: (0 if i in PRE.values() or not i.startswith("JS") else 1, [int(x) for x in re.findall(r"\d+", i)])
    for f in (TMP / "m/人物").glob("*/_*人物表.tsv"):          # main 上已并之旧号，分支仍用者随改
        for c in table(f)[1:]:
            for q in re.findall(r"原编号([A-Z]+\d+-\d+)并入", "\t".join(c)): idm[q] = c[0]
    grp = []; used = set(); miss = []
    TOOLD = D(list)                          # 并入旧书已有者：旧正名 → [新人物]
    for who, new, why in R["并"]:
        ks = []; om = [w[2:] for w in who.split(";") if w.startswith("m:")]
        who = ";".join(w for w in who.split(";") if not w.startswith("m:"))
        for w in who.split(";"):
            if w.startswith("="): ks += [k for k in X if k[1] == w[1:] and k not in ks]
            else:
                b, n = w.split(":"); 
                if (b, n) in X: ks.append((b, n))
                else: miss.append(f"并 {w}")
        ks = [k for k in ks if k not in used]
        if om:
            f = next((TMP / "m/人物").glob(f"*/{om[0]}.md")); i = P(f).h["id"]
            for k in ks: idm[X[k].h["id"]] = i; nmm[k] = om[0]; used.add(k); TOOLD[om[0]].append(X[k])
            continue
        if ks: grp.append((ks, new, why)); used |= set(ks)
    note = D(list)
    out = {}                                 # 新名 → P
    ren = {}
    for (who, new, why) in R["改"]:
        b, n = who.split(":")
        if (b, n) not in X: miss.append(f"改 {who}"); continue
        ren[b, n] = new; note[new].append(why)
    STRIP = D(set)
    for who, w, _ in R["剔"]:
        b, n = who.split(":")
        p = X.get((b, n))
        if not p: miss.append(f"剔 {who}"); continue
        bad = {(BOOK, *t.split("·")) for t in w.split(",")}
        p.L = [x for x in p.L if key(x) not in bad]
        for s in p.S: p.S[s] = [x for x in p.S[s] if key(x) not in bad]
        for j in {t[1] for t in bad}:
            if not any((key(x) or ("",) * 3)[:2] == (BOOK, j) for x in p.L + p.S.get("互见", [])): p.h["出现卷"][BOOK] = [i for i in p.h["出现卷"][BOOK] if i != j]
    for ks, new, why in grp:
        ps = [X[k] for k in ks]; i = min((p.h["id"] for p in ps), key=num)
        if new in PRE: i = PRE[new]
        a = max(ps, key=lambda p: (sum(x.startswith(">") for x in p.L), p.h["id"] == i))
        for p in ps:
            idm[p.h["id"]] = i
        for k in ks: nmm[k] = new
        for p in ps:
            if p is not a: absorb(a, p)
        a.h["id"] = i
        if new in out: warn("正名相撞", new)
        out[new] = a
    todo = D(list)
    for k, p in X.items():
        if k in used: continue
        n = ren.get(k, k[1])
        if n in PRE and PRE[n] != p.h["id"]: idm[p.h["id"]] = PRE[n]; p.h["id"] = PRE[n]
        nmm[k] = n; todo[n].append(k)
    PEND = []; AUTO = []
    for n, ks in todo.items():
        if len(ks) == 1 and n not in out: out[n] = X[ks[0]]; continue
        # 同正名、正文同引一段者视为同一人（前 239 组逐条看过，无一例外），记入“自动并”供复看
        ps = [X[k] for k in ks] + ([out[n]] if n in out else [])
        ls = [{key(x) for x in p.L if key(x)} for p in ps]
        if all(any(ls[i] & ls[j] for j in range(len(ls)) if j != i) for i in range(len(ls))):
            i = PRE.get(n) or min((p.h["id"] for p in ps), key=num)
            a = max(ps, key=lambda p: (sum(x.startswith(">") for x in p.L), p.h["id"] == i))
            for p in ps: idm[p.h["id"]] = i
            for k, v in list(idm.items()):
                if v in {p.h["id"] for p in ps}: idm[k] = i
            for p in ps:
                if p is not a: absorb(a, p)
            a.h["id"] = i; out[n] = a; AUTO.append((n, ks)); continue
        PEND.append(("同名未裁", n, ks))
        for k in ks: nn = f"{n}（待决·{k[0]}）"; nmm[k] = nn; out[nn] = X[k]
    old = {}
    for f in (TMP / "m/人物").glob("*/[!_]*.md"): old[f.stem] = f.parent.name
    for n in out:
        if n in old: PEND.append(("与旧书同正名", n, [old[n]]))
    # 同名而仅一种归属者（某分支改名或并人后，他分支之待立传行、待补互见行随改）
    al1 = D(set)
    for (b, n), m in nmm.items(): al1[n].add(m)
    one = {n: next(iter(m)) for n, m in al1.items() if len(m) == 1 and n not in out}
    builtid = {n: p.h["id"] for n, p in out.items()}
    # 人物表
    T = {}
    for f in sorted((TMP / "m/人物").glob("*/_*人物表.tsv")): T[str(f.relative_to(TMP / "m"))] = table(f)
    HEAD = T["人物/晋书/_传主预编人物表.tsv"][0]
    dfr = {}
    for w, new, why in R["表"]:              # 表 行：待立传行归并  分支:正名 → 留存正名
        b, n = w.split(":"); dfr[b, n] = new
    nid = {}
    def fix(b, c):
        c = (c + [""] * 6)[:6]; i, n = c[0], c[1]
        n2 = dfr.get((b, n)) or nmm.get((b, n)) or one.get(n, n)
        if n2 in builtid: i2 = builtid[n2]
        else: i2 = idm.get(i, i)
        if n2 not in builtid and i2.startswith("JS") and n2 not in old:
            i2 = nid.setdefault(n2, PRE.get(n2, i2))
        if i2 != i: idm[i] = i2
        c[0], c[1] = i2, n2
        if n2 in out: c[4], c[5] = "已立传", f"人物/{BOOK}/{n2}.md"
        elif n2 in TOOLD: c[4], c[5] = "已立传", f"人物/{old[n2]}/{n2}.md"
        return c
    for b in BR:
        for f in sorted((TMP / b / "人物").glob("*/_*人物表.tsv")):
            rel = str(f.relative_to(TMP / b)); L = table(f); o = TMP / ("0" + b) / rel
            if not o.exists():
                T[rel] = [L[0]] + [fix(b, c) for c in L[1:]]; continue
            O = {tuple(c) for c in table(o)}; cur = {c[0]: k for k, c in enumerate(T[rel])}
            for c in L[1:]:
                if tuple(c) in O: continue
                c = fix(b, c)
                if c[0] in cur:
                    if c[4] == "已立传" and T[rel][cur[c[0]]][4] != "已立传": T[rel][cur[c[0]]] = c
                    elif c[4] != "已立传" and c != T[rel][cur[c[0]]]: warn("旧表改动", rel, c)
                else: T[rel].append(c); cur[c[0]] = len(T[rel]) - 1
    seen = {}
    for rel, L in T.items():
        for c in L[1:]:
            if len(c) < 2: continue
            if len(c) >= 6 and c[1] in out: c[0], c[4], c[5] = builtid[c[1]], "已立传", f"人物/{BOOK}/{c[1]}.md"
            if seen.setdefault(c[1], c[0]) != c[0] and "JS" in c[0] + seen[c[1]]: warn("一名多号", c[1], seen[c[1]], c[0])
        done = set(); keep = []
        for c in L:
            if tuple(c[:4]) in done: continue
            done.add(tuple(c[:4])); keep.append(c)
        (ROOT / rel).write_text("\n".join("\t".join(c) for c in keep) + "\n", encoding="utf-8")
    byid = D(set)
    for n, i in seen.items(): byid[i].add(n)
    for i, ns in byid.items():
        if len(ns) > 1 and i.startswith("JS"): warn("一号多名", i, ns)
    # docs
    LOST = D(set); extra = D(list)
    absorbed = {}                             # 被并编号
    for ks, new, _ in grp:
        for k in ks: absorbed[k] = new
    NEWROW = {}
    for t in DOCS:
        rel = f"docs/{t}.tsv"; cur = rd(TMP / "m" / rel).splitlines(); have = set(cur); n0 = len(cur)
        loc = {}
        for b in BR:
            O = set(rd(TMP / ("0" + b) / rel).splitlines()); nb = []
            for l in rd(TMP / b / rel).splitlines():
                if l in O: continue
                c = l.split("\t")
                if t in ("补正文", "扫描复核"):
                    c[0] = idm.get(c[0], c[0])
                    if t == "扫描复核":
                        w = nmm.get((b, c[1])); 
                        if w: c[1] = w
                elif t in ("待补互见", "互见排除"): c[0] = dfr.get((b, c[0])) or nmm.get((b, c[0])) or one.get(c[0], c[0])
                l2 = "\t".join(c)
                if l2 in have: continue
                if t == "扫描复核":
                    k = (c[0], c[2] if c[2] == "排除" else "", c[3].split("｜")[0] if len(c) > 3 else "")
                    if k in loc: continue
                    loc[k] = 1
                have.add(l2); nb.append(l2)
                if t == "待补互见": extra[c[0]].append("- " + c[1])
            if t in ("待补互见", "互见排除") and O - set(rd(TMP / b / rel).splitlines()): warn("分支删行", b, t, len(O - set(rd(TMP / b / rel).splitlines())))
            cur += nb
        NEWROW[t] = len(cur) - n0; (ROOT / rel).write_text("\n".join(cur) + "\n", encoding="utf-8")
    ban = D(set)
    for c in table(ROOT / "docs/互见排除.tsv")[1:]: ban[c[0]].add(c[1])
    # 改名处在他人消歧等文字中的随改（只改带括注者）
    alias = {}
    for (b, n), m in nmm.items():
        if n != m and "（" in n: alias.setdefault(n, set()).add(m)
    alias = {n: next(iter(m)) for n, m in alias.items() if len(m) == 1 and n not in out}
    rx = re.compile("|".join(map(re.escape, sorted(alias, key=len, reverse=True)))) if alias else None
    def subn(s): return rx.sub(lambda m: alias[m[0]], s) if rx and isinstance(s, str) else s
    for who, _, why in R["注"]: note[who].append(why)
    G = D(list)
    for n in out: G[bn(n)].append(n)
    for n, p in out.items():
        for w in note.get(n, []):
            if w and w not in (p.h.get("消歧") or ""): p.h["消歧"] = (p.h["消歧"].rstrip("。") + "；" if p.h.get("消歧") else "") + w
        g = [x for x in G[bn(n)] if x != n]
        if g and not p.h.get("消歧") and not re.search("氏$|夫人$|公主$|后$|太妃$", bn(n)): p.h["消歧"] = f"与{'、'.join(g[:5])}{'等' if len(g) > 5 else ''}异人。"
        for k in ("消歧", "备注", "异文"):
            if p.h.get(k): p.h[k] = subn(p.h[k])
        add_hx(p, [x for x in extra.get(n, []) if "·".join(key(x) or ()) not in ban[n]])
        p.write(ROOT / f"人物/{BOOK}/{n}.md", n)
    # 旧书文件三方合并
    chg = D(list)
    for b in BR:
        for f in (TMP / b / "人物").glob("*/[!_]*.md"):
            rel = str(f.relative_to(TMP / b)); o = TMP / ("0" + b) / rel
            if o.exists() and o.read_bytes() != f.read_bytes(): chg[rel].append(b)
    for rel in list({f"人物/{old[n]}/{n}.md" for n in list(extra) + list(TOOLD) if n in old}): chg[rel]
    for rel, bs in chg.items():
        if not (ROOT / rel).exists(): warn("旧书文件已无", rel, bs); continue
        p = P(ROOT / rel)
        for b in bs: three(p, P(TMP / ("0" + b) / rel), P(TMP / b / rel), f"{rel}@{b}")
        n = Path(rel).stem
        for q in TOOLD.get(n, []): absorb(p, q)
        for w in note.get(n, []):
            if w and w not in (p.h.get("异文") or ""): p.h["异文"] = (p.h["异文"].rstrip("。") + "；" if p.h.get("异文") else "") + w
        add_hx(p, [x for x in extra.get(n, []) if "·".join(key(x) or ()) not in ban[n]])
        for k in ("消歧", "备注"):
            if p.h.get(k): p.h[k] = subn(p.h[k])
        p.write(ROOT / rel, p.h["姓名"])
    print("人物：", len(X), "→", len(out), "；旧书文件改动", len(chg), "；", NEWROW)
    name = {i: n for n, i in seen.items()}
    family(R, idm, name, builtid, subn, {**old, **{n: BOOK for n in out}}, seen)
    scripts()
    check(X, out, old, seen, R, PEND, miss, G, PRE, AUTO)


# ---------- 家族 ----------
def fload(b): return {f.stem: yaml.load(rd(f).split("---\n", 2)[1], Loader=Load) for f in sorted((TMP / b / "家族").glob("*.md"))}


def family(R, idm, name, builtid, subn, files, seen):
    M = fload("m"); F = M; moved = {}
    uni = {a: (n, int(w) if re.fullmatch(r"-?\d+", w.strip()) else None) for a, n, w in R["家"]}
    cate = {c[0]: c[1] for c in table(TMP / "m/docs/家族分类.tsv") if len(c) > 1}
    touched = set()
    for a in [x for x in uni if x in F]:                     # main 中的旧文件也可归一
        y = F.pop(a); merge_fam(F, uni[a][0], y, None, uni[a][1], a); touched.add(uni[a][0])
    Q = []
    for b in BR:
        B0 = fload("0" + b); Y = fload(b)
        for c in table(TMP / b / "docs/家族分类.tsv"):
            if len(c) > 1: cate.setdefault(c[0], c[1])
        for f, y in Y.items():
            o = B0.get(f)
            if o == y: continue
            for m in y["成员"]: remap(m, idm, name)
            for m in (o or {}).get("成员", []): remap(m, idm, name)
            t, d = uni.get(f, (None, None))
            if not t:
                t = f
                if o and f not in F:                          # main 已改名：找共有成员最多者
                    ids = {m["id"] for m in o["成员"]}
                    t = max(F, key=lambda g: len(ids & {m["id"] for m in F[g]["成员"]})); moved[f] = t
            Q.append((t, y, o, d, f"{b}:{f}")); touched.add(t)
    Q.sort(key=lambda q: -len(q[1]["成员"]))                  # 先大后小；与已并者无共同成员的押后
    while Q:
        rest = []
        for t, y, o, d, src in Q:
            if d is None and t in F and not {m["id"] for m in y["成员"]} & {m["id"] for m in F[t]["成员"]}: rest.append((t, y, o, d, src))
            else: merge_fam(F, t, y, o, d, src)
        if len(rest) == len(Q): t, y, o, d, src = rest.pop(0); merge_fam(F, t, y, o, d, src)
        Q = rest
    for who, rel, fn in R["亲"]:
        y = F.get(fn)
        if not y or who not in seen: warn("亲属行失效", who, rel, fn); continue
        m = next((m for m in y["成员"] if m["id"] == seen[who]), None)
        x, k = rel.split(":")
        if not m or x not in seen: warn("亲属行失效", who, rel, fn); continue
        if k in ("父", "母"): m[k] = seen[x]
        else:
            r = {"对象": seen[x], "关系": k}
            if r not in (m.get("其他关系") or []): m.setdefault("其他关系", []).append(r)
        touched.add(fn)
    for f in touched:
        y = F[f]; by = {m["id"]: m for m in y["成员"]}
        for m in y["成员"]:
            for k in ("父", "母"):
                if m.get(k) == m["id"]: m.pop(k)
        settle(f, y, by)
        y["成员"].sort(key=lambda m: m["世代"] if isinstance(m.get("世代"), int) else -99)
        y["备注"] = subn(y.get("备注") or "")
        for m in y["成员"]: m["关系"] = subn(m.get("关系") or "")
        ks = ["家族", "郡望", "时代", "已查", "家族依据", "备注", "成员"]
        y2 = {k: y[k] for k in ks if k in y} | {k: v for k, v in y.items() if k not in ks}
        (ROOT / f"家族/{f}.md").write_text("---\n" + ydump(y2) + f"---\n# {y['家族']}\n", encoding="utf-8")
    for f in (ROOT / "家族").glob("*.md"):
        if f.stem not in F: f.unlink()
    L = [c for c in rd(ROOT / "docs/家族分类.tsv").splitlines() if c.startswith("#") or c.split("\t")[0] in F or c.startswith("家族\t")]
    h = {l.split("\t")[0] for l in L}
    L += [f"{f}\t{cate.get(f, '将相臣僚')}" for f in sorted(touched) if f not in h]
    (ROOT / "docs/家族分类.tsv").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("家族：改动", len(touched), "，共", len(F), "；随 main 改名：", moved)
    # 检查
    memb = D(list)
    for f, y in F.items():
        by = {m["id"]: m for m in y["成员"]}
        if len(by) != len(y["成员"]): warn("家族重号", f)
        ns = collections.Counter(m["姓名"] for m in y["成员"])
        for n, c in ns.items():
            if c > 1 and f in touched: warn("家族重名", f, n)
        if f not in touched: continue
        for m in y["成员"]:
            memb[m["id"]].append(f)
            for k in ("父", "母"):
                if m.get(k):
                    q = by.get(m[k])
                    if not q: warn("父母不在册", f, m["姓名"], k, m[k], name.get(m[k], "?"))
                    elif isinstance(m.get("世代"), int) and isinstance(q.get("世代"), int) and m["世代"] - q["世代"] != 1: warn("父子代差", f, q["姓名"], q["世代"], m["姓名"], m["世代"])
            for r in m.get("其他关系") or []:
                if r["对象"] not in name: warn("亲属无号", f, m["姓名"], r)
            if m["id"] not in name: warn("成员无号", f, m["姓名"], m["id"])
    for i, fs in memb.items():
        fs = sorted(set(fs)); s = {re.sub("（.*", "", f) for f in fs}
        if len(fs) > 1 and len(s) == 1: warn("一人两见同姓家族", name.get(i, i), fs)


def remap(m, idm, name):
    m["id"] = idm.get(m["id"], m["id"]); m["姓名"] = name.get(m["id"], m["姓名"])
    for k in ("父", "母"):
        if m.get(k): m[k] = idm.get(m[k], m[k])
    rs = []
    for r in m.get("其他关系") or []:
        r = {**r, "对象": idm.get(r["对象"], r["对象"])}
        if r not in rs and r["对象"] != m["id"]: rs.append(r)
    if "其他关系" in m: m["其他关系"] = rs


def merge_fam(F, t, y, o, d, src):
    x = F.get(t); oby = {m["id"]: m for m in (o or {}).get("成员", [])}
    if x is None:
        x = F[t] = {**y, "家族": re.sub("（.*", "", t), "郡望": re.search("（(.*)）", t)[1], "成员": []}
        d = d or 0
    by = {m["id"]: m for m in x["成员"]}
    if d is None:
        c = collections.Counter(by[m["id"]]["世代"] - m["世代"] for m in y["成员"] if m["id"] in by and isinstance(by[m["id"]].get("世代"), int) and isinstance(m.get("世代"), int))
        if c:
            d = c.most_common(1)[0][0]
            if len(c) > 1: warn("世代不一", src, "→", t, dict(c), [m["姓名"] for m in y["成员"] if m["id"] in by and isinstance(by[m["id"]].get("世代"), int) and isinstance(m.get("世代"), int) and by[m["id"]]["世代"] - m["世代"] != d][:6])
        else:
            d = 0
            if x["成员"]: warn("世代无据可换算", src, "→", t)
    for m in y["成员"]:
        m = {**m}
        if isinstance(m.get("世代"), int): m["世代"] += d
        q = by.get(m["id"])
        if q is None: x["成员"].append(m); by[m["id"]] = m; continue
        z = oby.get(m["id"])
        for k in ("父", "母"):
            if m.get(k) and not q.get(k): q[k] = m[k]
            elif m.get(k) and q.get(k) != m[k]: warn("父母不一", t, m["姓名"], k, q[k], m[k], src)
        if z and z.get("关系") != m.get("关系") and q.get("关系") == z.get("关系"): q["关系"] = m.get("关系")
        elif not z and len(str(m.get("关系") or "")) > len(str(q.get("关系") or "")) and str(m["id"]).startswith("JS"): q["关系"] = m["关系"]
        if not isinstance(q.get("世代"), int) and m.get("世代") is not None: q["世代"] = m["世代"]
        for r in m.get("其他关系") or []:
            cur = q.setdefault("其他关系", [])
            same = [s for s in cur if s["对象"] == r["对象"]]
            if not same: cur.append(r)
    for k in ("已查", "家族依据"):
        x[k] = (x.get(k) or []) + [i for i in y.get(k) or [] if i not in (x.get(k) or [])]
    n1, n2, n0 = (x.get("备注") or ""), (y.get("备注") or ""), ((o or {}).get("备注") or "")
    if n2 and n2 != n0 and n2 not in n1 and not re.fullmatch(r"据晋书[^，；。]{0,12}。", n2):
        if n0 and n2.startswith(n0.rstrip("。")): n2 = n2[len(n0.rstrip("。")):].lstrip("。；")
        if n2: x["备注"] = (n1.rstrip("。") + "。" if n1 else "") + n2
    if BOOK in (x.get("已查") or []) and "晋" not in str(x.get("时代")): x["时代"] = f"{str(x['时代']).split('—')[0]}—晋"


def settle(f, y, by):
    """世代以父母为准顺推（父＋1）；只动本书新入者，旧成员不动"""
    for _ in range(12):
        ch = 0
        for m in y["成员"]:
            q = by.get(m.get("父") or "") or by.get(m.get("母") or "")
            if q and isinstance(q.get("世代"), int) and m.get("世代") != q["世代"] + 1 and str(m["id"]).startswith("JS"):
                m["世代"] = q["世代"] + 1; ch = 1
        if not ch: break
    for m in y["成员"]:                                       # 配偶同代
        if str(m["id"]).startswith("JS") and not m.get("父") and not m.get("母"):
            for r in m.get("其他关系") or []:
                q = by.get(r["对象"])
                if q and r["关系"] in ("夫", "妻") and isinstance(q.get("世代"), int): m["世代"] = q["世代"]


def scripts():
    base = {p.name: p.read_bytes() for p in (TMP / "m/scripts/批次").glob("*.py")}; got = {}
    for b in BR:
        o = {p.name: p.read_bytes() for p in (TMP / ("0" + b) / "scripts/批次").glob("*.py")}
        for p in sorted((TMP / b / "scripts/批次").glob("*.py")):
            t = p.read_bytes()
            if o.get(p.name) == t: continue
            if p.name in base or got.get(p.name, t) != t: warn("脚本须人工比对", b, p.name); continue
            got[p.name] = t; (ROOT / "scripts/批次" / p.name).write_bytes(t)
    print("脚本：", len(got))


# ---------- 检查与待决 ----------
def check(X, out, old, seen, R, PEND, miss, G, PRE, AUTO):
    rev = {tuple(sorted(a.split(";"))) for a, _, _ in R["异"]}; revn = {n for g in rev for n in g}
    G2 = D(list)
    for n, bk in list(old.items()):
        if bk == "三国志": G2[bn(n)].append(n)
    grp = []
    for g, ns in sorted(G.items()):
        ns = ns + G2.get(g, [])
        if len(ns) > 1 and tuple(sorted(ns)) not in rev and not set(ns) <= revn:
            grp.append((g, ns))
    q = lambda n: next((x for x in (P(ROOT / f"人物/{old.get(n, BOOK)}/{n}.md").L) if x.startswith(">")), "")[:70]
    def line(n):
        p = P(ROOT / f"人物/{old.get(n, BOOK)}/{n}.md")
        return f"  {p.h['id']} {n} 字{p.h.get('字') or '—'} {','.join(map(str, (p.h.get('出现卷') or {}).get(BOOK, [])[:8]))} ｜{p.h.get('备注')}｜{next((x for x in p.L if x.startswith('>')), '')[:80]}"
    with open(TMP / "待决.txt", "w", encoding="utf-8") as f:
        for k, n, ks in PEND: f.write(f"● {k} {n} {ks}\n")
        for n, ks in AUTO: f.write(f"◇ 自动并 {n} {[k[0] for k in ks]}\n")
        for g, ns in grp: f.write(f"○ 同基名 {g}\n" + "\n".join(line(n) for n in ns if n in out or n in old) + "\n")
    # 缺传
    lack = D(list); fut = D(list)
    allr = D(set)
    for f in (ROOT / "人物").glob("*/_*人物表.tsv"):
        for c in table(f)[1:]:
            if len(c) >= 5 and c[4] != "已立传" and c[1] not in out: allr[c[0], c[1]].add(c[3])
    for (i, n), nt in sorted(allr.items()):
        t = "；".join(sorted(nt))
        m = re.search(r"本传在晋书卷(\d+)", t)
        if m: lack[int(m[1])].append(n)
        elif i.startswith("JS"): fut[t[:16]].append(n)
    db = collections.Counter(c[0] for c in table(ROOT / "docs/待补互见.tsv")[1:] if len(c) > 1 and c[1].startswith(BOOK + "·") and c[0] not in out and c[0] not in old)
    known = {n for (_, n) in allr}
    with open(TMP / "缺传.txt", "w", encoding="utf-8") as f:
        f.write("一、本传在晋书而未立\n" + "\n".join(f"卷{j}：{'、'.join(v)}" for j, v in sorted(lack.items())))
        f.write("\n\n二、本传在后出之书（待立传）\n" + "\n".join(f"{k}：{'、'.join(v)}" for k, v in sorted(fut.items())))
        f.write("\n\n三、待补互见登记而无人立传、且不在上列者\n" + "、".join(f"{n}×{c}" for n, c in sorted(db.items()) if n not in known))
    k = collections.Counter(a for a, _ in WARN)
    with open(TMP / "警告.txt", "w", encoding="utf-8") as f: f.write("\n".join(f"{a}\t{b}" for a, b in sorted(WARN)) + "\n" + "\n".join("裁定行未中\t" + m for m in miss))
    print("警告：", dict(k), "；裁定行未中", len(miss))
    print("自动并", len(AUTO), "；待决：同名", len(PEND), "，同基名未看", len(grp), "；缺传", sum(map(len, lack.values())), "→ /tmp/js_hebing/{待决,缺传,警告}.txt")
    sys.exit(2 if PEND else 0)


if __name__ == "__main__":
    main()
