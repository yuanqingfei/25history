"""汉书卷32 张耳陈余传：全卷与史记张耳陈余列传相复，无新立传者。
张耳、陈余各段列互见；张氏后嗣（汉书独有）：张生、张广（国）、张昌、张庆忌补正文，张（赵王）家族续至庆忌。
异名：汉书“陈释”即史记陈泽。合并：百官公卿表“睢陵侯张广国”（HS019-060）即史记侯表张广（SJ018-301），并入张广。
另据侯表订正张欧、张生、张广、张昌备注（原模板误作“继张敖为宣平侯”之类）。"""
import re, sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from lizhuan import S, P
from addhx import add
from bu import bu
from hxj import hx_juan
from fm import alias, setnote
from corpus import ROOT, juan_paras

J = "32"
s = lambda pn, x, y=None: S("汉书", J, pn, x, y)
p = lambda pn: P("汉书", J, pn)
T = juan_paras("汉书", J)

# —— 合并张广国 → 张广
f = ROOT / "人物/汉书/张广国.md"
if f.exists():
    f.unlink()
r = ROOT / "人物/汉书/_百官公卿表人物表.tsv"
t = r.read_text(encoding="utf-8")
t = t.replace("HS019-060\t张广国\t太常张广国\t见于百官公卿表\t已立传\t人物/汉书/张广国.md",
              "SJ018-301\t张广\t太常张广国\t即史记侯表睢陵侯张广（汉书作“广国”）\t已立传\t人物/史记/张广.md")
r.write_text(t, encoding="utf-8")
alias("张广", "张广国", 检索=True, yiwen="汉书作“张广国”")
add("张广", S("汉书", "19下", 109, "睢陵侯张广国为太常。"))

# —— 备注订正（据史记、汉书侯表及汉书本传）
setnote("张欧", "张偃之子，嗣南宫侯，谥哀")
setnote("张生", "张欧之子（据侯表；汉书本传作偃子），嗣南宫侯；武帝时有罪免，国除")
setnote("张广", "张偃之孙，元光三年绍封睢陵侯（汉书作“张广国”），为太常")
setnote("张昌", "张广国之子，嗣睢陵侯；太初中为太常，坐乏祠（本传作“不敬”）免，国除")
for nm, als in (("张欧", "南宫侯, 南宫哀侯"), ("张生", "南宫侯"), ("张广", "睢陵侯, 张广国"), ("张昌", "睢陵侯")):
    fp = ROOT / f"人物/史记/{nm}.md"
    fp.write_text(re.sub(r"^别称: \[.*\]$", f"别称: [{als}]", fp.read_text(encoding="utf-8"), count=1, flags=re.M), encoding="utf-8")
alias("陈泽", "陈释", yiwen="汉书张耳传作“陈释”")

# —— 张氏后嗣：汉书独有，补正文
n_bu = 0
n_bu += bu("张生", s(25, "薨，子生嗣。武帝时，生有罪免，国除。"))
n_bu += bu("张广", s(25, "元光中，复封偃孙广国为睢陵侯。"))
n_bu += bu("张昌", s(25, "薨，子昌嗣。太初中，昌坐不敬免，国除。"))
n_bu += bu("张庆忌", s(25, "孝平元始二年，继绝世，封敖玄孙庆忌为宣平侯，食千户。"), book="汉书")

# —— 互见
n_hx = add("张耳", *[p(i) for i in range(2, 27) if "耳" in T[i - 1]])
n_hx += add("陈余", *[p(i) for i in range(2, 27) if "余" in T[i - 1]])
SKIP = ("张耳", "陈余", "刘彻", "刘盈", "刘衎", "邯郸", "蒯通")
n_auto = hx_juan("汉书", J, skip=SKIP)[1]
MAN = {
    "刘邦": [4, 16, 18, 19, 20, 21, 22, 23, 24], "张敖": [9, 19, 20, 22, 23, 24, 25], "张偃": [25], "张寿": [25], "张侈": [25],
    "鲁元": [25], "吕后": [25], "刘肥": [25], "陈泽": [12, 13], "赵养卒": [10], "范阳令（秦）": [7], "甘公（汉初）": [16],
    "田叔": [24], "韩信": [18], "陈涉": [7, 8, 9], "项籍": [16],
}
n_man = sum(add(nm, *[p(i) for i in v]) for nm, v in MAN.items())

# —— 张（赵王）家族：只重写此一家
src = (ROOT / "scripts/批次/fam_more.py").read_text(encoding="utf-8")
exec(src.split("# ———— 燕 ————")[0] + "# ———— 张（赵王） ————" + src.split("# ———— 张（赵王） ————")[1].split("# ———— 卢（丰） ————")[0])
print("补正文", n_bu, "条；张耳、陈余互见", n_hx, "条；自动互见", n_auto, "条；手补", n_man, "条")
