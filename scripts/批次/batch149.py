"""汉书卷15下 王子侯表下（孝昭至孝平）：多为史记以后之王子侯，均在此立传；阳武侯即宣帝刘询、郚乡侯闵即鲁王刘闵，补互见。
编号接卷15上（HS015-233 起）。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from hanbiao import parse_hou
from houhs import run

ps = parse_hou("15下")
res = [None] * len(ps)
for i, d in enumerate(ps):
    if d["段"] == 17 and d["世"] == 1:
        res[i] = "刘询"
    if d["段"] == 163 and d["名"] == "闵":
        res[i] = "刘闵（鲁王）"
n, h, k = run("15下", ps, res, "汉书/_王子侯表下人物表.tsv", "HS015", start=232, other_rosters=("汉书/_王子侯表上人物表.tsv",))
print("立传", n, "人；补互见", h, "条；末号", k)
