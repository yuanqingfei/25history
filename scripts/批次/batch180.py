"""汉书卷39 萧何曹参传：与史记萧相国世家、曹相国世家相复，无新立传者，列互见。
萧何补“谏王汉中”一段（汉书独有）；萧、曹后嗣据本传补正文（萧同、萧获、萧喜、曹本始、曹宏）。鄂千秋即史记谔千秋。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import P, S, part
from addhx import add
from bu import bu
from hxj import hx_juan
from houhs import daibu
from fm import alias
from corpus import ROOT

J = "39"
p = lambda i: P("汉书", J, i)
s = lambda i, x, y=None: S("汉书", J, i, x, y)
q = lambda i, a, b: part(J, i, a, b)

n_bu = bu("萧何", p(4), after="史记·53·5")
n_bu += bu("萧同", s(14, "高后乃封何夫人同为酂侯"))
n_bu += bu("萧获（酂侯）", s(14, "传子至孙获，坐使奴杀人减死论。"), book="史记" if (ROOT / "人物/史记/萧获（酂侯）.md").exists() else "汉书")
n_bu += bu("萧喜（酂侯）", q(14, "成帝时，复封何玄孙之子", "王莽败乃绝。"), book="史记" if (ROOT / "人物/史记/萧喜（酂侯）.md").exists() else "汉书")
n_bu += bu("曹本始（平阳侯）", q(29, "至哀帝时，乃封参玄孙之孙本始为平阳侯", "王莽时薨。"), book="汉书")
n_bu += bu("曹宏（平阳侯）", q(29, "子宏嗣，建武中先降河北", "封平阳侯。"), book="汉书")
alias("谔千秋", "鄂千秋", yiwen="汉书萧何传作“鄂千秋”")

H = {"萧何": list(range(2, 15)) + [30], "曹参": list(range(15, 31)), "谔千秋": [8], "萧禄": [14], "萧同": [14], "萧延": [14], "萧遗": [14],
     "萧则": [14], "萧嘉": [14], "萧胜": [14], "萧庆": [14], "萧寿成": [14], "萧建世": [14], "萧获（酂侯）": [14], "萧喜（酂侯）": [14],
     "曹窋": [26, 27, 29], "曹襄": [29], "曹宗": [29], "曹本始（平阳侯）": [29], "曹宏（平阳侯）": [29], "刘邦": [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 15, 16, 17, 18, 19],
     "周勃": [4], "韩信": [4, 18, 19, 30], "召平（东陵侯）": [9], "客（说萧何自污）": [10], "王卫尉": [11], "从吏（曹参）": [25]}
n_hx = 0
for nm, v in H.items():
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    n_hx += add(nm, *[p(i) for i in v], book=book)
daibu("王莽", [s(14, "传子至曾孙，王莽败乃绝。"), s(29, "王莽时薨。")])
SKIP = tuple(H) + ("刘盈", "刘恒", "刘启", "刘询", "刘骜", "刘彻", "邯郸", "王莽（右将军）", "孙襄（临蔡侯）", "当时（众利侯）", "李斯")
n_auto = hx_juan("汉书", J, skip=SKIP)[1]
print("补正文", n_bu, "条；互见", n_hx, "条；自动互见", n_auto, "条")
