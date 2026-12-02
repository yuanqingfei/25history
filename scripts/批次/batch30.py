"""史记卷27 天官书：立传魏鲜；太史公所列古之传天数者，已立传者（重黎待楚世家）补互见；秦汉天变应事补帝王互见"""
import sys; sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from lizhuan import S, P, mark_built
from stubkit import W, load_ids, built
from addhx import add
ROSTER = "史记/_天官书人物表.tsv"; load_ids(ROSTER)
s = lambda pn, a, b=None: S("史记", "27", pn, a, b)
W("魏鲜", dict(别称=["汉魏鲜"], 身份="方外", 备注="汉之占岁者，集腊明、正月旦决八风，以风向占岁之丰歉；太史公称“占岁则魏鲜”", 品评="普通", 品评依据类型="无"),
  main=[s(107, "而汉魏鲜集腊明正月旦决八风", "故八风各与其冲对，课多者为胜"), s(122, "夫自汉之为天数者，星则唐都，气则王朔，占岁则魏鲜")], 时代="西汉")
mark_built(ROSTER, built)
L114 = s(114, "昔之传天数者", "魏，石申")
n = 0
for nm in ("昆吾氏", "巫咸", "尹佚"):
    n += add(nm, L114)
n += add("秦始皇帝", P("史记", "27", 119))
n += add("项籍", P("史记", "27", 120))
n += add("刘邦", s(121, "汉之兴，五星聚于东井", "月晕参、毕七重"))
n += add("刘彻", s(121, "元光、元狩，蚩尤之旗再见", "此其荦荦大者"))
print("立传", len(built), "人；补互见", n, "条")
