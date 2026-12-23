"""后汉书逐卷立传共用：一卷一个批次，按统一格式列新立人物、已有待立传者、互见、待补、异名，调用本函数即可。

NEW 每项：(正名, 本卷称谓, 备注, 段号列表或定位符列表, 检索词, 时代, 身份, 消歧, 附加meta)
  身份缺省“臣属”；无名者在附加meta里写 无名=True。
BUILD 每项：(正名, meta字典, 正文段号, 互见段号, 时代) —— 他卷已编号“待立传”者在本卷立传。
DEFER 每项：(正名, 本卷称谓, 段号, 本传所在)——本传在他卷（含本书后卷）者，本卷只编号。
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from zhihs import Zhi
from lizhuan import P, S, mark_built
from stubkit import W, WEIPING, built, load_ids
from addhx import add
from houhs import daibu
from hxj import hx_juan
from fm import alias, setfield
from bu import bu
from corpus import ROOT
from skipcommon import COMMON

BOOK = "后汉书"


def locs(J, xs):
    return [P(BOOK, J, x) if isinstance(x, int) else x for x in xs]


def run(J, num, title, NEW=(), BUILD=(), DEFER=(), Hh=None, DAIBU=None, ALIAS=(), SKIP=(), base=1, defer_base=None):
    z = Zhi(num, title, book=BOOK, pre="HHS")
    names = []
    clash = [it[0] for it in NEW if it[0] in z.old]
    if clash:
        raise SystemExit("与他卷人物重名，须加括注：" + " ".join(f"{c}（{z.old[c][0]}·{z.old[c][3][:20]}）" for c in clash))
    for i, it in enumerate(NEW, base):
        nm, t, note, main, terms, era = it[:6]
        role = it[6] if len(it) > 6 and it[6] else "臣属"
        ds = it[7] if len(it) > 7 else None
        ex = dict(it[8]) if len(it) > 8 and it[8] else {}
        kw = {"role": role}
        if ds:
            kw["消歧"] = ds
        kw.update(ex)
        z.person(i, nm, t, note, locs(J, main), terms or [t], era=era, **kw)
        names.append(nm)
    for b in BUILD:
        z.defer(b[0], b[0], locs(J, b[2][:1])[0])
        names.append(b[0])
    for k, d in enumerate(DEFER, defer_base or base + 300):
        nm, t, pn, where = d
        z.defer(nm, t, P(BOOK, J, pn), i=k, where=where)
        names.append(nm)
    z.wait = [w for w in z.wait if w[0] not in {b[0] for b in BUILD}]
    z.run()
    load_ids(z.roster)
    for nm, meta, main, hx, era in BUILD:
        W(nm, dict(meta, **WEIPING), main=locs(J, main), huxian=locs(J, hx), 时代=era, first=BOOK)
    mark_built(z.roster, {k: v.replace("\\", "/") for k, v in built.items()})
    for a in ALIAS:
        alias(*a[:2], **(a[2] if len(a) > 2 else {}))
    nh = 0
    for nm, v in (Hh or {}).items():
        bk = next((b for b in ("史记", "汉书", BOOK) if (ROOT / f"人物/{b}/{nm}.md").exists()), None)
        if not bk:
            print("无此人", nm); continue
        nh += add(nm, *locs(J, v), book=bk)
        names.append(nm)
    for nm, v in (DAIBU or {}).items():
        daibu(nm, locs(J, v))
        names.append(nm)
    na = hx_juan(BOOK, J, skip=tuple(names) + tuple(SKIP) + COMMON)[1]
    print("互见", nh, "条；自动互见", na, "条")
