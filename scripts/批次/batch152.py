"""汉书卷18 外戚恩泽侯表：史记侯表及汉书他卷已立传者补表格互见；汉书列传有本传或事见者只编号（或沿用旧号），表格单元格登记于 docs/待补互见.tsv；
其余首封、嗣侯在此立传。表中另起一侯而列于子、孙栏者（如王氏五侯、新都侯莽、安平侯舜、武阳侯丹）为其子、孙。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from hb18 import final
from houhs import run, daibu
from lizhuan import S
from addhx import add

ps, res, DEFER = final()
NOTE = {}
for i, d in enumerate(ps):
    full = d["姓"] + d["名"]
    if d["段"] == 68 and full == "赵钦":
        NOTE[i] = "与新成侯赵钦（成帝赵皇后之弟）同名异人"
    if d["段"] in (128, 139) and full == "王崇":
        NOTE[i] = "与安成侯王崇（元后之弟）同名异人"
n, h, k = run("18", ps, res, "汉书/_外戚恩泽侯表人物表.tsv", "HS018", 身份="臣属", NOTE=NOTE, DEFER=DEFER)
T = lambda pn, a: S("汉书", "18", pn, a)
h += add("卫伉", T(43, "宜春侯伉"), book="史记")
h += daibu("上官安", [T(59, "桑乐侯安")])
print("立传", n, "人；补互见（含待补）", h, "条；末号", k)
