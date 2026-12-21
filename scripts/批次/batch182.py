"""汉书卷41 樊郦滕灌傅靳周传：与史记樊郦滕灌列传、傅靳蒯成列传相复，无新立传者，列互见。
后嗣汉书独有者补正文：郦终根（坐巫蛊诛）、夏侯颇（孙公主，子孙更为孙氏）。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import P, S, part
from addhx import add
from bu import bu
from hxj import hx_juan
from corpus import ROOT

J = "41"
p = lambda i: P("汉书", J, i)
s = lambda i, x, y=None: S("汉书", J, i, x, y)
q = lambda i, a, b: part(J, i, a, b)
rng = lambda a, b: list(range(a, b + 1))

n_bu = bu("郦终根", s(15, "传至玄孙终根，武帝时为太常，坐巫蛊诛，国除。"))
n_bu += bu("夏侯颇", p(22))
from fm import alias
alias("周中居", "周仲居", 检索=True, yiwen="汉书作“仲居”")
add("周中居", S("汉书", "19下", 108, "郸侯周仲居为太常"), S("汉书", "16", 108, "中二年，矦仲居嗣"))
H = {"樊哙": rng(2, 10) + [37, 46], "郦商": rng(11, 15) + [46], "郦寄": [14, 15, 46], "夏侯婴": rng(16, 22) + [46], "灌婴": rng(23, 34) + [46],
     "傅宽": rng(35, 37), "靳歙": rng(38, 42), "靳亭": [42], "周緤": rng(43, 45), "周应（蒯成侯）": [45], "周中居": [45],
     "樊伉": [10], "樊市人": [10], "樊它广": [10], "樊章": [10], "吕媭": [10], "郦坚": [15], "郦终根": [15], "夏侯颇": [21, 22], "灌彊": [34], "灌贤": [34],
     "刘邦": [2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 23, 24, 25, 27, 29, 32, 35, 38, 43, 44]}
n_hx = 0
for nm, v in H.items():
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    n_hx += add(nm, *[p(i) for i in v], book=book)
SKIP = tuple(H) + ("刘盈", "刘启", "刘彻", "刘恒", "刘衎", "邯郸", "梁相", "王信")
n_auto = hx_juan("汉书", J, skip=SKIP)[1]
print("补正文", n_bu, "条；互见", n_hx, "条；自动互见", n_auto, "条")
