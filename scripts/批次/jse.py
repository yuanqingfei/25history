"""晋书载记（卷101—130）共用：go() 在 jskit.run 之外，自动登记他卷传主的待补互见，并给本卷传主补他卷互见。
  DA：“正名|定位简式”逐行，指明他卷传主（或同名须辨者）在本卷的事迹；EX：自动登记时误中而剔除者。
  MAIN：{传主: [检索称谓]}，他卷含此称谓之句列入互见。"""
import re, sys
sys.path.insert(0, "scripts/批次")
from jskit import run, rosters, auto, unhx, find_book, juan_paras, BOOK, ROOT, spec
from addhx import add
import hxj, yaml
yaml.safe_load = lambda s: yaml.load(s, Loader=yaml.CSafeLoader)

# 载记所及三国以前名人，自动互见只认此单与晋书人物，余皆同名误中
FAMOUS = "曹操 曹丕 刘备 刘禅 诸葛亮 关羽 张飞 孙权 孙策 孙皓 董卓 袁绍 袁术 邓艾 姜维 王昶 孙炎 于扶罗 呼厨泉 羌渠 轲比能 黄皓 田丰 沮授 贾诩 公孙瓒 吕布 陈群 荀彧 王朗 华歆 管宁 檀石槐 刘虞".split()


def index():
    if hxj._IDX is None:
        names = {}
        fs = list((ROOT / "人物" / BOOK).glob("*.md")) + [q for b in ("三国志", "后汉书") for n in FAMOUS if (q := ROOT / "人物" / b / f"{n}.md").exists()]
        for f in fs:
            s = f.read_text(encoding="utf-8"); y = yaml.safe_load(s[4:s.index("\n---\n", 4)])
            if y.get("无名"): continue
            xm = y.get("姓名") or ""
            for n in set([xm] + list(y.get("别称") or [])):
                if n and len(n) >= 2 and (n == xm or hxj.ok_alias(n, xm)): names.setdefault(n, set()).add((f.parent.name, f.stem))
        for r in rosters().values():     # 他卷传主尚未立传者与之同名，作多义名处理
            if r[0].startswith(("JS", "SGZ")) and not r[5] and "本传在" in r[3]:
                b = re.sub(r"（.*", "", r[1])
                if len(b) >= 2: names.setdefault(b, set()).add(("预", r[1]))
        hxj._IDX = {k: v for k, v in names.items() if any(a != "预" for a, _ in v)}
    return hxj._IDX


hxj.index = index

# 全史扫描提速：各书只读一次，先按卷粗筛（结果与 scan.scan 相同）
import scan as _sm, corpus as _cm, lizhuan as _lz
_BK, _T, _scan0 = {}, [], _sm.scan


def _jl(b):
    if b not in _BK: _BK[b] = [(x, "\n".join(x[2])) for x in _cm.juan_list(b)]
    return [x for x, t in _BK[b] if any(k in t for k in _T)]


def _fast(path, *a, **k):
    m = yaml.safe_load(path.read_text(encoding="utf-8").split("---\n", 2)[1])
    _T[:] = m.get("检索词") or [m["姓名"]] + [x for x in (m.get("别称") or []) if len(x) >= 2]
    return _scan0(path, *a, **k)


_sm.juan_list = _jl; _sm.scan = _fast
if hasattr(_lz, "scan"): _lz.scan = _fast


def daibu(J, txt):
    p = ROOT / "docs/待补互见.tsv"; L = p.read_text(encoding="utf-8").splitlines(); have = set(L)
    for ln in txt.strip().splitlines():
        nm, sp = ln.split("|", 1)
        for l in spec(sp, J, [re.sub(r"（.*", "", nm)]):
            if not l.startswith("### ") and f"{nm}\t{l}" not in have:
                L.append(f"{nm}\t{l}"); have.add(f"{nm}\t{l}")
    p.write_text("\n".join(L) + "\n", encoding="utf-8")


def go(J, title, NEW, DA="", EX="", MAIN=None, DEFER="", **kw):
    J = str(J); old = rosters(); txt = "\n".join(juan_paras(BOOK, J)); ex = set((EX + " 左贵嫔 司马曜 王沈").split())
    new = {l.strip().split("|")[0] for l in NEW.strip().splitlines()}
    new |= {re.sub(r"（.*", "", n) for n in new}
    give = [l.strip() for l in DA.strip().splitlines() if l.strip()]
    done = {l.split("|")[0] for l in give}
    for nm, r in old.items():
        m = re.match(r"本传在晋书卷(\d+)", r[3])
        if m and not r[5] and nm not in new | ex | done and "（" not in nm and len(nm) >= 2 and nm in txt:
            give.append(f"{nm}|*")
    d = [x for x in DEFER.split() if not old.get(x.partition('=')[0], [''] * 6)[5]]   # 重跑时已立传者不再交 run，事后补回本卷人物表
    keep = [old[x.partition('=')[0]] for x in DEFER.split() if old.get(x.partition('=')[0], [''] * 6)[5]]
    for l in give:
        nm = l.split("|")[0]; r = old.get(nm)
        if r and not r[5] and nm not in {x.partition("=")[0] for x in d}:
            m = re.match(r"本传在晋书卷(\d+)", r[3]); d.append(f"{nm}={m.group(1) if m else '晋书'}")
    kw["SKIP"] = tuple(kw.get("SKIP", ())) + ("孔子（炽磐征西）", "方弘", "王旅", "冉智", "郑氏（石季龙妻）", "刘裕（刘元海子）", "刘隆（刘元海子）", "张重（巴獠）", "冯翊（莲勺令）", "涉归（襄城公）", "石越（后赵）", "谈玄（晋将军）", "高昌（石季龙将）", "王斌（冀州刺史）", "徐邈（王弥将）", "强国（前秦）")   # 易误中者
    run(J, title, NEW, " ".join(d), **kw)
    path = ROOT / "人物" / BOOK / f"_{title}人物表.tsv"; t = path.read_text(encoding="utf-8")
    path.write_text(t + "".join("\t".join(r) + "\n" for r in keep if f"\n{r[0]}\t" not in t), encoding="utf-8")
    built = rosters()
    daibu(J, "\n".join(l for l in give if not built.get(l.split("|")[0], [""] * 6)[5]))
    for l in give:      # 已立传者（重跑时）直接补互见
        nm, sp = l.split("|", 1)
        if built.get(nm, [""] * 6)[5]:
            add(nm, *spec(sp, J, [re.sub(r"（.*", "", nm)]), book=find_book(nm))
    for nm, ks in (MAIN or {}).items():
        hx = []
        for j in range(1, 131):
            if str(j) != J: hx += auto(str(j), ks)
        add(nm, *hx, book=BOOK)
    print("待补：", " ".join(l.split("|")[0] for l in give))
