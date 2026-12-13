"""汉书卷4 文帝纪：刘恒补入汉书独有的养老、劝农、赐租、除盗铸钱令、除关无用传、举孝悌力田、免官奴婢等诏令措施；已立传者补互见。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from lizhuan import S, P
from addhx import add
from bu import bu
from hxj import hx_juan

J = "4"
s = lambda pn, x, y=None: S("汉书", J, pn, x, y)
p = lambda pn: P("汉书", J, pn)

BU = [(p(10), "史记·10·11"), (p(20), "史记·10·19"), (p(28), "史记·10·23"), (s(33, "夏四月，除盗铸钱令。更造四铢钱。"), "史记·10·23"), (p(36), "史记·10·24"),
      (p(49), "史记·10·24"), (p(50), "史记·10·24"), (p(51), "史记·10·24"), (p(52), "史记·10·24"), (p(53), "史记·10·25"),
      (p(65), "史记·10·33"), (s(69, "五月，赦天下。免官奴婢为庶人。"), "史记·10·34")]
n_bu = sum(bu("刘恒", loc, after=aft) for loc, aft in BU)
used = {l.split("｜")[0] for l, _ in BU}
n_hx = add("刘恒", *[p(i) for i in range(2, 75) if f"汉书·{J}·{i}" not in used])
n_auto = hx_juan("汉书", J, skip=("刘恒", "军臣单于", "殷周", "出于", "王孟", "於单（涉安侯）"))[1]
print("刘恒补正文", n_bu, "条、互见", n_hx, "条；自动互见", n_auto, "条")
