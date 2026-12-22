"""汉书卷91 货殖传：与史记货殖列传相复者列互见、补汉书异名；成哀以下富人罗裒、姓伟、张长叔、薛子仲、樊嘉、挚网、王君房、樊少翁、王孙大卿立传。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import Zhi, P, S, part
from stubkit import W, WEIPING, built, load_ids
from lizhuan import H, mark_built
from addhx import add
from houhs import daibu
from hxj import hx_juan
from fm import alias
from corpus import ROOT
from skipcommon import COMMON

J = "91"
z = Zhi(91, "货殖传")
p = lambda i: P("汉书", J, i)
s = lambda i, x, y=None: S("汉书", J, i, x, y)
q = lambda i, a, b: part(J, i, a, b)
CA = "西汉成哀时"
L24 = q(24, "前富者既衰", "汉司东市令也。")
NEW = [
    ("罗裒", "成都罗裒", "成都人，成、哀间訾至钜万。初为平陵石氏持钱，往来巴蜀致千余万；举其半赂遗曲阳侯王根、定陵侯淳于长，依其权力赊贷郡国，擅盐井之利", [p(15)], ["罗裒"], CA, "士民", None, None, {}),
    ("樊嘉", "杜陵樊嘉", "杜陵人，元、成至王莽时京师富人，訾五千万", [L24], ["樊嘉"], "西汉元成—新莽时", "士民", None, None, {}),
    ("挚网", "茂陵挚网", "茂陵人，元、成至王莽时京师富人，訾钜万", [L24], ["挚网"], "西汉元成—新莽时", "士民", None, None, {}),
    ("王君房", "长安丹王君房", "长安人，卖丹，元、成至王莽时京师富人，訾钜万", [L24], ["王君房"], "西汉元成—新莽时", "士民", None, None, {}),
    ("樊少翁", "豉樊少翁", "长安人，卖豉，元、成至王莽时京师富人，訾钜万", [L24], ["樊少翁"], "西汉元成—新莽时", "士民", None, None, {}),
    ("王孙大卿", "王孙大卿", "长安人，卖豉，訾钜万；以财养士，与雄桀交，王莽以为京司市师", [L24], ["王孙大卿", "王孙卿"], "西汉元成—新莽时", "士民", None, None, {}),
]
for i, (nm, t, note, main, terms, era, role, wm, ds, ex) in enumerate(NEW, 1):
    kw = {"role": role} if role else {}
    if wm:
        kw["无名"] = True
    if ds:
        kw["消歧"] = ds
    kw.update(ex)
    z.person(i, nm, t, note, main, terms, era=era, **kw)
BUILD = ["姓伟", "张长叔", "薛子仲"]
for nm in BUILD:
    z.defer(nm, nm, p(2))
z.wait = []
z.run()
load_ids(z.roster)
W("姓伟", dict(别称=[], 籍贯="临淄", 身份="士民", 备注="临淄人，刀闲既衰，成、哀间訾五千万", 检索词=["姓伟"], **WEIPING), main=[s(18, "刀闲既衰，至成、哀间，临淄姓伟訾五千万。")], huxian=[], 时代=CA, first="汉书")
for nm in ("张长叔", "薛子仲"):
    W(nm, dict(别称=[], 籍贯="雒阳", 身份="士民", 备注="雒阳人，师史既衰，成、哀、王莽时訾十千万；王莽以为纳言士，欲法武帝，然不能得其利", 检索词=[nm], **WEIPING), main=[p(20)], huxian=[], 时代="西汉成哀—新莽时", first="汉书")
mark_built(z.roster, {k: v.replace("\\", "/") for k, v in built.items()})
for nm, al, yw in (("乌氏倮", "乌氏蠃", "汉书货殖传作“乌氏蠃”"), ("桥姚", "桥桃", "汉书作“桥桃”"), ("田啬", "田墙", "汉书作“田墙”"), ("秦扬", "秦杨", "汉书作“秦杨”"), ("雍伯", "翁伯", "汉书作“翁伯”"),
                   ("田叔（掘冢）", "曲叔", "汉书作“曲叔”"), ("桓发", "稽发", "汉书作“稽发”")):
    alias(nm, al, yiwen=yw, book="史记")
Hh = {"句践": [5], "范蠡": [5], "计然": [5], "子贡": [6], "颜回": [6], "孔子": [6], "白圭（周人）": [7], "李克": [7], "魏文侯": [7], "猗顿": [8], "郭纵（邯郸）": [8], "乌氏倮": [9], "寡妇清": [10],
      "秦始皇帝": [9, 10], "卓氏先人（临邛）": [13, 25], "程郑": [14], "刀闲": [18, 25], "师史": [19, 20], "任公（宣曲）": [21], "桥姚": [22], "田啬": [24], "田兰": [24], "秦扬": [25], "雍伯": [25], "张里": [25],
      "田叔（掘冢）": [25], "桓发": [25], "雍乐成": [25], "刘彻": [20]}
nh = 0
for nm, v in Hh.items():
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    if not (ROOT / f"人物/{book}/{nm}.md").exists():
        print("无此人", nm); continue
    nh += add(nm, *[p(i) for i in v], book=book)
for nm, v in (("王根", [15]), ("淳于长", [15]), ("王莽", [20, 24])):
    daibu(nm, [p(i) for i in v])
SKIP = tuple(x[0] for x in NEW) + tuple(BUILD) + tuple(Hh) + ("王根", "淳于长", "王莽", "白圭（中山）", "郭纵", "任公（少府）", "栗姬", "郭解", "卓王孙") + COMMON
na = hx_juan("汉书", J, skip=SKIP)[1]
print("互见", nh, "条；自动互见", na, "条")
