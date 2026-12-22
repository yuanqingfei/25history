"""（篇目段 62·39 只列篇名，不作互见。）
汉书卷62 司马迁传：前半录太史公自序，与史记相复，列互见；汉书独有：报任安书、身后其书传布及封史通子（补司马迁正文）。无新立传。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import P
from addhx import add
from bu import bu
from hxj import hx_juan
from houhs import daibu
from corpus import ROOT

J = "62"
p = lambda i: P("汉书", J, i)
rng = lambda a, b: list(range(a, b + 1))
n = 0
for i in rng(41, 115):
    n += bu("司马迁", p(i), after="末", head="报任安书" if i == 41 else "")
n += bu("司马迁", p(116), after="末", head="身后")
nh = add("司马迁", *[p(i) for i in rng(2, 40)] + [p(117)])
nh += add("任安", p(41)) + add("刘向", p(117), book="汉书") + add("李陵", *[p(i) for i in (64, 68, 71, 74, 80, 98, 113)])
nh += add("司马卬", p(3))
daibu("杨恽", [p(116)]); daibu("扬雄", [p(117)])
SKIP = ("司马迁", "任安", "刘向", "李陵", "刘向（剧魁侯）", "王莽（右将军）", "邯郸", "出于", "王当", "王喜", "王安", "王行", "史中", "子之", "从吏（曹参）", "狱吏（绛侯）", "孙子（道家）", "右贤王（孝文时）", "主父偃", "冯唐", "刘启", "刘武（梁孝王）", "刘濞", "卢绾", "司马相如", "吕后", "张耳", "张释之", "李广", "栾布", "田儋", "蒙恬", "郦食其", "陆贾", "陈余", "陈平", "陈涉", "韩安国", "韩王信", "项籍", "魏豹", "黥布", "孙卬", "赵长平（爰戚侯）")
na = hx_juan("汉书", J, skip=SKIP)[1]
print("补正文", n, "条；互见", nh, "条；自动互见", na, "条")
