"""汉书卷6 武帝纪：刘彻正文已多据汉书，再补徙关东贫民、告缗、榷酒酤；其余段列互见；已立传者补互见。"""
import sys, re
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from lizhuan import S, P, loc_of
from addhx import add
from bu import bu
from hxj import hx_juan

J = "6"
s = lambda pn, x, y=None: S("汉书", J, pn, x, y)
p = lambda pn: P("汉书", J, pn)
BU = [(p(101), "汉书·6·94"), (p(123), "汉书·6·118"), (p(205), "汉书·6·202")]
n_bu = sum(bu("刘彻", loc, after=aft) for loc, aft in BU)
have = {loc_of(l).split("｜")[0] for l in open("人物/史记/刘彻.md", encoding="utf-8").read().split("\n## ")[0].split("\n") if l.startswith("> ")}
n_hx = add("刘彻", *[p(i) for i in range(2, 252) if f"汉书·{J}·{i}" not in have])
n_auto = hx_juan("汉书", J, skip=("刘彻", "陶青", "当时（众利侯）", "殷周", "出于", "建德（赵相）"))[1]
n_auto += add("庄青翟", p(118))
print("刘彻补正文", n_bu, "条、互见", n_hx, "条；自动互见", n_auto, "条")
