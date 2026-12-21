"""汉书卷42 张周赵任申屠传：与史记张丞相列传相复，无新立传者，全卷列互见。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import P
from addhx import add
from hxj import hx_juan
from corpus import ROOT

J = "42"
p = lambda i: P("汉书", J, i)
rng = lambda a, b: list(range(a, b + 1))
H = {"张苍": rng(2, 4) + rng(13, 18) + [22], "周昌": rng(5, 11) + [22], "周苛": [5, 6], "赵尧": [8, 9, 11, 22], "任敖": [11, 12, 13, 22],
     "申屠嘉": rng(18, 22), "刘邦": [2, 3, 5, 6, 7, 8, 9, 12, 14, 18], "戚夫人": [7, 8]}
n_hx = 0
for nm, v in H.items():
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    n_hx += add(nm, *[p(i) for i in v], book=book)
n_auto = hx_juan("汉书", J, skip=tuple(H) + ("刘盈", "刘启", "刘恒"))[1]
print("互见", n_hx, "条；自动互见", n_auto, "条")
