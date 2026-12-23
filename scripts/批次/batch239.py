"""汉书卷96上 西域传上：万年（莎车王）、呼屠征立传；新立鄯善王尉屠耆、罽宾王乌头劳与阴末赴、蒲类王兹力支等；楼兰王安补“尝归”异名。"""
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

J = "96上"
z = Zhi(96, "西域传上")
p = lambda i: P("汉书", J, i)
s = lambda i, x, y=None: S("汉书", J, i, x, y)
N = "四夷"
T = lambda *a: a
NEW = [
    T("兹力支", "东蒲类王兹力支", "匈奴东蒲类王，元帝时将人众千七百余人降都护，处之乌贪訾离地", [p(8)], ["兹力支"], "西汉元帝时", N, None, None, {}),
    T("楼兰质子（宫刑）", "质子", "楼兰王遣质于汉之子，坐汉法下蚕室宫刑，征和元年楼兰王死，汉不遣归", [p(14)], ["楼兰质子"], "西汉武帝时", N, True, None, {}),
    T("楼兰王（征和元年立）", "楼兰更立王", "征和元年楼兰王死，国人更立之王，遣一子质匈奴，后死", [p(14)], ["楼兰更立王"], "西汉武帝时", N, True, None, {}),
    T("楼兰王后妻", "楼兰王后妻", "楼兰先王之后妻，尝归之继母，劝尝归勿入朝汉", [p(14)], ["楼兰王后妻"], "西汉昭帝时", "妇女", True, None, {}),
    T("尉屠耆", "王弟尉屠耆", "楼兰王尝归之弟，降汉；傅介子斩尝归，汉立为王，更国名鄯善，请汉屯田伊循", [p(14), p(15)], ["尉屠耆"], "西汉昭帝时", N, None, None, {}),
    T("乌头劳", "罽宾王乌头劳", "武帝时罽宾王，自以绝远，数剽杀汉使", [p(34)], ["乌头劳"], "西汉武帝时", N, None, None, {}),
    T("罽宾王（乌头劳子）", "子代立", "乌头劳之子，嗣为罽宾王，遣使奉献，欲害汉使文忠，为文忠与阴末赴所杀", [p(34)], ["乌头劳死，子代立"], "西汉宣元时", N, True, None, {}),
    T("文忠", "关都尉文忠", "汉关都尉，送罽宾使，觉罽宾王欲害之，与容屈王子阴末赴攻杀罽宾王，立阴末赴", [p(34)], ["关都尉文忠"], "西汉宣元时", None, None, None, {}),
    T("阴末赴", "阴末赴", "容屈王之子，汉立为罽宾王；后锁琅当汉军候赵德，杀副已下七十余人，元帝绝而不通", [p(34), p(35)], ["阴末赴"], "西汉宣元时", N, None, None, {}),
    T("赵德（军候）", "军候赵德", "汉军候，使罽宾，与阴末赴相失，为所锁", [p(34)], ["军候赵德"], "西汉元帝时", None, None, None, {}),
]
for i, (nm, t, note, main, terms, era, role, wm, ds, ex) in enumerate(NEW, 1):
    kw = {"role": role} if role else {}
    if wm:
        kw["无名"] = True
    if ds:
        kw["消歧"] = ds
    kw.update(ex)
    z.person(i, nm, t, note, main, terms, era=era, **kw)
for nm in ("万年（莎车王）", "呼屠征"):
    z.defer(nm, nm, p(58))
z.wait = []
z.run()
load_ids(z.roster)
W("万年（莎车王）", dict(别称=["万年"], 身份="四夷", 备注="乌孙公主（解忧）小子，莎车王爱之；莎车王无子死，宣帝许国人请立为莎车王，奚充国送之。初立暴恶，为莎车王弟呼屠征所杀，元康元年",
    检索词=["莎车王万年", "公主小子万年"], **WEIPING), main=[p(58)], huxian=[], 时代="西汉宣帝时", first="汉书")
W("呼屠征", dict(别称=[], 身份="四夷", 备注="莎车王之弟，杀莎车王万年及汉使者，自立为王，约诸国背汉，为冯奉世发诸国兵击杀",
    检索词=["呼屠征"], **WEIPING), main=[p(58)], huxian=[], 时代="西汉宣帝时", first="汉书")
mark_built(z.roster, {k: v.replace("\\", "/") for k, v in built.items()})
alias("安（楼兰王）", "尝归", yiwen="汉书西域传作“尝归”，傅介子传作“安归”", book="汉书")
Hh = {"郑吉": [7], "赵破奴": [12], "王恢（浩侯）": [12], "楼兰王（汉虏）": [12, 13], "任文": [13], "李广利": [6, 13, 51], "安（楼兰王）": [14, 15], "傅介子": [15], "霍光": [15],
      "杜钦": [35], "郭舜": [46], "甘延寿": [45], "陈汤": [45], "毋寡": [51], "昧蔡": [51], "蝉封": [51], "冯奉世": [58], "奚充国": [58], "张骞": [6, 12, 51], "解忧": [], "先贤掸": [7], "霍去病": [6], "稽粥": [42], "休屠王": [6]}
nh = 0
for nm, v in Hh.items():
    if not v:
        continue
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    if not (ROOT / f"人物/{book}/{nm}.md").exists():
        print("无此人", nm); continue
    nh += add(nm, *[p(i) for i in v], book=book)
daibu("王凤", [p(35)])
daibu("解忧", [p(58)])
SKIP = tuple(x[0] for x in NEW) + ("万年（莎车王）", "呼屠征") + tuple(Hh) + ("王凤", "万年（牂柯都尉）", "刘细君", "充国", "王乌", "国子（齐）", "子将（齐）", "子常", "有若", "卫山", "卫青", "军正（穰苴军）", "月氏（亲阳侯）", "出于", "王置（高平侯）", "延寿（丞相司直）", "郭舜（漆令）", "刘辟光", "厉温敦（义阳侯）", "傅厉", "傅长（义阳侯）", "师丹", "王恢（大行）") + COMMON
na = hx_juan("汉书", J, skip=SKIP)[1]
print("互见", nh, "条；自动互见", na, "条")
