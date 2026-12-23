"""复核 fam_hhs.py 所建家族的“依据”：依据须写出亲属关系。
对每个成员，以其父母、配偶、兄弟或子女为“对方”，在后汉书原文中找同时含本人名、对方名与亲属字的句子；
找到更贴切者即替换。替换不了的列出，人工处理。"""
import re, sys, yaml, glob, collections, subprocess
sys.path.insert(0, "scripts")
from corpus import ROOT, juan_paras, juan_list

KINC = set("子孙弟兄女妻母父姊妹嗣生甥舅侄姑夫")
FUX = {"淳于", "皇甫", "司马", "欧阳", "公孙", "第五", "诸葛", "夏侯", "上官", "鲜于", "令狐", "申屠", "澹台", "公沙"}
TITLE = re.compile(r"皇后|公主|贵人|夫人|太后|美人|单于|王$")
base = lambda n: re.sub(r"（.*?）", "", n)
def gv(n):
    b = base(n)
    if b[:2] in FUX and len(b) > 2: return [b, b[2:]]
    return [b, b[1:]] if len(b) >= 2 else [b]
JUANS = [k for k, *_ in juan_list("后汉书")]
SENT = []   # (juan, pn, start, end, text)
for j in JUANS:
    for pn, p in enumerate(juan_paras("后汉书", j), 1):
        if pn == 1: continue
        st = 0
        for m in re.finditer(r"[。；！？]", p):
            SENT.append((j, pn, p, st, m.end())); st = m.end()
        if st < len(p): SENT.append((j, pn, p, st, len(p)))
def names_of(m, alias):
    out = set(gv(m["姓名"])) | set(alias.get(m["id"], []))
    return {x for x in out if x and len(x) >= 1}
KP = "子孙弟兄女妻母父姊妹嗣生"
def hit(t, names):
    """名字出现：两字以上直接算；单字须紧邻亲属字（如“子拘”“拘嗣”“弟恭”）"""
    for x in names:
        if len(x) >= 2 and x in t: return True
        if len(x) == 1:
            for mm in re.finditer(re.escape(x), t):
                a, b = mm.start(), mm.end()
                if (a > 0 and t[a - 1] in KP) or (b < len(t) and t[b] in "嗣生卒"): return True
    return False
def good(t, mine, theirs):
    return bool(KINC & set(t)) and hit(t, mine) and hit(t, theirs)
def ok_now(t, mine):
    return bool(KINC & set(t)) and hit(t, mine)
def search(mine, theirs, prefer, allow):
    best = None
    for (j, pn, p, a, b) in SENT:
        if j not in allow: continue
        t = p[a:b]
        if len(t) > 160: continue
        if not good(t, mine, theirs): continue
        t2 = t.rstrip("。；！？").strip("“”‘’ ")
        score = (j not in prefer, len(t2))
        if best is None or score < best[0]:
            best = (score, f"后汉书·{j}·{pn}｜{t2}")
    return best[1] if best else None

PROTECT = {"刘肇", "邓绥", "刘缵", "刘秀", "刘庄", "刘縯", "刘玄", "刘发（长沙定王）", "刘买（舂陵侯）", "刘外", "刘回（巨鹿都尉）", "刘钦（南顿君）"}
def run(files):
    alias = {}
    for f in glob.glob(str(ROOT / "人物/*/*.md")):
        s = open(f, encoding="utf-8").read(4000)
        mi = re.search(r"\nid: (\S+)", s); ma = re.search(r"\n别称: \[(.*?)\]", s)
        if mi and ma: alias[mi.group(1)] = [x.strip() for x in ma.group(1).split(",") if x.strip()]
    global APPEAR
    APPEAR = {}
    for f in glob.glob(str(ROOT / "人物/*/*.md")):
        s = open(f, encoding="utf-8").read(3000)
        mi = re.search(r"\nid: (\S+)", s); ma = re.search(r"\n  后汉书: \[(.*?)\]", s)
        if mi and ma: APPEAR[mi.group(1)] = [x.strip(" '") for x in ma.group(1).split(",")]
    changed, left = 0, []
    for f in files:
        txt = open(f, encoding="utf-8").read()
        mh = re.match(r"---\n(.*?)\n---\n", txt, re.S)
        y = yaml.safe_load(mh.group(1))
        mem = {m["id"]: m for m in y["成员"]}
        kids = collections.defaultdict(list)
        for m in y["成员"]:
            for k in ("父", "母"):
                if m.get(k): kids[m[k]].append(m["id"])
        dirty = False
        for m in y["成员"]:
            if not str(m.get("依据", "")).startswith("后汉书"): continue
            mine = names_of(m, alias)
            others = [m.get("父"), m.get("母")] + [o["对象"] for o in m.get("其他关系") or []] + kids[m["id"]]
            theirs = set()
            for o in others:
                if o in mem: theirs |= names_of(mem[o], alias)
            if not theirs: continue
            t = m["依据"].split("｜", 1)[1]
            head = m["依据"].split("｜")[0].endswith("·1")
            if ok_now(t, mine) and not head: continue
            if m["姓名"] in PROTECT: continue
            loc = m["依据"].split("｜")[0]; j0, pn0 = loc.split("·")[1], int(loc.split("·")[2])
            if not head:
                p0 = juan_paras("后汉书", j0)[pn0 - 1]; i0 = p0.find(t)
                if i0 >= 0:
                    a0 = max(p0.rfind(c, 0, i0) for c in "。；！？") + 1
                    ends = [p0.find(c, i0 + len(t)) for c in "。；！？"]; ends = [e for e in ends if e >= 0]
                    b0 = min(ends) if ends else len(p0)
                    full = p0[a0:b0].strip("“”‘’ ")
                    if full != t and len(full) <= 120 and (good(full, mine, theirs) or (KINC & set(full[len(t):] if full.startswith(t) else full) and ok_now(full, mine))):
                        m["依据"] = f"{loc}｜{full}"; dirty = True; changed += 1; continue
            prefer = {m["依据"].split("·")[1]}
            allow = set(str(x) for x in (APPEAR.get(m["id"]) or [])) | prefer
            e = search(mine, theirs, prefer, allow)
            if e and e != m["依据"]:
                m["依据"] = e; dirty = True; changed += 1
            elif not e:
                left.append((f.split("/")[-1], m["姓名"], m["依据"][:40]))
        if dirty:
            open(f, "w", encoding="utf-8").write("---\n" + yaml.dump(y, allow_unicode=True, sort_keys=False, width=1000) + "---\n" + txt[mh.end():])
    return changed, left

if __name__ == "__main__":
    files = sys.argv[1:]
    ch, left = run(files)
    print("替换", ch, "未决", len(left))
    for x in left: print(*x, sep="\t")
