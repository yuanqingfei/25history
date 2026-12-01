"""史记卷15 六国年表：周、秦二栏补入已立传诸王互见（元年及纪事之格）；
第237段（始皇元年）以后周栏已除，秦居第1栏。魏、韩、赵、楚、燕、齐各栏待各世家"""
import re, sys; sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from corpus import juan_paras
from stubkit import L
from addhx import add
T = juan_paras("史记", "15")
NUM = re.compile(r"^[一二三四五六七八九十]+。*$")


def assign(k, reigns, lo=7, hi=10 ** 6, extra=()):
    n, starts = 0, [s for s, _ in reigns] + [hi]
    for pn, row in enumerate(T, 1):
        c = row.split("｜")
        if not (lo <= pn < hi) or len(c) <= k or not c[k].strip() or NUM.match(c[k]):
            continue
        for i, (s, nm) in enumerate(reigns):
            if s <= pn < starts[i + 1]:
                n += add(nm, L("史记", "15", pn, c[k]))
    for pn, nm in extra:
        n += add(nm, L("史记", "15", pn, T[pn - 1].split("｜")[k]))
    return n


ZHOU = [(7, "元王（周）"), (15, "定王（周·介）"), (43, "考王（周）"), (58, "威烈王（周）"), (82, "安王（周）"), (108, "烈王（周）"), (115, "显王（周）"),
        (163, "慎靓王（周）"), (169, "赧王（周）")]
QIN = [(7, "厉共公"), (41, "躁公"), (55, "怀公（秦）"), (59, "灵公（秦）"), (69, "简公（秦）"), (84, "惠公（秦·简公子）"), (97, "出子（惠公子）"),
       (99, "献公（秦）"), (122, "孝公（秦）"), (146, "惠文王（秦）"), (173, "武王（秦）"), (177, "昭襄王（秦）"), (233, "孝文王（秦）"), (234, "庄襄王（秦）")]
n = assign(1, ZHOU, hi=237)
n += assign(2, QIN, hi=237, extra=[(58, "灵公（秦）"), (68, "简公（秦）"), (98, "献公（秦）"), (145, "惠文王（秦）"), (233, "庄襄王（秦）")])
n += assign(1, [(237, "秦始皇帝"), (273, "秦二世")], lo=237, extra=[(276, "子婴"), (276, "赵高"), (273, "秦始皇帝")])
print("补互见", n, "条")
