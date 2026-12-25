"""晋书立传辅助（卷92—100 用）：在 jsb.go 之外再做——
  1. 整段引文末尾粘连的下一传篇题（如“……自有传。成公绥”）自动去掉；
  2. OUT：“正名 正名…”，并行各段（wt/a、c、d、e）已立传者，沿用其编号入本卷人物表（待立传）并把本卷所得登入待补互见；
     “正名=定位;定位”则用指定定位。运行时列出他段已立传而名见本卷、尚未处理者。"""
import re, sys, glob, yaml
sys.path.insert(0, "scripts")
if hasattr(yaml, "CSafeLoader"): yaml.safe_load = lambda s: yaml.load(s, Loader=yaml.CSafeLoader)   # 提速
import jskit, jsb
from corpus import ROOT, juan_paras
from jskit import unhx

base = lambda k: re.sub(r"（.*", "", k)
_spec, _auto, _ros = jskit.spec, jskit.auto, jskit.rosters


def clean(l):
    if l.startswith("### ") or "｜" not in l: return l
    a, t = l.split("｜", 1); b, j, pn = a.split("·"); pn = int(pn.split("-")[0])
    m = re.search(r"(?<=[。”])([^。，、；：？！“”]{1,14}?)(?:\([^()]*\)?)?$", t)
    if not m: return l
    ps = juan_paras(b, j)
    if pn < len(ps) and ps[pn - 1].endswith(t[-6:]) and (ps[pn].startswith(m.group(1)[:3]) or m.group(1)[:2] == ps[pn][:2]): t = t[:m.start()]
    return a + "｜" + t


def _uniq(f):
    def g(*a, **k): return [clean(x) for x in f(*a, **k)]
    return g


jskit.auto = jsb.auto = _uniq(_auto)
jskit.spec = jsb.spec = _uniq(_spec)
EXT, WAIT = {}, {}
for w in "acde":
    for f in sorted(glob.glob(f"/home/claude/wt/{w}/人物/晋书/_*人物表.tsv")):
        for ln in open(f, encoding="utf-8").read().split("\n")[1:]:
            r = ln.split("\t")
            if len(r) == 6 and r[5] and "/晋书/" in r[5]: EXT.setdefault(r[1], [r[0], w])
            elif len(r) == 6 and re.match(r"(JS|SGZ)", r[0]) and not WAIT.get(r[1], ["~"])[0] < r[0]: WAIT[r[1]] = [r[0], w, r[3]]
USE, NEWS = set(), set()


def ros(skip=None):
    o = _ros(skip)
    for k in USE:
        if k not in o: o[k] = [EXT[k][0], k, base(k), f"本传在晋书卷{int(EXT[k][0][2:5])}" if EXT[k][0][:2] == "JS" else "本传在晋书", "待立传", ""]
    for k in NEWS:      # 他段已编号待立传者，沿用其号
        if k not in o and k in WAIT: o[k] = [WAIT[k][0], k, base(k), WAIT[k][2], "待立传", ""]
    return o


jskit.rosters = jsb.rosters = ros


def go(J, title, NEW, BU="", FAM=None, HX="", OUT="", EXTRA="", NO="", LATER="", **kw):
    text = "\n".join(juan_paras("晋书", str(J))); R = _ros()
    new = {l.strip().split("|")[0] for l in NEW.strip().splitlines() if l.strip()}
    later = dict(x.split("=") for x in LATER.split())      # 后出之书另有本传者：“谢瞻=宋书卷56”，只编号
    NEWS.update(new); NEWS.update(later)
    if new & set(later): raise SystemExit("LATER 与 NEW 重")
    print("他段指本卷而未立：", " ".join(k for k, v in WAIT.items() if f"卷{J}" in re.findall(r"卷\d+", v[2]) and k not in new and not R.get(k, [""] * 6)[5]))
    outs = dict(x.partition("=")[::2] for x in OUT.split())
    for k in [k for k in outs if R.get(k, [""] * 6)[5] and k not in new]:      # 本分支已立传者，改作互见
        HX += "".join(f"\n{k}|{x}" for x in (outs.pop(k) or "*").split(";"))
    miss = [k for k in outs if k not in EXT and k not in R]
    if miss: raise SystemExit("OUT 他段无此人 " + " ".join(miss))
    for k in outs:
        if k in EXT: USE.add(k)
        elif k not in R: raise SystemExit("OUT 他段无此人 " + k)
    for k, sp in outs.items():
        if R.get(k, [""] * 6)[5]: raise SystemExit("OUT 已立传 " + k)
    seen = {l.split("|")[0].strip() for l in EXTRA.strip().splitlines()}
    print("他段已立传名见本卷而未处理：", " ".join(f"{k}({EXT[k][1]}{EXT[k][0]})" for k in EXT if len(base(k)) > 1 and "氏" not in base(k) and base(k) in text and k not in outs and k not in new and k not in NO.split() and k not in R))
    clash = [k for k in new if k in EXT and k not in R]
    if clash: print("！！新立与他段重名：", clash)
    pre = {l.split("\t")[1] for l in (ROOT / "人物/晋书/_传主预编人物表.tsv").read_text(encoding="utf-8").splitlines()[1:]}
    ex = [k for k in outs if k not in seen and k not in pre]
    add = "\n".join(f"{k}|*" for k in later if k not in seen) + "\n" + "\n".join(f"{k}|{outs[k] or '*'}" for k in ex)
    # 他段非传主者须经 DEFER 入表
    _run = jskit.run
    def run2(J_, t_, N_, D_, *a, **k_):
        have = {x.split("=")[0] for x in D_.split()}
        D_ += " " + " ".join(f"{k}={int(EXT[k][0][2:5]) if k in EXT and EXT[k][0][:2] == 'JS' else '他'}" for k in outs if k not in pre and k not in have)
        D_ += " " + " ".join(f"{k}={v}" for k, v in later.items() if k not in have and not (k in R and R[k][5]))
        return _run(J_, t_, N_, D_, *a, **k_)
    jsb.run = run2
    jsb.go(J, title, NEW, BU, FAM, HX, EXTRA="\n".join(x for x in (EXTRA + "\n" + add).splitlines() if x.strip()), **kw)
