"""汉书卷44 淮南衡山济北王传：淮南厉王、淮南王安、衡山王赐诸段与史记淮南衡山列传相复，列互见。
汉书独有：薄昭予厉王书（补入薄昭正文）；济北贞王一支：刘胡（济北成王，汉书作“式王”）沿用旧号立传，
刘宽（济北王）补本传所载自刭事，新立式王后光、姬孝儿、大鸿胪利。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import Zhi, P, S, part
from stubkit import W, WEIPING, built, load_ids
from lizhuan import mark_built
from addhx import add
from bu import bu
from hxj import hx_juan
from corpus import ROOT

J = "44"
z = Zhi(44, "淮南衡山济北王传")
p = lambda i: P("汉书", J, i)
s = lambda i, x, y=None: S("汉书", J, i, x, y)
q = lambda i, a, b: part(J, i, a, b)
rng = lambda a, b: list(range(a, b + 1))

z.person(1, "光（济北式王后）", "父式王后光", "济北式王刘胡之后。济北王宽与之奸，坐誖人伦", [s(52, "宽坐与父式王后光、姬孝儿奸")], ["式王后光"], era="西汉武帝时", role="后妃")
z.person(2, "孝儿（济北式王姬）", "姬孝儿", "济北式王刘胡之姬。济北王宽与之奸，坐誖人伦", [s(52, "宽坐与父式王后光、姬孝儿奸")], ["姬孝儿"], era="西汉武帝时", role="后妃")
z.person(3, "利（大鸿胪）", "大鸿胪利", "武帝时大鸿胪。济北王宽有罪，奉诏召王，王以刃自刭", [s(52, "上遣大鸿胪利召王，王以刃自刭死。")], ["大鸿胪利"], era="西汉武帝时")
z.defer("刘胡（济北成王）", "子式王胡", s(52, "子式王胡嗣"))
z.wait = []
z.run()
load_ids(z.roster)
W("刘胡（济北成王）", dict(别称=["济北式王", "济北成王", "式王胡"], 身份="国王", 备注="济北贞王刘勃之子。嗣为济北王，五十四年薨",
    异文="汉书淮南衡山济北王传、王子侯表作“式王”，史记、汉书诸侯王表作“成王”", 检索词=["济北式王", "济北成王"], **WEIPING),
  main=[s(52, "子式王胡嗣，五十四年薨。")], 时代="西汉武帝时", first="汉书")
mark_built(z.roster, {k: v.replace("\\", "/") for k, v in built.items()})

from fm import alias
alias("靁被", "雷被", yiwen="汉书作“雷被”")
n_bu = bu("薄昭", q(4, "时帝舅薄昭为将军", "上令昭予厉王书谏数之，曰："), after="史记·10·10")
for i in rng(5, 29):
    n_bu += bu("薄昭", p(i), after="史记·10·10")
n_bu += bu("刘宽（济北王）", q(52, "子宽嗣。", "属泰山郡。"), book="汉书")

H = {"刘长": rng(2, 36) + [53], "刘安": rng(34, 46) + [51, 53], "刘赐（衡山王）": [34, 36, 37] + rng(46, 51) + [53], "刘勃（济北贞王）": [34, 36, 37, 52],
     "刘良": [34], "刘迁（淮南太子）": rng(40, 45), "刘陵": [40], "靁被": [41], "刘孝（衡山）": [47, 49, 50, 51], "刘无采": [47, 49], "卫庆": [48],
     "刘宽（济北王）": [52], "刘恒": [3, 4, 5, 27, 31, 32, 33, 34, 35, 36], "袁盎": [33]}
n_hx = 0
for nm, v in H.items():
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    if not (ROOT / f"人物/{book}/{nm}.md").exists():
        print("无此人", nm); continue
    n_hx += add(nm, *[p(i) for i in v], book=book)
SKIP = tuple(H) + ("王朝", "王喜（韩王信将）", "王行", "王强（宜春侯）", "刘盈", "刘启")
n_auto = hx_juan("汉书", J, skip=SKIP)[1]
print("补正文", n_bu, "条；互见", n_hx, "条；自动互见", n_auto, "条")

src = (ROOT / "scripts/批次/fam_more.py").read_text(encoding="utf-8")
exec(src.split("# ———— 燕 ————")[0] + "# ———— 刘（淮南厉王） ————\n" + src.split("# ———— 刘（淮南厉王） ————\n")[1].split("\n# ————")[0])
