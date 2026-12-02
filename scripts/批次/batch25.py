"""史记卷21 建元已来王子侯者年表：推恩所封诸王子侯，皆刘氏宗室，均在此立传（名后注封国以别同名）"""
import sys; sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
import houzhuan
from houbiao import parse

rows = {r["段"] for r in parse("21")}
cfg = dict(
    juan="21", prefix="SJ021", roster="史记/_建元已来王子侯者年表人物表.tsv",
    时代=lambda y, first: "西汉武帝时" if y >= 87 else "西汉昭宣时",
    FOUNDER={11: "刘敢"}, SURN={}, SUFFIX_ROWS=rows,
)
n, h, _ = houzhuan.run(cfg)
print("立传", n, "人；补互见", h, "条")
