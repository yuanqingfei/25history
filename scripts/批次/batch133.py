"""史记补遗：孔子世家颜刻、琴牢；并清理重复编号（田巿、接予、单于阏氏、闳籍孺、少府赵禹并入已立传者）。新立传者暂缓品评（未评）。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from lizhuan import S, P, H, mark_built
from stubkit import W, die, load_ids, built, WEIPING, XJ
from addhx import add

ROSTER = "史记/_孔子世家人物表.tsv"; load_ids(ROSTER)


def M(nm, meta, main, hx=(), 时代="春秋", **kw):
    时代 = meta.pop("时代", 时代)
    W(nm, dict(meta, **WEIPING), main=main, huxian=[x for x in hx if x], 时代=时代, **kw)


M("颜刻", dict(身份="士民", 籍贯="鲁", 备注="孔子将适陈过匡，颜刻为仆，以策指城缺曰“昔吾入此，由彼缺也”；匡人以孔子为阳虎，遂止之",
             消歧="孔子家语作“颜刻，字子骄”，仲尼弟子列传有颜高字子骄，或即一人；原文不明，分列", 检索词=["颜刻"]),
  [S("史记", "47", 23, "将适陈，过匡，颜刻为仆", "孔子状类阳虎")])
M("琴牢", dict(别称=["牢"], 身份="士民", 籍贯="卫", 备注="孔子弟子。孔子曰“我执御矣”，牢曰“子云‘不试，故艺’”", 检索词=["琴牢"]),
  [S("史记", "47", 71, "牢曰：“子云‘不试，故艺’。”")])

mark_built(ROSTER, built)
n = 0
for nm, args in (("闳孺", [S("史记", "97", 19, "迺求见孝惠幸臣闳籍孺")]), ("接子", [S("史记", "46", 41, "宣王喜文学游说之士", "不治而议论。")]),
                 ("冒顿阏氏", [S("史记", "56", 13, "高帝用陈平奇计，使单于阏氏，围以得开。")])):
    n += add(nm, *args)
print("立传", len(built), "人；补互见", n, "条")
