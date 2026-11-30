"""查《汉书·古今人表》（卷20）中人物的等第，作为品评依据（类传：古今人表上上 等）。
表的每行九栏：上上（圣人）、上中（仁人）、上下（智人）、中上、中中、中下、下上、下中、下下（愚人）。
用法: python3 scripts/gujin.py 名字 [名字...]      （名字可写简称，先精确匹配单元格，再包含匹配）
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from corpus import juan_paras

GRADES = ["上上", "上中", "上下", "中上", "中中", "中下", "下上", "下中", "下下"]


def table():
    rows = []
    for pn, p in enumerate(juan_paras("汉书", "20"), 1):
        if "｜" not in p:
            continue
        cells = p.split("｜")
        if cells[0] in ("上上", "圣人"):
            continue
        for i, c in enumerate(cells[:9]):
            if c.strip():
                rows.append((c.strip(), GRADES[i], pn))
    return rows


def lookup(names):
    T = table()
    out = []
    for n in names:
        exact = [r for r in T if r[0] == n]
        hits = exact or [r for r in T if n in r[0]]
        out += [(n, cell, g, f"汉书·20·{pn}｜{cell}") for cell, g, pn in hits]
    return out


if __name__ == "__main__":
    for n, cell, g, loc in lookup(sys.argv[1:]):
        print(f"{n}\t{g}\t{loc}")
