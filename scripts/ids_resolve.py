"""把底本中的表意文字描述序列（IDS，如“[⿱𠫓廾]”）换成对应的 Unicode 字。

依据 cjkvi-ids（https://github.com/cjkvi/cjkvi-ids）反查：IDS → 字。
先把部首变体（⺨→犭、⺡→氵等）规范化，再查；简体底本里的 IDS 另试其繁体部件。
查不到的保留原样，列入 scripts/ids_map.tsv 的“未解”行，供人工补。

用法：python3 scripts/ids_resolve.py <cjkvi-ids 目录>   生成 scripts/ids_map.tsv
"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAT = re.compile(r"\[([⿰⿱⿲⿳⿴⿵⿶⿷⿸⿹⿺⿻][^\]]{1,14})\]")
VAR = str.maketrans({"⺨": "犭", "⺡": "氵", "⻏": "阝", "⺮": "竹", "⺾": "艹", "⻖": "阝", "⺘": "扌", "⺗": "心", "⺅": "亻",
                     "⻊": "足", "⺼": "月", "⻗": "雨", "⺌": "小", "⽎": "殳", "⻎": "辶", "⻟": "食", "⺶": "羊", "⺧": "牛", "⺲": "罒"})


def load(d):
    rev = {}
    for f in ["ids.txt", "ids-ext-cdef.txt"]:
        p = Path(d) / f
        if not p.exists():
            continue
        for ln in p.read_text(encoding="utf-8").splitlines():
            if ln.startswith("#") or ln.startswith(";;"):
                continue
            c = ln.split("\t")
            if len(c) < 3:
                continue
            ch = c[1]
            for ids in c[2:]:
                ids = re.sub(r"\[[^\]]*\]$", "", ids)
                rev.setdefault(ids, ch)
                rev.setdefault(ids.translate(VAR), ch)
    return rev


def main(d):
    rev = load(d)
    import opencc
    s2t = opencc.OpenCC("s2t")
    seen = {}
    for p in list((ROOT / "sources").rglob("*.md")):
        for m in PAT.finditer(p.read_text(encoding="utf-8")):
            seen[m.group(0)] = seen.get(m.group(0), 0) + 1
    rows, miss = [], []
    for k, n in sorted(seen.items(), key=lambda x: -x[1]):
        ids = k[1:-1]
        cand = [ids, ids.translate(VAR), s2t.convert(ids), s2t.convert(ids.translate(VAR))]
        ch = next((rev[c] for c in cand if c in rev), None)
        (rows if ch else miss).append((k, ch or "", n))
    out = ["IDS\t字\t次数"] + [f"{k}\t{c}\t{n}" for k, c, n in rows] + [f"{k}\t\t{n}\t未解" for k, c, n in miss]
    (ROOT / "scripts" / "ids_map.tsv").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"可解 {len(rows)}，未解 {len(miss)}；涉及 {sum(n for *_, n in rows)} 处")


if __name__ == "__main__":
    main(sys.argv[1])
