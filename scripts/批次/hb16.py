import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
import hbgong
from hanbiao import parse_hou
hbgong.HEIR_FORCE.update({(60, "谈"): "吕谭", (149, "复"): "留服", (230, "扶"): "利秩"})
FORCE = {60: ("18", "新阳"), 67: ("18", "武强"), 75: ("18", "曲城"), 84: ("18", "平"), 94: ("18", "高苑"), 97: ("18", "绛阳"), 107: ("18", "蒯成"),
         109: ("18", "安平"), 114: ("18", "厌次"), 142: ("18", "槁"), 147: ("18", "清"), 161: ("18", "繁"), 200: ("18", "中牟"), 207: ("18", "高陵"),
         212: ("18", "壮"), 220: ("18", "甘泉"), 221: ("18", "张"), 230: ("19", "轪"), 244: ("19", "乐平")}


def final():
    ps = parse_hou("16", gong=True)
    out, M, A = hbgong.align(ps, ("batch22", "batch23"), FORCE=FORCE)
    return ps, [out.get(i) for i in range(len(ps))]


PIDX = {(35, "建世"): "萧建世", (37, "喜"): "萧喜（酂侯）", (40, "共"): "周共", (43, "章"): "樊章", (50, "左车"): "周左车",
        (107, "昌"): "周昌（蒯成侯子）", (170, "庆忌"): "张庆忌", (171, "侈"): "张侈", (262, "说"): "韩说", (261, "𫍢"): "韩说",
        (263, "曾"): "韩曾", (23, "融"): "陈蟜"}


def final2():
    ps, res = final()
    for i, d in enumerate(ps):
        k = (d["段"], d["名"])
        if k in PIDX and not d.get("复家"):
            res[i] = PIDX[k]
    return ps, res
