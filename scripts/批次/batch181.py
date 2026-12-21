"""汉书卷40 张陈王周传：张良、陈平、王陵、周勃、周亚夫诸段与史记相复，列互见。
新立赵涉（说周亚夫走蓝田出武关）、周恭（平帝时绍封绛侯）；周亚夫补赵涉一段（汉书独有）。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import Zhi, P, S, part
from addhx import add
from bu import bu
from hxj import hx_juan
from corpus import ROOT

J = "40"
z = Zhi(40, "张陈王周传")
p = lambda i: P("汉书", J, i)
s = lambda i, x, y=None: S("汉书", J, i, x, y)
q = lambda i, a, b: part(J, i, a, b)

z.person(1, "赵涉", "赵涉", "吴楚反，周亚夫发兵至霸上，赵涉遮说之，劝走蓝田、出武关、抵雒阳，以避吴伏兵；亚夫从之，果得吴伏兵，请涉为护军",
         [p(74)], ["赵涉遮说"], era="西汉文景时", role="士民")
z.person(2, "周恭", "勃玄孙之子恭", "周勃玄孙之子。平帝元始二年继绝世，封为绛侯，千户", [s(82, "至平帝元始二年，继绝世，复封勃玄孙之子恭为绛侯，千户。")],
         ["勃玄孙之子恭"], era="西汉哀平时", role="臣属")
z.run()

n_bu = bu("周亚夫", p(74), after="史记·57·16")
rng = lambda a, b: list(range(a, b + 1))
H = {"张良": rng(2, 29) + [83], "陈平": rng(30, 56) + [67, 83], "王陵（汉）": [48, 49, 50, 55, 83], "周勃": rng(57, 69) + [81, 82, 83],
     "周亚夫": rng(69, 82), "审食其": [50, 51, 52, 55], "审平": [55], "陈何": [55], "张不疑": [29], "周胜之": [68, 69], "周建德": [81], "周坚": [81],
     "刘邦": [6, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 34, 35, 36, 37, 39, 40, 41, 42, 43], "张泽": [66], "刘兴居": [66], "刘章": [64, 66]}
n_hx = 0
for nm, v in H.items():
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    n_hx += add(nm, *[p(i) for i in v], book=book)
SKIP = tuple(H) + ("王能", "胜之（呼留若王）", "王周", "不疑", "刘盈", "刘启", "刘恒")
n_auto = hx_juan("汉书", J, skip=SKIP)[1]
print("补正文", n_bu, "条；互见", n_hx, "条；自动互见", n_auto, "条")

src = (ROOT / "scripts/批次/fam_more.py").read_text(encoding="utf-8")
exec(src.split("# ———— 燕 ————")[0] + "# ———— 周（绛侯） ————\n" + src.split("# ———— 周（绛侯） ————\n")[1].split("\n# ————")[0])
