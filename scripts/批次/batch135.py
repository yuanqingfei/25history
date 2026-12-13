"""汉书卷2 惠帝纪：刘盈补入汉书独有的即位赏赐、城长安、冠礼除挟书律等施政；已立传者补互见。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from lizhuan import S, P
from addhx import add
from bu import bu
from hxj import hx_juan

J = "2"
s = lambda pn, x, y=None: S("汉书", J, pn, x, y)
p = lambda pn: P("汉书", J, pn)

BU = [(p(2), "史记·9·4"), (p(3), "史记·9·4")] + [(p(i), "史记·97·19") for i in (5, 9, 10, 11, 12, 13, 14, 15, 16, 19, 22, 24, 26, 27)] + [(s(29, "九月辛丑，葬安陵。"), "史记·9·7")]
n_bu = sum(bu("刘盈", loc, after=aft) for loc, aft in BU)
used = {l.split("｜")[0] for l, _ in BU}
n_hx = add("刘盈", *[p(i) for i in range(2, 31) if f"汉书·{J}·{i}" not in used])
n_auto = hx_juan("汉书", J, skip=("刘盈", "公孙耳"))[1]
n_man = 0
for nm, locs in (("如意（赵隐王）", [s(4, "元年冬十二月，赵隐王如意薨。")]), ("刘肥", [s(6, "二年冬十月，齐悼恵王来朝", "尊公主为太后。")]), ("刘仲", [s(8, "郃阳侯仲薨。")]),
                 ("闽君摇", [p(11)]), ("尉佗", [s(13, "南越王赵佗称臣奉贡。")]), ("孝惠张皇后", [p(14)]), ("樊哙", [p(25)]), ("吕后", [s(2, "尊皇后曰皇太后。")])):
    n_man += add(nm, *locs)
print("刘盈补正文", n_bu, "条、互见", n_hx, "条；自动互见", n_auto, "条；手补", n_man, "条")
