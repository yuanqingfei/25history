"""汉书卷17 景武昭宣元成功臣表：史记惠景间侯者年表、建元以来侯者年表（含褚先生补）已立传者补表格互见；
汉书列传有本传者（金日磾、杜延年、傅介子、常惠、郑吉、甘延寿、杨恽、金安上、先贤掸、范明友及金赏、金常、金钦、杜缓、杜业）只编号，表格单元格登记于 docs/待补互见.tsv，立传时并入；
其余首封、嗣侯在此立传。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from hb17 import final
from houhs import run

ps, res, DEFER = final()
res = [{"刘福": "刘福（海常侯）"}.get(r, r) for r in res]
NOTE = {}
for i, d in enumerate(ps):
    if d["姓"] + d["名"] == "任岑":
        NOTE[i] = "平帝纪有执金吾任岑，或即其人，未敢定"
    if d["姓"] + d["名"] == "赵䜣":
        NOTE[i] = "与成阳侯赵䜣（赵临之子）同名异人"
n, h, k = run("17", ps, res, "汉书/_景武昭宣元成功臣表人物表.tsv", "HS017", 身份="臣属", NOTE=NOTE, DEFER=DEFER)
print("立传", n, "人；补互见（含待补）", h, "条；末号", k)
