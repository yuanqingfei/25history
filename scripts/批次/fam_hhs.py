"""后汉书家族补建：从人物表备注抽取“某之子/孙/弟/妻…”关系，连通成族，
三人以上、两代以上者建家族文件；与已有家族有共同成员者并入该家族（追加成员）。
依据取本卷原文中含该人本卷称谓（或父子名字）的分句。人工修正见 OVR / DROP / SPLIT。"""
import re, sys, glob, json, collections, yaml
from pathlib import Path
sys.path.insert(0, "scripts")
from corpus import ROOT, juan_paras, juan_list

rows = {}
for t in glob.glob(str(ROOT / "人物/*/_*人物表.tsv")):
    for l in open(t, encoding="utf-8").read().splitlines()[1:]:
        c = l.split("\t")
        if len(c) < 6 or not c[0] or c[0] in rows:
            continue
        rows[c[0]] = dict(id=c[0], nm=c[1], ch=c[2], note=c[3], st=c[4], file=c[5], tab=Path(t).name if False else t)
base = lambda n: re.sub(r"（.*?）", "", n)
for r in rows.values():
    if r["st"] == "已立传" and re.match(r"(本传|事见)[^；]*后汉书", r["note"]) and (ROOT / r["file"]).exists():
        m = re.search(r"\n备注: (.*)\n", (ROOT / r["file"]).read_text(encoding="utf-8"))
        if m and not re.match(r"(本传|事见)", m.group(1)):
            r["note0"] = r["note"]; r["note"] = m.group(1).strip("'\"")
            r["hhsnote"] = True
byname = collections.defaultdict(list); byfull = {}
for r in rows.values():
    if r["st"] != "已立传":
        continue
    byname[base(r["nm"])].append(r["id"]); byfull[r["nm"]] = r["id"]
EMP = {"光武帝": "刘秀", "光武": "刘秀", "世祖": "刘秀", "明帝": "刘庄", "显宗": "刘庄", "章帝": "刘炟", "肃宗": "刘炟", "和帝": "刘肇",
       "殇帝": "刘隆（殇帝）", "安帝": "刘祜", "顺帝": "刘保", "冲帝": "刘炳", "质帝": "刘缵", "桓帝": "刘志（桓帝）", "灵帝": "刘宏（灵帝）",
       "献帝": "刘协（献帝）", "少帝": "刘辩（少帝）", "光烈皇后": "阴丽华", "阴后": "阴丽华", "郭皇后": "郭圣通", "郭后": "郭圣通",
       "明德皇后": "马皇后（明帝）", "邓太后": "邓绥", "和熹皇后": "邓绥", "梁太后": "梁妠", "阎太后": "阎姬", "阎后": "阎姬"}
# 名字歧义的人工指定：（子名, 文中父名）→ 父正名
OVR = {"王霸": "王霸（广武）", "刘赐": "刘赐（更始丞相）", "刘嘉": "刘嘉（顺阳侯）", "邓奉": "邓奉（破虏将军）", "刘买": "刘买（舂陵侯）",
       "宋弘": "宋弘（中常侍）", "孙寿": "孙寿", "张济": "张济（司空）", "刘玄": "刘玄"}
DROP_SEG = ("字", "师", "所杀", "所害", "所诬", "所荐", "所举", "所辟", "门生", "弟子", "故吏", "部将", "之将", "客")
KIN = "长子|次子|中子|少子|养子|嗣子|兄子|弟子|从子|曾孙|玄孙|孙女|外孙|长女|少女|从弟|从兄|祖父|子|孙|女|弟|兄|妻|母|父|姊|妹|夫"
pat = re.compile(r"([一-鿿]{1,10}?)之(" + KIN + ")")
num = lambda i: int(i.split("-")[1])

def pick(ids, me, k):
    same = [i for i in ids if i[:6] == me[:6]]
    pool = same or [i for i in ids if i.startswith("HHS")] or ids
    if len(pool) == 1:
        return pool[0]
    if same:
        n = num(me)
        if k in ("父", "母", "祖父"):
            a = [i for i in same if num(i) > n]; return min(a, key=num) if a else None
        b = [i for i in same if num(i) < n]; return max(b, key=num) if b else None
    return None

def resolve(cand, me, k):
    for key, v in EMP.items():
        if cand.endswith(key) and v in byfull:
            return byfull[v]
    m = re.search(r"([一-鿿]{1,4}[王侯君令])([一-鿿])$", cand)
    if m:
        hits = [i for n, i in byfull.items() if re.fullmatch(r"刘" + m.group(2) + r"（[^）]*" + m.group(1)[-3:] + r"[^）]*）", n)]
        if len(hits) == 1:
            return hits[0]
    if len(cand) == 1 or (len(cand) >= 2 and cand[-2] in "王侯之后"):
        one = cand[-1]
        hits = [i for i, r in rows.items() if i[:6] == me[:6] and i != me and r["st"] == "已立传" and base(r["nm"]) == one]
        if len(hits) == 1:
            return hits[0]
    if re.search(r"[王侯]$", cand):
        for t in (cand, cand[-4:], cand[-3:]):
            hits = [i for n, i in byfull.items() if n.startswith("刘") and n.endswith("（" + t + "）") and i != me]
            hh = [i for i in hits if i.startswith("HHS")]
            if len(hh) == 1: return hh[0]
            if len(hits) == 1: return hits[0]
    for L in (8, 7, 6, 5, 4, 3, 2):
        if len(cand) < L:
            continue
        s = cand[-L:]
        if s in ("遗腹",):
            continue
        if s.endswith("氏") or s[-1] in "王侯公帝后" and len(s) == 2:
            continue
        if s in OVR and OVR[s] in byfull:
            return byfull[OVR[s]]
        ids = [i for i in byname.get(s, []) if i != me]
        if ids:
            return pick(ids, me, k)
    return None

from pathlib import Path
EDGES = []
K2 = "长兄|族兄|族弟|长子|次子|少子|中子|小女|长女|第[一二三四五六七八九]子|族子|兄子|姊子|外孙|曾孙|玄孙|从兄|从弟|庶兄|前母兄|母弟|同产弟|子|女|弟|兄|孙|妹|姊"
pat2 = re.compile(r"([一-鿿]{2,8}?)(" + K2 + r")$")
NORM = {"长兄": "兄", "小女": "女", "庶兄": "兄", "前母兄": "兄", "母弟": "弟", "同产弟": "弟"}
for r in rows.values():
    if not (r["id"].startswith("HHS") or r.get("hhsnote")) or r["st"] != "已立传":
        continue
    first = re.split(r"；", r["note"])[0]
    got = set()
    for seg in re.split(r"[，、；]", first)[:4]:
        if any(x in seg for x in DROP_SEG):
            continue
        for m in pat.finditer(seg):
            pid = resolve(m.group(1), r["id"], m.group(2))
            if pid and pid != r["id"] and pid not in got:
                EDGES.append((r["id"], m.group(2), pid)); got.add(pid)
        if "之" in seg:
            continue
        m = pat2.search(seg)
        if m:
            k = m.group(2); k = "子" if re.fullmatch(r"第.子", k) else NORM.get(k, k)
            pid = resolve(m.group(1), r["id"], k)
            if pid and pid != r["id"] and pid not in got:
                EDGES.append((r["id"], k, pid)); got.add(pid)
# 人工补边：只附入、不并族（跨族连接）
SOFT_MANUAL = [("刘买（舂陵侯）", "子", "刘发（长沙定王）")]
for a, k, b in SOFT_MANUAL:
    EDGES.append((byfull[a], k, byfull[b]))
SOFT_SET = {(byfull[a], k, byfull[b]) for a, k, b in SOFT_MANUAL}
json.dump(EDGES, open("/tmp/f/edges.json", "w"), ensure_ascii=False)
print("edges", len(EDGES))

# ———— 身份、性别 ————
FUXING_ = {"淳于", "皇甫", "司马", "欧阳", "公孙", "第五", "诸葛", "夏侯", "上官", "东方", "鲜于", "令狐", "申屠", "申徒", "澹台", "公沙", "胡母", "毌丘"}
def meta(i):
    f = ROOT / rows[i]["file"]
    if not f.exists():
        return {}
    s = f.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---", s, re.S)
    return yaml.safe_load(m.group(1)) if m else {}
META = {}
def M_(i):
    if i not in META:
        META[i] = meta(i)
    return META[i]
FEM_RE = re.compile(r"(公主|夫人|皇后|太后|贵人|妻|女|母|氏（|姬|君（)")
def female(i):
    y = M_(i)
    return y.get("身份") in ("妇女", "后妃") or bool(re.search(r"公主|皇后|太后|贵人|夫人|妻）|母）|氏（", rows[i]["nm"]))

# ———— 关系语义 ————
# (A, k, B): A 为 B 之 k
UP = {"子": 1, "长子": 1, "次子": 1, "中子": 1, "少子": 1, "嗣子": 1, "女": 1, "长女": 1, "少女": 1}
OTHER = {"养子": (1, "养父"), "兄子": (1, "伯叔父"), "弟子": (1, "伯叔父"), "从子": (1, "伯叔父"), "孙": (2, "祖父"), "孙女": (2, "祖父"),
         "曾孙": (3, "曾祖"), "族子": (1, "族父"), "族兄": (0, "族弟"), "族弟": (0, "族兄"), "姊子": (1, "舅"), "玄孙": (4, "高祖"), "外孙": (2, "外祖"), "从弟": (0, "从兄"), "从兄": (0, "从弟")}
SIB = {"弟": "兄", "兄": "弟", "姊": "弟妹", "妹": "兄姊"}

fam_of = {}
for f in (ROOT / "家族").glob("*.md"):
    y = yaml.safe_load(re.match(r"---\n(.*?)\n---", f.read_text(encoding="utf-8"), re.S).group(1))
    for m in y.get("成员") or []:
        if any(o.get("关系") in ("夫", "妻") for o in m.get("其他关系") or []):
            continue
        fam_of.setdefault(m["id"], f.stem)

def soft(a, k, b):
    """不并族的边：婚姻、外亲、母系"""
    return (a, k, b) in SOFT_SET or k in ("妻", "夫", "外孙", "姊子", "母") or (k in UP and female(b))
adj = collections.defaultdict(set)
for a, k, b in EDGES:
    if soft(a, k, b):
        continue
    adj[a].add(b); adj[b].add(a)
comps, seen = [], set()
for n in list(adj):
    if n in seen:
        continue
    st, c = [n], set()
    while st:
        x = st.pop()
        if x not in c:
            c.add(x); st += list(adj[x] - c)
    seen |= c; comps.append(c)

# ———— 世代 ————
def delta(k):
    if k in UP: return 1
    if k in OTHER: return OTHER[k][0]
    if k in SIB or k in ("妻", "夫"): return 0
    if k in ("父", "母"): return -1
    if k == "祖父": return -2
    return None
JL = {}
for key, *_ in juan_list("后汉书"):
    JL.setdefault(re.match(r"\d+", key).group(), []).append(key)
def juans(i):
    if not i.startswith("HHS"):
        m = re.search(r"后汉书[^（]*（卷(\d+)）", rows[i].get("note0", ""))
        ks = [str(x) for x in (M_(i).get("出现卷") or {}).get("后汉书", [])]
        if m:
            ks = [k for k in ks if re.match(m.group(1) + r"(上|下)?$", k)] + [k for k in ks if not re.match(m.group(1) + r"(上|下)?$", k)]
        return ks
    ks = JL.get(str(int(i[3:6])), [])
    if len(ks) > 1:
        ks = sorted(ks, key=lambda k: (k.endswith("下")) != (num(i) >= 101))
    return ks
KINC = set("子孙弟兄女妻母父姊妹嗣")
def clauses(p):
    out, st = [], 0
    for m in re.finditer(r"[，。；：！？]", p):
        out.append((st, m.start())); st = m.end()
    if st < len(p): out.append((st, len(p)))
    return out
def find(i, keys):
    for j in juans(i):
        for pn, p in enumerate(juan_paras("后汉书", j), 1):
            if pn == 1: continue
            cs = clauses(p)
            for ci, (a, b) in enumerate(cs):
                c = p[a:b]
                if any(k in c for k in keys):
                    if not KINC & set(c) and ci > 0:
                        a = cs[ci - 1][0]
                    t = p[a:b].strip("“”‘’ ")
                    if t and "{" not in t[-3:]:
                        return f"后汉书·{j}·{pn}｜{t}"
    return None
def scan(i, test, heading=False):
    for j in juans(i):
        for pn, p in enumerate(juan_paras("后汉书", j), 1):
            if (pn == 1) != heading:
                continue
            for (x, y) in clauses(p):
                c = p[x:y]
                if test(c):
                    return f"后汉书·{j}·{pn}｜{c.strip('“”‘’ ')}"
    return None
EVO = {"刘发（长沙定王）": "后汉书·1上·2｜出自景帝生长沙定王发", "刘买（舂陵侯）": "后汉书·1上·2｜发生舂陵节侯买", "刘秀": "后汉书·1上·2｜钦生光武", "刘庄": "后汉书·2·2｜光武第四子也", "刘縯": "后汉书·14·2｜光武之长兄也", "刘玄": "后汉书·11·2｜光武族兄也"}
def evidence(i, partner=None):
    if rows[i]["nm"] in EVO:
        return EVO[rows[i]["nm"]]
    ch = rows[i]["ch"]; nm = base(rows[i]["nm"]); gv = nm[2:] if nm[:2] in FUXING_ and len(nm) > 2 else (nm[1:] if len(nm) >= 2 else nm)
    kin = lambda c: bool(KINC & set(c))
    if re.search(r"皇后|公主|贵人|夫人|太后|美人|姬|君|氏", nm):
        e = find(i, [ch]) if len(ch) >= 2 else None
        if e: return e
        gv = "□"
    if len(ch) >= 2 and KINC & set(ch):
        e = find(i, [ch])
        if e: return e
    forms = [p + gv for p in ("长子", "次子", "中子", "少子", "嗣子", "子", "女", "弟", "兄", "孙", "妹", "姊", "妻")]
    e = scan(i, lambda c: any(f in c for f in forms))
    if e: return e
    if partner:
        pn_ = base(rows[partner]["nm"]); pg = pn_[1:] if len(pn_) >= 2 else pn_
        e = scan(i, lambda c: gv in c and pg in c and kin(c))
        if e: return e
    e = scan(i, lambda c: nm in c and kin(c)) if len(nm) >= 2 else None
    if e: return e
    e = scan(i, lambda c: gv in c and kin(c), heading=True)
    if e: return e
    e = scan(i, lambda c: gv in c and kin(c) and len(c) <= 20)
    if e: return e
    return (find(i, [ch]) if len(ch) >= 2 else None) or (find(i, [nm]) if len(nm) >= 2 else None)

# ———— 组族 ————
SKIP_FAM = {"袁（汝南汝阳）"}
CAT = {}
def short(i):
    n = re.split(r"[；]", rows[i]["note"])[0]
    return n[:40]
def build(c):
    E = [(a, k, b) for a, k, b in EDGES if a in c and b in c and not soft(a, k, b)]
    X = [(a, k, b) for a, k, b in EDGES if (a in c) != (b in c) and soft(a, k, b) and k not in ("妻", "夫")]
    gen = {}; root = max(c, key=lambda i: len(adj[i]))
    gen[root] = 0; changed = True; conflicts = []
    while changed:
        changed = False
        for a, k, b in E:
            d = delta(k)
            if b in gen and a not in gen: gen[a] = gen[b] + d; changed = True
            elif a in gen and b not in gen: gen[b] = gen[a] - d; changed = True
            elif a in gen and b in gen and gen[a] != gen[b] + d: conflicts.append((a, k, b))
    extra = []
    for a, k, b in X:
        d = delta(k)
        if a in gen and b not in gen: gen[b] = gen[a] - d; extra.append(b)
        elif b in gen and a not in gen: gen[a] = gen[b] + d; extra.append(a)
    par, oth, ev = {}, collections.defaultdict(list), {}
    for a, k, b in E + X:
        if k in UP: par.setdefault(a, {})["母" if female(b) else "父"] = b; ev.setdefault(a, b)
        elif k in ("父", "母"): par.setdefault(b, {})[k] = a; ev.setdefault(a, b)
        elif k in OTHER: oth[a].append((b, OTHER[k][1])); ev.setdefault(a, b)
        elif k == "祖父": oth[b].append((a, "祖父")); ev.setdefault(a, b)
    for a, k, b in E:
        if k in SIB:
            pa, pb = par.get(a, {}), par.get(b, {})
            if pb and not pa: par[a] = dict(pb)
            elif pa and not pb: par[b] = dict(pa)
            elif not pa and not pb: oth[a].append((b, SIB[k]))
            ev.setdefault(a, b)
    return gen, par, oth, ev, conflicts, extra
FAMS = []
for c in comps:
    if len(c) < 3:
        continue
    gen, par, oth, ev, conf, extra = build(c)
    if len(set(gen.values())) < 2:
        continue
    exist = {fam_of[i] for i in c if i in fam_of}
    if exist & SKIP_FAM:
        continue
    wives = [(a, b) for a, k, b in EDGES if k == "妻" and b in c and a not in c] + [(b, a) for a, k, b in EDGES if k == "夫" and a in c and b not in c]
    FAMS.append(dict(c=c | set(extra), gen=gen, par=par, oth=oth, ev=ev, conf=conf, exist=exist, wives=wives))
print("families", len(FAMS), "merge", sum(1 for f in FAMS if f["exist"]))

# ———— 写文件 ————
def junwang(i):
    m = re.match(r"(?:字[^，；]+，)?([一-鿿]{2,6}?)人[，；]", rows[i]["note"])
    return m.group(1) if m else None
def category(ids):
    sf = [M_(i).get("身份") for i in ids]
    if "帝王" in sf or "宗室" in sf or ("国王" in sf and "四夷" not in sf): return "皇室宗室"
    if "四夷" in sf or "国王" in sf: return "四夷"
    if "后妃" in sf: return "外戚"
    if sf.count("士民") * 2 > len(sf): return "士民"
    return "将相臣僚"
def mk(i, g, par, oth, ev, fallback=None):
    d = {"id": i, "姓名": rows[i]["nm"], "世代": g, "关系": short(i)}
    e = evidence(i, ev.get(i)) or (evidence(ev[i]) if ev.get(i) in rows else None) or fallback
    if not e:
        return None
    d["依据"] = e
    for k, v in (par.get(i) or {}).items():
        d[k] = v
    if oth.get(i):
        d["其他关系"] = [{"对象": b, "关系": r} for b, r in oth[i]]
    return d
FUXING = FUXING_ = {"淳于", "皇甫", "司马", "欧阳", "公孙", "第五", "诸葛", "夏侯", "上官", "东方", "鲜于", "令狐", "申屠", "申徒", "澹台", "公沙", "胡母", "毌丘", "尹敏"} - {"尹敏"}
NAME4 = {"檀石槐": "鲜卑（檀石槐）", "投鹿侯": "鲜卑（檀石槐）", "滇良": "烧当羌（滇良）", "烧当": "烧当羌（滇良）", "俞林": "于窴王（俞林）", "爰剑": "羌（爰剑）", "延": "莎车王（延）", "比": "南单于（比）", "臣磐": "疏勒王（臣磐）"}
names_used = {f.stem for f in (ROOT / "家族").glob("*.md")}
REPORT = []
cats = open(ROOT / "docs/家族分类.tsv", encoding="utf-8").read()
newcats = []
for F in FAMS:
    c, gen = F["c"], F["gen"]
    lo = min(gen.values())
    order = sorted(c, key=lambda i: (gen[i], i))
    if F["exist"]:
        fname = sorted(F["exist"])[0]
        path = ROOT / "家族" / f"{fname}.md"
        txt = path.read_text(encoding="utf-8")
        y = yaml.safe_load(re.match(r"---\n(.*?)\n---", txt, re.S).group(1))
        have = {m["id"]: m for m in y["成员"]}
        anchor = next(i for i in order if i in have)
        off = (have[anchor]["世代"] if isinstance(have[anchor]["世代"], int) else 1) - gen[anchor]
        add = []
        for i in order:
            if i in have: continue
            d = mk(i, gen[i] + off, F["par"], F["oth"], F["ev"])
            if d: add.append(d)
        for w, h in F["wives"]:
            if w not in have and h in have or h in c:
                d = mk(w, gen.get(h, 0) + off, {}, {w: [(h, "夫")]}, {w: h})
                if d and w not in have: add.append(d)
        y["成员"] += add
        if "后汉书" not in y.get("已查", []): y["已查"] = list(y.get("已查", [])) + ["后汉书"]
        body = txt[re.match(r"---\n(.*?)\n---\n", txt, re.S).end():]
        path.write_text("---\n" + yaml.dump(y, allow_unicode=True, sort_keys=False, width=1000) + "---\n" + body, encoding="utf-8")
        REPORT.append((fname, "并入", len(add)))
        continue
    mem = []
    for i in order:
        d = mk(i, gen[i] - lo + 1, F["par"], F["oth"], F["ev"])
        if d: mem.append(d)
    ids = {m["id"] for m in mem}
    for w, h in F["wives"]:
        if h in ids and w not in ids:
            d = mk(w, gen[h] - lo + 1, {}, {w: [(h, "夫")]}, {w: h})
            if d: mem.append(d); ids.add(w)
    # 父母须在族内
    for m in mem:
        for k in ("父", "母"):
            if k in m and m[k] not in ids: del m[k]
        if "其他关系" in m:
            m["其他关系"] = [o for o in m["其他关系"] if o["对象"] in ids] or None
            if not m["其他关系"]: del m["其他关系"]
    if len(mem) < 3 or len({m["世代"] for m in mem}) < 2:
        continue
    blood = [m["id"] for m in mem if not any(o["关系"] == "夫" for o in m.get("其他关系", []))]
    males = [i for i in blood if not female(i)] or blood
    def sn(n):
        n = base(n)
        return n[:2] if n[:2] in FUXING else n[0]
    xing = collections.Counter(sn(rows[i]["nm"]) for i in males).most_common(1)[0][0]
    g0 = min(gen[i] for i in males if sn(rows[i]["nm"]) == xing)
    tops = [i for i in males if gen[i] == g0 and sn(rows[i]["nm"]) == xing]
    root = max(tops, key=lambda i: len(rows[i]["note"]))
    jw = next((junwang(i) for i in [root] + males if junwang(i)), None)
    rn = base(rows[root]["nm"])
    cat = category(ids)
    if any(rows[i]["nm"] == "刘秀" for i in ids):
        fname, xing, wang = "东汉（刘氏）", "东汉", "南阳蔡阳刘氏"
    elif cat == "四夷" and NAME4.get(rn):
        fname = NAME4[rn]; xing, wang = fname.split("（")[0], fname.split("（")[1][:-1]
    else:
        kz = re.search(r"（(.*?)）", rows[root]["nm"])
        wang = f"{jw}·{rn}" if jw else (f"{kz.group(1)}·{rn}" if kz else rn)
        fname = f"{xing}（{wang}）"
        if fname in names_used:
            wang = f"{jw or '东汉'}·{rows[root]['nm']}"; fname = f"{xing}（{wang}）"
    names_used.add(fname)
    eras = [M_(i).get("时代") or "" for i in ids]
    era = "西汉末—东汉" if any(i[:2] in ("HS", "SJ") for i in ids) else "东汉"
    basis = [mem[0]["依据"]]
    h = {"家族": xing, "郡望": wang, "时代": era, "已查": ["后汉书"], "家族依据": basis,
         "备注": "据后汉书各传；亲属关系依本书原文，自动抽取后核对。", "成员": mem}
    (ROOT / "家族" / f"{fname}.md").write_text("---\n" + yaml.dump(h, allow_unicode=True, sort_keys=False, width=1000) + f"---\n# {xing}\n", encoding="utf-8")
    if fname + "\t" not in cats:
        newcats.append(f"{fname}\t{cat}")
    REPORT.append((fname, "新建", len(mem)))
if newcats:
    with open(ROOT / "docs/家族分类.tsv", "a", encoding="utf-8") as f:
        f.write("\n".join(newcats) + "\n")
for r in REPORT: print(*r)
print("合计", len(REPORT))
