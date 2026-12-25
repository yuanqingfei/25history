"""晋书 js031—js043、js001—js010 批次共用：待补互见登记（已立传者直接加互见）。"""
import sys, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from jskit import ROOT, spec, find_book, rosters
from addhx import add

# 三国以前同名者，晋书各卷自动互见屡屡误中
BAD = ("刘曜（军营令史）", "孙秀（吴）", "张方（张燕子）", "王定（王允子）", "王广（王凌子）", "蔡氏（刘表妻）", "贾模（贾穆子）", "施宽", "王昱", "纺绩",
       "傅祗（魏博士）", "张华（张恭从弟）", "文武（文休子）", "太康", "位居（夫余大使）", "弥加", "吴平", "高尚（抚夷将军）", "王乔（王基从弟）", "曹统（宗正）", "孙亮")


def daibu(J, txt):
    J = str(J); p = ROOT / "docs/待补互见.tsv"; L = p.read_text(encoding="utf-8").splitlines(); have = set(L); ids = rosters()
    for ln in txt.strip().splitlines():
        if not ln.strip(): continue
        nm, sp = ln.split("|", 1)
        assert nm in ids, ("待补互见正名不在表", nm)
        ls = spec(sp, J, [re.sub(r"（.*", "", nm)])
        if find_book(nm):
            add(nm, *ls, book=find_book(nm)); continue
        for l in ls:
            if f"{nm}\t{l}" not in have:
                L.append(f"{nm}\t{l}"); have.add(f"{nm}\t{l}")
    p.write_text("\n".join(L) + "\n", encoding="utf-8")


# 底本把下一人的小标题接在上一段之末（“……皇后。景怀夏侯皇后”），引文截去
import jskit
_spec = jskit.spec
TAIL = re.compile(r"(?<=[。！？”’])[^。！？”’，；：、]{2,14}(\([^()]*\))?$")


def spec(*a):
    out, seen = [], set()
    for l in _spec(*a):
        l = l if l.startswith("### ") else TAIL.sub("", l)
        if l.startswith("### ") or l not in seen:
            seen.add(l); out.append(l)
    return out


jskit.spec = spec


def zs(txt, dai="西晋"):
    """宗室简写：行首“王 ”者身份为国王，其余为宗室；补时代"""
    out = []
    for l in txt.strip().splitlines():
        if not l.strip(): continue
        w = l.startswith("王 "); l = l[2:] if w else l
        if "|身=" not in l: l += "|身=" + ("国王" if w else "宗室")
        if "|代=" not in l: l += "|代=" + dai
        out.append(l)
    return "\n".join(out) + "\n"
