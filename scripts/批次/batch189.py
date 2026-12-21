"""汉书卷48 贾谊传：生平、吊屈原赋、鵩鸟赋、宣室前席与史记屈原贾生列传相复，列互见；
汉书独有之陈政事疏（治安策）、论体貌大臣、谏益梁淮阳、谏王淮南诸子、齐分六国之验补入贾谊正文。无新立传者。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import P, S, part
from addhx import add
from bu import bu
from hxj import hx_juan
from corpus import ROOT

J = "48"
p = lambda i: P("汉书", J, i)
s = lambda i, x, y=None: S("汉书", J, i, x, y)
q = lambda i, a, b: part(J, i, a, b)
rng = lambda a, b: list(range(a, b + 1))

n = bu("贾谊", p(32), after="史记·84·63", head="陈政事疏")
for i in rng(33, 213):
    n += bu("贾谊", p(i), after="史记·84·63")
n += bu("贾谊", p(214), after="史记·84·63")
n += bu("贾谊", p(215), after="史记·84·63", head="谏益梁、淮阳")
for i in rng(216, 231):
    n += bu("贾谊", p(i), after="史记·84·63")
n += bu("贾谊", p(232), after="史记·84·64", head="谏王淮南诸子")
n += bu("贾谊", p(234), after="史记·84·65")
H = {"贾谊": rng(2, 31) + [233, 235, 236], "吴公（河南守）": [2], "贾嘉": [235], "刘恒": [2, 3, 4, 31, 214, 215, 232, 234], "刘揖": [215, 233],
     "周勃": [4, 214], "灌婴": [4], "屈原": [5], "刘武（梁孝王）": [215], "刘参": [215], "刘长": [232], "刘则（齐文王）": [234], "刘向": [236]}
nh = 0
for nm, v in H.items():
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    nh += add(nm, *[p(i) for i in v], book=book)
na = hx_juan("汉书", J, skip=tuple(H) + ("刘盈", "邯郸", "当时（众利侯）", "不疑", "刘立（梁王）", "王置（高平侯）", "白公（赵中大夫）", "胜之（呼留若王）"))[1]
print("补正文", n, "条；互见", nh, "条；自动互见", na, "条")
