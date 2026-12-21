"""汉书卷49 爰盎鼌错传：爰盎全传及鼌错生平与史记袁盎晁错列传相复，列互见；
汉书独有之鼌错言兵事疏、守边备塞疏、贤良对策及言削诸侯补入晁错正文。无新立传者。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import P, S, part
from addhx import add
from bu import bu
from hxj import hx_juan
from fm import setfield
from corpus import ROOT

J = "49"
p = lambda i: P("汉书", J, i)
s = lambda i, x, y=None: S("汉书", J, i, x, y)
rng = lambda a, b: list(range(a, b + 1))
A = "史记·101·18"
HEAD = {19: "言兵事疏", 50: "守边备塞疏", 89: "贤良对策"}
n = 0
for i in rng(19, 155):
    n += bu("晁错", p(i), after=A, head=HEAD.get(i, ""))
H = {"袁盎": rng(3, 17) + [158, 162], "晁错": [18] + rng(156, 160) + [162], "袁种": [8, 11], "赵同（宦者）": [8], "慎夫人": [10], "申屠嘉": [12, 156],
     "刘濞": [11, 13, 14, 158], "窦婴": [13, 157, 158], "剧孟": [15], "伏生": [18], "鼌错父": [157], "陶青": [159], "陈嘉": [159], "张欧（御史大夫）": [159],
     "邓公": [160, 161], "邓章": [161], "刘恒": rng(4, 12) + [18, 155], "刘启": [13, 15, 16, 156, 157, 158, 159, 160], "周勃": [4, 5]}
nh = 0
for nm, v in H.items():
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    nh += add(nm, *[p(i) for i in v], book=book)
na = hx_juan("汉书", J, skip=tuple(H) + ("刘盈", "邯郸", "庄青翟", "胜之（呼留若王）", "不降", "义渠", "陈涉", "军正（汉）", "军正（楚）", "出于", "王朝", "王生（黄老处士）", "侯辅（明统侯）", "杜忠"))[1]
setfield("陶青", "异文", "汉书爰盎鼌错传劾奏鼌错之丞相作“青翟”，史记作“青”", after="校对状态")
print("补正文", n, "条；互见", nh, "条；自动互见", na, "条")
