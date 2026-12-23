"""汉书卷100上下 叙传：班氏一族（班壹、班孺、班长、班回、班况、班伯、班斿、班穉、班嗣）及子文、公孙闳立传；班彪、班固、窦融、公孙述本传在后汉书，编号待立传；叙传下为全书叙目，列互见。"""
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

J = "100上"
z = Zhi(100, "叙传")
p = lambda i: P("汉书", J, i)
B = lambda *a: [p(i) for i in a]
SM, CS = "士民", "臣属"
T = lambda *a: a
NEW = [
    T("子文（楚令尹）", "令尹子文", "楚令尹，名谷于檡，初生弃于瞢中而虎乳之；班氏之先", B(3), ["令尹子文"], "春秋楚成王时", CS, None, None, {"别称": ["谷于檡", "鬬谷於菟"]}),
    T("班壹", "班壹", "始皇之末避地楼烦，致马牛羊数千群；孝惠、高后时以财雄边，年百余岁寿终", B(4, 5), ["班壹"], "秦末汉初", SM, None, None, {}),
    T("班孺", "孺", "班壹之子，为任侠，州郡歌之", B(5), ["壹生孺"], "西汉文景时", SM, None, None, {}),
    T("班长", "长", "班孺之子，官至上谷守", B(5), ["孺生长"], "西汉武帝时", CS, None, None, {}),
    T("班回", "回", "班长之子，以茂材为长子令", B(5), ["长生回"], "西汉昭宣时", CS, None, None, {}),
    T("班况", "况", "班回之子，举孝廉为郎，至上河农都尉，入为左曹越骑校尉；成帝初女为婕妤，致仕就第，赀累千金，徙昌陵", B(5, 6), ["回生况", "班况"], "西汉元成时", CS, None, None, {}),
    T("班伯", "伯", "班况长子，少受诗于师丹，王凤荐为中常侍，受尚书论语于郑宽中、张禹，迁奉车都尉；河平中持节迎单于，自请为定襄太守，收捕豪猾；以纣醉踞妲己图谏成帝，迁水衡都尉，与许商、师丹并侍中；年三十八卒", B(6, 7, 8, 9, 10), ["班伯"], "西汉成帝时", CS, None, None, {}),
    T("班斿", "斿", "班况次子，博学有俊材，史丹举贤良方正，对策为议郎，迁谏大夫、右曹中郎将，与刘向校秘书，赐秘书之副；早卒，子嗣", B(6, 11, 13), ["班斿"], "西汉成帝时", CS, None, None, {}),
    T("班穉", "穉", "班况少子，黄门郎中常侍，方直自守；哀帝出为西河属国都尉、广平相；平帝时不上颂声，甄丰劾之，太后宽之，补延陵园郎，食故禄终身；子彪", B(6, 12, 13, 15), ["班穉"], "西汉成帝—平帝时", CS, None, None, {}),
    T("班嗣", "嗣", "班斿之子，显名当世，虽修儒学，贵老严之术，答桓生借书", B(11, 15, 16), ["班嗣"], "西汉末", SM, None, None, {}),
    T("公孙闳", "琅邪太守公孙闳", "琅邪太守，平帝时言灾害于公府，甄丰劾其空造不祥，下狱诛", B(13), ["公孙闳"], "西汉平帝时", CS, None, None, {}),
]
for i, (nm, t, note, main, terms, era, role, wm, ds, ex) in enumerate(NEW, 1):
    kw = {"role": role} if role else {}
    if wm:
        kw["无名"] = True
    if ds:
        kw["消歧"] = ds
    kw.update(ex)
    z.person(i, nm, t, note, main, terms, era=era, **kw)
z.defer("班婕妤", "女为婕妤", p(5))
z.defer("班彪", "彪", p(15))
z.wait = []
for k, (nm, pn, w) in enumerate([("班固", 49, "后汉书班固传（卷40）"), ("窦融", 48, "后汉书窦融传（卷23）"), ("公孙述", 17, "后汉书公孙述传（卷13）")], 101):
    z.defer(nm, nm, p(pn), i=k, where=w)
z.run()
load_ids(z.roster)
mark_built(z.roster, {k: v.replace("\\", "/") for k, v in built.items()})
Hh = {"班婕妤": [5, 8], "师丹": [6, 10], "郑宽中": [6], "张禹": [6], "许商": [6, 10], "赵飞燕": [8], "李平（卫婕妤）": [8], "张放（富平侯）": [9, 10], "淳于长": [9], "王音": [10, 14], "翟方进": [10, 14], "史丹": [11], "刘向": [11, 14],
      "王莽": [13], "甄丰": [13], "杜邺": [14], "王章": [14], "朱云": [14], "谷永": [14], "扬雄": [15], "陈婴母": [31], "王陵母": [32, 33, 34], "陈婴": [31], "王陵": [32, 33, 34]}
nh = 0
for nm, v in Hh.items():
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    if not (ROOT / f"人物/{book}/{nm}.md").exists():
        print("无此人", nm); continue
    nh += add(nm, *[p(i) for i in v], book=book)
daibu("班彪", [p(15), p(17), p(48)])
daibu("隗嚣", [p(17), p(48)])
daibu("班固", [p(49), p(80), P("汉书", "100下", 2)])
SKIP = tuple(x[0] for x in NEW) + tuple(Hh) + ("班彪", "班固", "窦融", "公孙述", "隗嚣", "王舜") + COMMON
na = hx_juan("汉书", J, skip=SKIP)[1] + hx_juan("汉书", "100下", skip=SKIP)[1]
print("互见", nh, "条；自动互见", na, "条")
