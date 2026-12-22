"""汉书卷56 董仲舒传：生平与史记儒林列传相复，列互见；汉书独有之天人三策及论著、刘向父子评论补入董仲舒正文。无新立传者。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import P, S, part
from addhx import add
from bu import bu
from hxj import hx_juan
from corpus import ROOT

J = "56"
p = lambda i: P("汉书", J, i)
rng = lambda a, b: list(range(a, b + 1))
HEAD = {3: "天人三策", 75: "第二策", 127: "第三策"}
n = 0
for i in rng(3, 200):
    n += bu("董仲舒", p(i), after="史记·121·6", head=HEAD.get(i, ""))
for i in (204, 205):
    n += bu("董仲舒", p(i), after="史记·121·24")
H = {"董仲舒": [2, 201, 202, 203, 206], "刘彻": [3, 75, 127, 201, 204], "刘非（江都易王）": [201], "刘端（胶西于王）": [203], "公孙弘": [203], "张汤": [204],
     "窦婴": [204], "田蚡": [204], "刘向": [206], "刘歆": [206]}
nh = 0
for nm, v in H.items():
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    nh += add(nm, *[p(i) for i in v], book=book)
na = hx_juan("汉书", J, skip=tuple(H) + ("邯郸", "王当", "出于", "鄂邑长公主", "王行", "王莫（阳平侯）"))[1]
print("补正文", n, "条；互见", nh, "条；自动互见", na, "条")
