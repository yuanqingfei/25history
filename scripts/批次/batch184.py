"""汉书卷43 郦陆朱刘叔孙传：与史记郦生陆贾列传、刘敬叔孙通列传相复，无新立传者，全卷列互见。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import P
from addhx import add
from hxj import hx_juan
from corpus import ROOT

J = "43"
p = lambda i: P("汉书", J, i)
rng = lambda a, b: list(range(a, b + 1))
H = {"郦食其": rng(2, 9) + [41], "郦疥": [9], "郦商": [5, 9], "陆贾": rng(10, 16) + [18, 20, 41], "朱建": rng(17, 21) + [41], "刘敬": rng(22, 28) + [41],
     "虞将军": [22], "叔孙通": rng(29, 41), "鲁两生": [34], "尉佗": [11, 12, 16], "鲁元": [27],
     "刘邦": [3, 4, 6, 7, 9, 10, 11, 12, 13, 17, 22, 23, 24, 25, 26, 27, 28, 30, 31, 33, 35, 36, 37, 38], "吕后": [14, 15, 18, 19, 20, 27, 38]}
n_hx = 0
for nm, v in H.items():
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    if not (ROOT / f"人物/{book}/{nm}.md").exists():
        print("无此人", nm); continue
    n_hx += add(nm, *[p(i) for i in v], book=book)
n_auto = hx_juan("汉书", J, skip=tuple(H) + ("刘盈", "刘启", "刘恒", "颛顼", "黄帝", "孤竹中子", "王喜（韩王信将）", "鄂邑长公主"))[1]
print("互见", n_hx, "条；自动互见", n_auto, "条")
