"""汉书卷57 司马相如传（上、下）：与史记司马相如列传相复（诸赋、喻巴蜀檄、难蜀父老、封禅文皆同），无新立传者，全卷列互见。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import P
from addhx import add
from hxj import hx_juan
from corpus import ROOT, juan_paras

nh = na = 0
for J in ("57上", "57下"):
    T = juan_paras("汉书", J)
    p = lambda i: P("汉书", J, i)
    idx = [i for i, t in enumerate(T, 1) if "相如" in t]
    nh += add("司马相如", *[p(i) for i in idx])
    for nm in ("卓文君",):
        if (ROOT / f"人物/史记/{nm}.md").exists():
            nh += add(nm, *[p(i) for i, t in enumerate(T, 1) if "文君" in t])
    na += hx_juan("汉书", J, skip=("司马相如", "其石", "广汉（常乐侯）", "卓文君"))[1]
print("互见", nh, "条；自动互见", na, "条")
