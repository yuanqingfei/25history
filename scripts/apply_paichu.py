"""按 docs/互见排除.tsv 从人物文件的互见中删去误中条目"""
import re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
rows = [l.split("\t") for l in (ROOT / "docs" / "互见排除.tsv").read_text(encoding="utf-8").splitlines()[1:] if l.strip()]
n = 0
for nm, pos, *_ in rows:
    for b in ("史记", "汉书"):
        p = ROOT / "人物" / b / f"{nm}.md"
        if not p.exists():
            continue
        s = p.read_text(encoding="utf-8")
        if "\n## 互见\n" not in s:
            continue
        a, t = s.split("\n## 互见\n", 1)
        keep = [l for l in t.split("\n") if not re.match(r"- \[?" + re.escape(pos) + r"｜", l)]
        if len(keep) != len(t.split("\n")):
            n += len(t.split("\n")) - len(keep)
            p.write_text(a + "\n## 互见\n" + "\n".join(keep), encoding="utf-8")
print("删去", n, "条")
