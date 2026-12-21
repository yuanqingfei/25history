"""汉书卷50 张冯汲郑传：与史记张释之冯唐列传、汲郑列传相复，无新立传者，全卷列互见。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import P
from addhx import add
from hxj import hx_juan
from corpus import ROOT

J = "50"
p = lambda i: P("汉书", J, i)
rng = lambda a, b: list(range(a, b + 1))
H = {"张释之": rng(2, 11) + [38], "冯唐": rng(12, 14) + [38], "汲黯": rng(15, 30) + [36, 38], "郑当时": rng(31, 37) + [38],
     "王生（黄老处士）": [9, 10], "张挚": [11], "冯遂": [14], "魏尚": [13], "虎圈啬夫": [3], "上林尉": [3], "汲仁": [30], "汲偃": [30], "郑君": [31],
     "翟公": [37], "刘弃": [18], "田蚡": [19, 33], "卫青": [21, 24], "公孙弘": [21, 25, 27], "张汤": [22, 27, 29], "刘恒": rng(2, 9) + [12, 13],
     "刘彻": rng(14, 30) + [33, 35]}
nh = 0
for nm, v in H.items():
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    if not (ROOT / f"人物/{book}/{nm}.md").exists():
        print("无此人", nm); continue
    nh += add(nm, *[p(i) for i in v], book=book)
na = hx_juan("汉书", J, skip=tuple(H) + ("邯郸", "当时（众利侯）", "王中黄", "王当", "王恬开", "王触龙", "梁相", "王迁（平丘侯）", "舍人（齐相曹参）", "郭舍人", "家人子（和亲冒顿者）", "李息（给事黄门侍郎）", "谒者（燕王定国）", "公孙无知", "子公", "武臣", "刘弃", "任宏", "车令"))[1]
from fm import alias
alias("刘弃", "刘弃疾", yiwen="汉书张冯汲郑传作“宗正刘弃疾”")
from houhs import daibu
daibu("严助", [P("汉书", J, 20)])
print("互见", nh, "条；自动互见", na, "条")
