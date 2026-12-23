"""三国志吴书后半（卷56—65）立传的辅助：
  daibu_auto(J, {正名: [称谓…]})：本传在他卷（或本书他段）而尚未立传者，把本卷含其称谓的句子登记到 docs/待补互见.tsv，立传时由 write_person 并入互见；
  xvol(J, {文件名: [称谓…]}, only=None)：本卷新立传者在本书他卷出现处（含称谓之句）补入互见；only 指定卷。"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sgzkit import auto, ROOT, find_book
from addhx import add


def daibu(name, locs):
    p = ROOT / "docs" / "待补互见.tsv"
    lines = p.read_text(encoding="utf-8").splitlines()
    have = set(lines)
    new = [f"{name}\t{l}" for l in locs if f"{name}\t{l}" not in have]
    if new:
        p.write_text("\n".join(lines + new) + "\n", encoding="utf-8")
    return len(new)


def daibu_auto(J, d):
    n = 0
    for nm, names in d.items():
        n += daibu(nm, auto(str(J), names if isinstance(names, (list, tuple)) else [names]))
    print("待补互见", n, "条")
    return n


def xvol(J, d, only=None):
    n = 0
    for nm, names in d.items():
        names = names if isinstance(names, (list, tuple)) else [names]
        vols = only.get(nm) if isinstance(only, dict) and nm in only else range(1, 66)
        locs = []
        for k in vols:
            if str(k) == str(J):
                continue
            locs += auto(str(k), names)
        if locs:
            n += add(nm, *locs, book=find_book(nm))
    print("他卷互见", n, "条")
    return n
