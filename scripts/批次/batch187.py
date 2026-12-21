"""汉书卷46 万石卫直周张传：与史记万石张叔列传相复，无新立传者，列互见；石庆补武帝报书及反室事（汉书独有）。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import P
from addhx import add
from bu import bu
from hxj import hx_juan
from corpus import ROOT

J = "46"
p = lambda i: P("汉书", J, i)
rng = lambda a, b: list(range(a, b + 1))
n_bu = bu("石庆", p(13), after="史记·103·13") + bu("石庆", p(14), after="史记·103·13")
H = {"石奋": rng(2, 8) + [28], "石建": [3, 5, 6, 8, 9, 28], "石甲": [3], "石乙": [3], "石庆": [3, 7, 10, 11, 12, 15], "石德": [15],
     "卫绾": rng(16, 20) + [28], "直不疑": rng(21, 23) + [28], "周仁": [24, 25, 28], "张欧（御史大夫）": [26, 27, 28]}
n_hx = sum(add(nm, *[p(i) for i in v]) for nm, v in H.items())
n_auto = hx_juan("汉书", J, skip=tuple(H) + ("不疑", "郎中令（济北）", "梁太仆（彭越时）", "贤者（魏子所与粟）", "孤竹中子", "刘盈", "王绾"))[1]
print("补正文", n_bu, "条；互见", n_hx, "条；自动互见", n_auto, "条")
