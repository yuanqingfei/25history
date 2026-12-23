"""后汉书卷28下 冯衍传下：冯衍事迹（自陈疏、显志赋、废于家）补入其本传，子冯豹、妻任氏新立。"""
import sys
sys.path.insert(0, "scripts/批次")
from hhskit import run, P
from bu import bu
J = "28下"
def z(nm, t, note, ps, kw, era="东汉", role="臣属", ds=None, ex=None):
    return (nm, t, note, ps, kw if isinstance(kw, list) else [kw], era, role, ds, ex or {})
NEW = [
    z("任氏（冯衍妻）", "北地任氏女", "北地人，冯衍之妻，悍忌，不得畜媵妾，冯豹之母，后为衍所逐", [84, 85], "北地任氏", "两汉之际", "妇女"),
    z("冯豹", "子豹", "字仲文，冯衍之子，年十二母为父所出，后母欲毒害之而敬事愈谨，时人称孝；以诗、春秋教丽山下，号道德彬彬冯仲文；举孝廉拜尚书郎，忠勤不懈；河西副校尉，奏置戊己校尉，武威太守，永元十四年卒于官", [84, 85, 86], "冯豹", "东汉章和时", "臣属", None, {"字": "仲文"}),
]
Hh = {"桓谭": [86, 87], "阴兴": [], "鲍永": []}
Hh = {k: v for k, v in Hh.items() if v}
run(J, 28, "冯衍传下", NEW=NEW, Hh=Hh, base=101)
for pn in list(range(2, 85)) + [86, 87]:
    bu("冯衍", P("后汉书", J, pn), head="建武末以后" if pn == 2 else "", book="后汉书")
