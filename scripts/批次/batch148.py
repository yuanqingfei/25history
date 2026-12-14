"""汉书卷15上 王子侯表上（高祖至孝武）：史记惠景间侯者年表、建元已来王子侯者年表已立传者，按属、号、名、封年对齐（史汉名号多异文），补表格互见；
其余首封与嗣侯（多为昭宣以后之嗣侯）在此立传。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from hb15 import final
from houhs import run

ps, res, how = final("15上")
REMAP = {"刘勃": "刘勃（济北贞王）", "刘赐": "刘赐（衡山王）"}
res = [REMAP.get(r, r) for r in res]
NAME = {}
NOTE = {}
for i, d in enumerate(ps):
    if d["名"] == "傅光":
        NAME[i] = "傅光（魏其侯）"
        NOTE[i] = "表作“原侯傅光嗣”，王子侯之嗣而称傅，未详"
n, h, k = run("15上", ps, res, "汉书/_王子侯表上人物表.tsv", "HS015", NAME=NAME, NOTE=NOTE)
print("立传", n, "人；补互见", h, "条；末号", k)
