"""汉书卷37 季布栾布田叔传：与史记季布栾布列传、田叔列传（含褚补田仁）相复，无新立传者，各段列互见。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from lizhuan import P, S
from addhx import add
from hxj import hx_juan
from corpus import ROOT

J = "37"
p = lambda i: P("汉书", J, i)
MAN = {"季布": [1, 2, 3, 4, 5, 6, 18], "季心": [5], "丁公（季布舅）": [6], "濮阳周氏": [1], "夏侯婴": [1], "刘邦": [1, 6, 11, 12], "袁盎": [5, 13],
       "栾布": [7, 8, 9, 18], "栾贲": [9], "田叔": [10, 11, 12, 13, 14, 15, 16, 18], "刘余（鲁共王）": [14, 15], "田仁": [16, 17],
       "卫青": [17], "窦皇后": [13]}
n_man = 0
for nm, v in MAN.items():
    for book in ("史记", "汉书"):
        if (ROOT / f"人物/{book}/{nm}.md").exists():
            n_man += add(nm, *[p(i) for i in v], book=book); break
    else:
        print("无此人", nm)
from houhs import daibu
daibu("刘据", [S("汉书", J, 17, "戾太子举兵，仁部闭城门，令太子得亡")])
n_auto = hx_juan("汉书", J, skip=tuple(MAN) + ("刘盈", "刘彻"))[1]
print("互见", n_man, "条；自动互见", n_auto, "条")
