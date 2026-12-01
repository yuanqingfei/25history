"""史记卷14 十二诸侯年表：周、秦二栏补入已立传诸王、诸公互见（元年及纪事之格）；
诸侯世家各栏待各世家立传时引入（生卒可用 stubkit.NB 取格）"""
import re, sys; sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from corpus import juan_paras
from stubkit import L
from addhx import add
T = juan_paras("史记", "14")
NUM = re.compile(r"^[一二三四五六七八九十]+$")


def cells(k):
    for pn, row in enumerate(T, 1):
        c = row.split("｜")
        if pn > 4 and len(c) > k and c[k].strip() and not NUM.match(c[k]):
            yield pn, c[k]


def assign(k, reigns, extra=()):
    """reigns: [(起段, 文件名)]，在下一位起段之前的纪事格都归此人"""
    n = 0
    starts = [s for s, _ in reigns] + [10 ** 6]
    for pn, t in cells(k):
        for i, (s, nm) in enumerate(reigns):
            if s <= pn < starts[i + 1]:
                n += add(nm, L("史记", "14", pn, t))
    for pn, nm in extra:
        n += add(nm, L("史记", "14", pn, T[pn - 1].split("｜")[k]))
    return n


ZHOU = [(5, "宣王（周）"), (65, "幽王（周）"), (76, "平王（周）"), (127, "桓王（周）"), (150, "庄王（周）"), (165, "厘王（周）"), (170, "惠王（周）"),
        (195, "襄王（周）"), (228, "顷王（周）"), (234, "匡王（周）"), (240, "定王（周·瑜）"), (261, "简王（周）"), (275, "灵王（周）"), (302, "景王（周）"), (327, "敬王（周）")]
QIN = [(5, "秦仲"), (25, "庄公（秦）"), (69, "襄公（秦）"), (81, "文公（秦）"), (131, "宁公（秦）"), (143, "出子（宁公子）"), (149, "武公（秦）"), (169, "德公（秦）"),
       (171, "宣公（秦）"), (183, "成公（秦）"), (187, "缪公（秦）"), (226, "康公（秦）"), (238, "共公（秦）"), (243, "桓公（秦）"), (270, "景公（秦）"),
       (310, "哀公（秦）"), (346, "惠公（秦·哀公孙）"), (356, "悼公（秦）")]
n = assign(2, ZHOU, extra=[(5, "周公（共和）"), (5, "召穆公"), (194, "襄王（周）")])
n += assign(6, QIN, extra=[(148, "武公（秦）"), (369, "厉共公")])
print("补互见", n, "条")
