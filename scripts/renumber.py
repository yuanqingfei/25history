"""改编号：人物在更早的卷首见时，把暂定编号改为首见卷的编号。

  python3 scripts/renumber.py SJ007-007 SJ006-001 [SJ007-004 SJ006-020 …]

只允许改“待立传”者（已立传者的编号定后不改）；人物表、人物文件、家族文件中一并替换。
"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main(pairs):
    files = list((ROOT / "人物").rglob("*.tsv")) + list((ROOT / "人物").rglob("*.md")) + list((ROOT / "家族").glob("*.md"))
    for old, new in pairs:
        for p in (ROOT / "人物").rglob("*.md"):
            t = p.read_text(encoding="utf-8")
            if re.search(rf"^id: {old}$", t, re.M):
                sys.exit(f"{old} 已立传（{p.name}），编号不改")
        n = 0
        for p in files:
            t = p.read_text(encoding="utf-8")
            u = re.sub(rf"\b{old}\b", new, t)
            if u != t:
                p.write_text(u, encoding="utf-8"); n += 1
        print(f"{old} → {new}：{n} 个文件")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(list(zip(a[::2], a[1::2])))
