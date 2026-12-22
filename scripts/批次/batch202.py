"""汉书卷61 张骞李广利传：与史记大宛列传相复，列互见；汉书独有：张骞述乌孙昆莫故事（补昆莫、难兜靡）、伐宛封赏诏及李广利降匈奴死（补李广利）；
新立布就翎侯、中郎将江、雁门守攘、中郎将朝。张猛本传在萧望之传（卷78）。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import Zhi, P, S, part
from addhx import add
from bu import bu
from hxj import hx_juan
from houhs import daibu
from corpus import ROOT

J = "61"
z = Zhi(61, "张骞李广利传")
p = lambda i: P("汉书", J, i)
s = lambda i, x, y=None: S("汉书", J, i, x, y)
q = lambda i, a, b: part(J, i, a, b)
rng = lambda a, b: list(range(a, b + 1))
WD = "西汉武帝时"
NEW = [
    ("布就翎侯", "傅父布就翎侯", "乌孙昆莫之傅父。大月氏攻杀难兜靡，昆莫新生，布就翎侯抱亡置草中，见狼乳之、乌衔肉翔其旁，以为神，持归匈奴",
     [s(9, "子昆莫新生，傅父布就翎侯抱亡置草中，为求食，还，见狼乳之，又乌衔肉翔其旁，以为神，遂持归匈奴，单于爱养之。")], ["布就翎侯"], "西汉初", None),
    ("江（中郎将）", "中郎将江", "汉中郎将。使西域，为匈奴与诸国所遮杀", [q(22, "天子为万里而伐", "隔东西道。")], ["中郎将江"], WD, None),
    ("攘（雁门守）", "故雁门守攘", "故雁门太守。使西域，为匈奴与诸国所遮杀", [q(22, "天子为万里而伐", "隔东西道。")], ["故雁门守攘"], WD, None),
    ("朝（中郎将）", "中郎将朝", "汉中郎将。使西域，与期门车令及身毒国使为危须以西及大宛合约所杀", [q(22, "天子为万里而伐", "隔东西道。")], ["中郎将朝"], WD, None),
]
for i, (nm, t, note, main, terms, era, role) in enumerate(NEW, 1):
    z.person(i, nm, t, note, main, terms, era=era)
z.wait = []
z.run()

K = q(9, "昆莫父难兜靡本与大月氏俱在祁连、焞煌间，小国也。", "匈奴遣兵击之，不胜，益以为神而远之。")
n = bu("昆莫", K, after="末", head="张骞所述") + bu("难兜靡", K, after="末")
n += bu("李广利", q(22, "天子为万里而伐", "食邑八千户。”"), after="史记·123·46") + bu("李广利", p(23), after="末", head="降匈奴")
Hh = {"张骞": rng(2, 16) + [24], "李广利": rng(18, 22), "张骞胡妻": [2], "堂邑父": [2, 3], "昆莫": [9, 10], "车令": [19, 22], "李哆": [20, 22], "赵始成": [20, 22], "赵弟": [22], "王申生": [21],
      "上官桀": [21, 22], "卫青": [4, 5], "霍去病": [6], "李广": [5], "李夫人": [18]}
nh = 0
for nm, v in Hh.items():
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    if not (ROOT / f"人物/{book}/{nm}.md").exists():
        print("无此人", nm); continue
    nh += add(nm, *[p(i) for i in v], book=book)
daibu("张猛", [p(17)]); daibu("石显", [p(17)])
SKIP = tuple(Hh) + tuple(x[0] for x in NEW) + ("邯郸", "出于", "王当", "王喜", "王安", "王行", "史中", "难兜靡", "月氏（亲阳侯）", "国由", "夏国", "孙王（丞父侯）")
na = hx_juan("汉书", J, skip=SKIP)[1]
print("补正文", n, "条；互见", nh, "条；自动互见", na, "条")
