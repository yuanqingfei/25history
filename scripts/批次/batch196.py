"""汉书卷55 卫青霍去病传：与史记卫将军骠骑列传相复，无新立传者，全卷列互见。
异名：平阳侯曹时汉书作“曹寿”，卫孺汉书作“君孺”。霍仲孺、霍光待汉书霍光传（卷68）。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import P, S
from addhx import add
from hxj import hx_juan
from houhs import daibu
from fm import alias
from corpus import ROOT, juan_paras

J = "55"
p = lambda i: P("汉书", J, i)
s = lambda i, x, y=None: S("汉书", J, i, x, y)
rng = lambda a, b: list(range(a, b + 1))
T = juan_paras("汉书", J)
alias("曹时", "曹寿", yiwen="汉书卫青传作“曹寿”")
alias("卫孺", "卫君孺", yiwen="汉书卫青传作“君孺”")
H = {"卫青": rng(2, 27) + [39, 40], "霍去病": [9, 10] + rng(12, 23) + [36, 39, 40], "卫不疑": [7, 24], "卫登": [7, 24], "卫伉": [7, 24], "霍嬗": [23],
     "卫长君": [2], "卫孺": [2], "卫少儿": [2, 10], "卫媪": [2], "曹时": [2, 26], "李息": [6, 28], "卫山": [20], "李蔡": [7, 27]}
for i in rng(28, 38):
    pass
nh = 0
for nm, v in H.items():
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    nh += add(nm, *[p(i) for i in v], book=book)
daibu("霍仲孺", [s(10, "其父霍仲孺先与少儿通，生去病。")])
SKIP = tuple(H) + ("不疑", "王当", "月氏（亲阳侯）", "韩王成", "鄂邑长公主", "义渠", "邯郸")
na = hx_juan("汉书", J, skip=SKIP)[1]
print("互见", nh, "条；自动互见", na, "条")
