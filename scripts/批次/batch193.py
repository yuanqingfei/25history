"""汉书卷52 窦田灌韩传：与史记魏其武安侯列传、韩长孺列传相复，无新立传者，列互见；
王恢、韩安国马邑之议往复辩难（汉书独有）补入二人正文。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import P
from addhx import add
from bu import bu
from hxj import hx_juan
from corpus import ROOT

J = "52"
p = lambda i: P("汉书", J, i)
rng = lambda a, b: list(range(a, b + 1))
n = 0
for nm in ("韩安国", "王恢（大行）"):
    for i in rng(38, 44):
        n += bu(nm, p(i), after="史记·108·8", head="马邑之议" if i == 38 else "")
H = {"窦婴": rng(2, 13) + rng(19, 28) + [52], "田蚡": rng(7, 13) + rng(20, 29) + [35, 52], "灌夫": rng(13, 28) + [52], "灌孟": [14], "韩安国": rng(26, 37) + rng(45, 51) + [52],
     "王恢（大行）": [36, 37, 45, 46, 47], "聂翁壹": [37, 45], "壶遂": [51], "田甲（狱吏）": [32], "籍福": [9, 21], "魏其子（杀人者）": [21], "田胜": [8],
     "赵绾": [10], "王臧": [10], "窦皇后": [3, 4, 6, 10, 13], "王皇后": [7, 11, 23, 25, 27, 28], "刘启": [2, 3, 4, 5, 6, 27], "刘彻": rng(8, 12) + rng(22, 29) + rng(35, 51),
     "刘武（梁孝王）": [3, 30, 31, 33, 34], "刘安": [29], "李广": [46], "卫青": [49, 50], "汲黯": [25], "郑当时": [25], "卫绾": [9], "刘嫖": [31]}
nh = 0
for nm, v in H.items():
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    if not (ROOT / f"人物/{book}/{nm}.md").exists():
        print("无此人", nm); continue
    nh += add(nm, *[p(i) for i in v], book=book)
na = hx_juan("汉书", J, skip=tuple(H) + ("当时（众利侯）", "子上", "舍人（齐相曹参）", "郭舍人", "燕王哙", "景王（周）", "李信（秦将）", "狱吏（绛侯）", "大行（景帝时）", "出于", "月氏（亲阳侯）", "王朝", "王绾", "王临（平昌侯）", "鄂邑长公主"))[1]
print("补正文", n, "条；互见", nh, "条；自动互见", na, "条")
