"""汉书卷16 高惠高后文功臣表：史记高祖功臣侯者年表、惠景间侯者年表已立传者，按号、姓名、封年对齐（史汉异文颇多，如清/空、旅/卢、鄂/谔、工师/沛），补表格互见；
其余嗣侯（多为太初以后者）、绍封者与元康四年“诏复家”之功臣后裔在此立传。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from hb16 import final2
from houhs import run
from lizhuan import S
from addhx import add

ps, res = final2()
res = [{"徐偃": "徐偃（松兹侯）", "王翳": "王翳（杜衍侯）"}.get(r, r) for r in res]
NOTE = {}
for i, d in enumerate(ps):
    if d["段"] == 107 and d["名"] == "昌":
        pass
    if d["段"] == 78 and d["名"] == "昭":
        NOTE[i] = "史记高祖功臣侯者年表芒侯栏无此人"
n, h, k = run("16", ps, res, "汉书/_高惠高后文功臣表人物表.tsv", "HS016", 身份="臣属")
# 表中未以“侯某嗣”书者
h += add("利彭祖", S("汉书", "16", 230, "孝文十六年，彭祖嗣"), book="史记")
h += add("萧同", S("汉书", "16", 30, "封何夫人禄母同为"), book="史记")
print("立传", n, "人；补互见", h, "条；末号", k)
