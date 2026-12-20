"""汉书卷35 荆燕吴传：刘贾、刘泽、刘濞诸段与史记荆燕世家、吴王濞列传相复，列互见。
新立刘归生（营陵侯，哀帝时以刘泽玄孙之孙绍封，更始中为兵所杀）。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import Zhi, P, S, part
from addhx import add
from hxj import hx_juan
from corpus import ROOT, juan_paras

J = "35"
z = Zhi(35, "荆燕吴传")
p = lambda i: P("汉书", J, i)
s = lambda i, x, y=None: S("汉书", J, i, x, y)
q = lambda i, a, b: part(J, i, a, b)
T = juan_paras("汉书", J)

z.person(1, "刘归生", "无终公士归生", "燕敬王刘泽玄孙之孙，无终公士。哀帝时继绝世，封营陵侯；更始中为兵所杀",
         [q(8, "哀帝时继绝世", "更始中为兵所杀。")], ["无终公士归生"], era="西汉哀平时", role="宗室",
         生卒={"生": None, "卒": {"公元": "23—25年？", "原文纪年": "更始中", "推算": "更始帝在位为公元23—25年", "依据": [s(8, "更始中为兵所杀。")]}})
z.run()

rng = lambda a, b: list(range(a, b + 1))
MAIN = {"刘贾": rng(1, 4) + [28], "刘泽": rng(5, 8) + [28], "刘濞": rng(9, 28)}
n_hx = sum(add(nm, *[p(i) for i in v]) for nm, v in MAIN.items())
SKIP = tuple(MAIN) + ("灌夫", "王喜（韩王信将）", "刘长", "刘欣", "梁相", "刘盈")
n_auto = hx_juan("汉书", J, skip=SKIP)[1]
MAN = {"刘邦": [1, 2, 3, 4, 5, 9, 10], "刘启": [11, 12, 13, 16, 18, 19, 21, 23, 24, 25, 26], "田生": [6], "张泽": [6], "灌婴": [7],
       "刘嘉（燕康王）": [8], "刘定国（燕王）": [8], "刘仲": [9], "晁错": [12, 13, 15, 17, 19, 26, 28], "袁盎": [19], "刘通": [19],
       "刘卬": [13, 14, 15, 17, 26], "刘志": [15], "郦寄": [26], "吴太子（文帝时）": [11]}
n_man = sum(add(nm, *[p(i) for i in v]) for nm, v in MAN.items())
src = (ROOT / "scripts/批次/fam_more.py").read_text(encoding="utf-8")
exec(src.split("# ———— 燕 ————")[0] + "# ———— 燕（刘泽） ————\n" + src.split("# ———— 燕（刘泽） ————\n")[1].split("\n# ————")[0])
print("传主互见", n_hx, "条；自动互见", n_auto, "条；手补", n_man, "条")
