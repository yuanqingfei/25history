"""删去重复引文（2027-01-02 阶段 0 抽查）：同一段里，某条的范围已被另一条完全包含（含正文内重复）。

保留次序：正文 > 后世 > 互见；同节内保留较长者。互见的长段不能顶掉后世的短句（归类不同），只有部分重叠的不动。
用法：python3 scripts/批次/fix_chongfu.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bodyline
from reanchor import HX_ITEM, item_loc

def loc_of(l):
    r = bodyline.parse_line(l.strip())
    if r:
        return r[0]
    m = HX_ITEM.match(l.strip())
    return item_loc(m) if m else None


RANK = {"正文": 0, "后世": 1, "互见": 2}
n = files = 0
for f in bodyline.all_files():
    text = f.read_text(encoding="utf-8")
    head, body = text.split("---\n", 2)[1:]
    lines = body.split("\n"); sec = "正文"; items = []
    for i, l in enumerate(lines):
        if l.startswith("## "):
            sec = l[3:].strip()
        if sec == "品评依据":
            continue
        loc = loc_of(l)
        if loc:
            key, (a, b) = bodyline.span(loc)
            items.append((i, sec if sec in RANK else "正文", key, a, b))
    drop = set()
    for i, s, key, a, b in sorted(items, key=lambda x: (RANK[x[1]], x[3] - x[4], x[0])):
        for j, t, k2, x, y in items:
            if j != i and j not in drop and k2 == key and x <= a and b <= y and RANK[t] <= RANK[s]:
                drop.add(i); break
    if not drop:
        continue
    lines = [l for i, l in enumerate(lines) if i not in drop]
    # 删引文后连续的空行并一；删空了的小节、节连标题一起去掉
    out = []
    for i, l in enumerate(lines):
        if l.startswith(("### ", "## 后世", "## 互见")):
            rest = next((x for x in lines[i + 1:] if x.strip()), "## ")
            if rest.startswith("## ") or l.startswith("### ") and rest.startswith("#"):
                continue
        if l.strip() or not out or out[-1].strip():
            out.append(l)
    f.write_text("---\n" + head + "---\n" + "\n".join(out).rstrip("\n") + "\n", encoding="utf-8", newline="\n")
    n += len(drop); files += 1
print("删重复引文", n, "条，涉及", files, "人")
