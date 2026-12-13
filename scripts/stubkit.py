"""写传脚本的公用工具（draft.py 生成的传稿 import 本模块）。

  load_ids("史记/_秦始皇本纪人物表.tsv")   读入编号（另读全部人物表，前卷编号亦可用）
  W(正名, meta, main=[...], pingping=[...], huxian=[...], houshi=[...], 时代="秦")
  L(书, 卷, 段, 原文片段)                  整句或表格单元的定位符（断言原文存在）
  G(段, 名)                                古今人表单元
  GJ(等第, 段, 名)                         → (meta 片段, 品评依据定位符)，等第按 GRADE 映射
  NB(年, 栏)                               史记年表中公元某年某栏（栏名如“周”“秦”“齐”，或列号）
  dz(年, 原文纪年, 推算, *依据, q=False)    一个生卒端点；die(...) 只有卒年
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from corpus import ROOT, juan_paras   # noqa: E402
from lizhuan import S, write_person    # noqa: E402

ID, built = {}, {}
GRADE = {"上上": "圣人", "上中": "君子", "上下": "君子", "中上": "普通", "中中": "普通", "中下": "普通",
         "下上": "普通", "下中": "小人", "下下": "恶贼"}
NONE = dict(品评="普通", 品评依据类型="无")
WEIPING = dict(品评="未评", 品评依据类型="无")   # 2026-12 起新立传暂不品评，留待日后补评
QH = "共和以前，年代不可确考"


def load_ids(*rosters):
    for t in sorted((ROOT / "人物").rglob("_*人物表.tsv")):
        for ln in t.read_text(encoding="utf-8").splitlines()[1:]:
            if "\t" in ln and not ln.startswith("#"):
                c = ln.split("\t")
                if c[0] != "—":
                    ID.setdefault(c[1], c[0])
    for r in rosters:   # 本卷人物表优先
        for ln in (ROOT / "人物" / r).read_text(encoding="utf-8").splitlines()[1:]:
            if "\t" in ln and not ln.startswith("#"):
                c = ln.split("\t")
                if c[0] != "—":
                    ID[c[1]] = c[0]


def L(b, j, pn, text):
    assert text in juan_paras(b, j)[pn - 1], (b, j, pn, text)
    return f"{b}·{j}·{pn}｜{text}"


def G(n, t):
    return L("汉书", "20", n, t)


def GJ(grade, n, t):
    return dict(类传=f"古今人表{grade}", 品评=GRADE[grade], 品评依据类型="类传归属"), G(n, t)


def _col(juan, name):
    head = juan_paras("史记", juan)
    for row in head[:8]:
        c = row.split("｜")
        if name in c:
            return c.index(name)
    raise KeyError(name)


def NB(year, col):
    """史记年表（卷14、15）中公元前 year 年、col 栏（栏名或列号）的单元格定位符。"""
    for j in ("14", "15"):
        try:
            k = col if isinstance(col, int) else _col(j, col)
        except KeyError:
            continue
        for n, row in enumerate(juan_paras("史记", j), 1):
            c = row.split("｜")
            if c[0] == str(year) and len(c) > k and c[k].strip():
                return L("史记", j, n, c[k])
    raise KeyError((year, col))


def dz(year, 纪年, 推算, *locs, q=False):
    """year：正数为公元前，负数为公元后（如 -5 即公元 5 年）"""
    return {"公元": (f"前{year}年" if year > 0 else f"{-year}年") + ("？" if q else ""), "原文纪年": 纪年, "推算": 推算, "依据": list(locs)}


def die(year, 纪年, 推算, *locs, q=False, born=None):
    return {"生": born, "卒": dz(year, 纪年, 推算, *locs, q=q)}


def W(nm, meta, main, pingping=(), huxian=(), houshi=(), 时代="", first="史记", qh=False, scan_note="无", reviewed=None):
    meta = dict(meta)
    meta = dict(id=ID[nm], 姓名=meta.pop("姓名", nm.split("（")[0]), 时代=时代, **meta)
    if "（" in nm:
        meta["文件名"] = nm
    if qh:
        meta["备注"] = QH + ("。" + meta["备注"] if meta.get("备注") else "")
    assert meta.get("身份") not in (None, "?"), f"{nm}：身份未填"
    p = write_person(first, meta, main=list(main), houshi=list(houshi), pingping=list(pingping),
                     huxian=list(huxian), scan_note=scan_note, reviewed=reviewed)
    built[meta["id"]] = str(p.relative_to(p.parents[2]))
    return p


def NBR(y1, y2, guo):
    """年表某国栏 y1—y2 年（公元前，y1>y2）间有记事（非单纯年数）的单元格定位符"""
    out = []
    for y in range(y1, y2 - 1, -1):
        try:
            loc = NB(y, guo)
        except Exception:
            continue
        t = loc.split("｜", 1)[1]
        if re.sub(r"^[一二三四五六七八九十]+", "", t).strip("。"):
            out.append(loc)
    return out


def XJ(*names, own, skip=(), juans=None):
    """史记他卷（除本卷 own 及 skip）中含任一称谓的段，每段取含该称谓的一句，作互见"""
    out = []
    for j in (juans or range(1, 131)):
        j = str(j)
        if j == str(own) or j in tuple(map(str, skip)):
            continue
        for i, para in enumerate(juan_paras("史记", j), 1):
            for nm in names:
                if nm in para:
                    out.append(S("史记", j, i, nm)); break
    return out


def Y15(year, k):
    """六国年表（卷15）某年一行中含 k 的单元格定位符"""
    for n, row in enumerate(juan_paras("史记", "15"), 1):
        c = row.split("｜")
        if c[0] == str(year):
            for x in c:
                if k in x:
                    return L("史记", "15", n, x)
    raise KeyError((year, k))
