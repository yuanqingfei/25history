"""史记卷17 汉兴以来诸侯王年表：诸王多为宗室，待各世家立传；此处只补已立传者互见（逐格指定）"""
import sys; sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from corpus import juan_paras
from stubkit import L
from addhx import add
T = juan_paras("史记", "17")
PICK = [(12, "吴芮", "吴芮"), (18, "初王恢", "刘恢"), (18, "初王友", "刘友"), (19, "灵王建", "刘建"), (27, "吕王台", "吕台"), (27, "张偃", "张偃"),
        (27, "怀王强", "刘彊"), (28, "襄城侯", "刘弘"), (28, "吕嘉", "吕嘉"), (30, "故轵侯", "刘朝"), (32, "吕产", "吕产"), (32, "壶关侯", "刘武（孝惠子）"),
        (33, "吕产", "吕产"), (33, "王太元年", "刘太"), (34, "吕通", "吕通"), (34, "吕禄", "吕禄"), (35, "为文帝", "刘恒"), (61, "孝武帝", "刘彻")]
n = 0
for pn, key, nm in PICK:
    hit = [v for v in T[pn - 1].split("｜") if key in v]
    assert hit, (pn, key)
    for v in hit:
        n += add(nm, L("史记", "17", pn, v))
print("补互见", n, "条")
