"""汉书卷87上下 扬雄传：扬雄立传（上下两卷合为一批），并立传中诸人；桓谭本传在后汉书（卷28上）。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import Zhi, P, S, part
from stubkit import W, WEIPING, built, load_ids
from lizhuan import H, mark_built
from addhx import add
from houhs import daibu
from hxj import hx_juan
from corpus import ROOT, juan_paras
from skipcommon import COMMON

A, B = "87上", "87下"
z = Zhi(87, "扬雄传")
pa = lambda i: P("汉书", A, i)
pb = lambda i: P("汉书", B, i)
sa = lambda i, x: S("汉书", A, i, x)
sb = lambda i, x: S("汉书", B, i, x)
NA, NB = len(juan_paras("汉书", A)), len(juan_paras("汉书", B))
XS = "新莽时"
NEW = [
    ("伯侨", "有周伯侨", "扬雄之远祖，周之支庶，初食采于晋之扬，因氏焉，不知为周何别", [sa(2, "其先出自有周伯侨者，以支庶初食采于晋之（(杨)）【扬】，因氏焉，不知伯侨周何别也。")], ["周伯侨"], "西周", "宗室", None, None, {}),
    ("扬侯", "扬侯", "周衰，扬氏或称侯，号扬侯；晋六卿争权时见逼，逃于楚巫山，因家焉", [part(A, 2, "扬在河、汾之间", "因家焉。")], ["扬侯逃于楚巫山"], "春秋", None, True, None, {}),
    ("扬季", "扬季", "扬雄五世祖，官至庐江太守，武帝元鼎间避仇溯江上，处郫，世世以农桑为业", [part(A, 2, "而扬季官至庐江太守", "故雄亡它扬于蜀。")], ["扬季"], "西汉武帝时", None, None, None, {}),
    ("范逡", "范逡", "扬雄同时人，与刘歆独敬雄", [part(B, 83, "用心于内", "而桓谭以为绝伦。")], ["范逡"], "西汉成哀时", None, None, "后汉书隗嚣传、杜林传有平陵范逡，王莽、更始间人，或即其人，未敢定。", {}),
    ("甄寻", "丰子寻", "甄丰之子。王莽即位后献符命，莽诛丰父子", [sb(84, "王莽时，刘歆、甄丰皆为上公，莽既以符命自立，即位之后欲绝其原以神前事，而丰子寻、歆子棻复献之。莽诛丰父子，投棻四裔，辞所连及，便收不请。")], ["丰子寻"], XS, None, None, None, {}),
    ("刘棻", "歆子棻", "刘歆之子。尝从扬雄学作奇字；王莽即位后献符命，投之四裔，辞连及雄", [pb(84)], ["歆子棻", "刘棻"], XS, "宗室", None, None, {}),
    ("侯芭", "巨鹿侯芭", "巨鹿人，常从扬雄居，受太玄、法言；雄卒，为起坟，丧之三年", [pb(85)], ["侯芭"], XS, "士民", None, None, {}),
    ("严尤", "纳言严尤", "王莽时纳言。闻扬雄死，与王邑问桓谭雄书能否传世", [pb(86)], ["纳言严尤"], XS, None, None, None, {}),
]
for i, (nm, t, note, main, terms, era, role, wm, ds, ex) in enumerate(NEW, 1):
    kw = {"role": role} if role else {}
    if wm:
        kw["无名"] = True
    if ds:
        kw["消歧"] = ds
    kw.update(ex)
    z.person(i, nm, t, note, main, terms, era=era, **kw)
z.defer("扬雄", "扬雄", pa(2))
z.wait = []
z.run()
load_ids(z.roster)
dz = lambda y, t, tui, *yj: {"公元": y, "原文纪年": t, "推算": tui, "依据": list(yj)}
MAIN = [pa(2), pa(3), H("反离骚"), pa(4)] + [pa(i) for i in range(5, 18)] + [H("甘泉赋"), pa(18)] + [pa(i) for i in range(19, 60)] + [H("河东赋"), pa(60)] + [pa(i) for i in range(61, 76)] \
     + [H("羽猎赋"), pa(76)] + [pa(i) for i in range(77, NA + 1)] + [H("长杨赋"), pb(2)] + [pb(i) for i in range(3, 26)] + [H("解嘲"), pb(26)] + [pb(i) for i in range(27, 65)] \
     + [H("太玄"), pb(65)] + [pb(i) for i in range(66, 81)] + [H("法言"), pb(81), pb(82), H("晚年"), pb(83), pb(84), pb(85), pb(86)]
W("扬雄", dict(别称=["子云", "扬子云", "扬子"], 字="子云", 籍贯="蜀郡成都", 身份="臣属", 备注="蜀郡成都人，其先出自周伯侨，五世祖扬季徙郫，五世单传。少好学，不为章句，口吃，清静亡为，好辞赋，拟司马相如，作反离骚、广骚、畔牢愁。年四十余游京师，王音召为门下史，荐待诏，成帝时奏甘泉、河东、羽猎、长杨赋，除为郎，给事黄门，三世不徙官。哀帝时草太玄，作解嘲、解难；后以赋劝而不止辍不复为，作太玄、法言、训纂、州箴。王莽时以耆老转为大夫，校书天禄阁，以刘棻事自投阁几死。耆酒家贫，侯芭从学。天凤五年卒，年七十一",
    检索词=["扬雄", "扬子云", "杨雄", "杨子云"],
    生卒={"生": dz("前53年", "天凤五年卒，年七十一", "据卒年及享年逆推（虚岁）", sb(85, "年七十一，天凤五年卒，侯芭为起坟，丧之三年。")), "卒": dz("18年", "天凤五年", "王莽天凤五年为公元18年", sb(85, "年七十一，天凤五年卒，侯芭为起坟，丧之三年。"))}, **WEIPING),
  main=MAIN, huxian=[], 时代="西汉成帝—新莽时", first="汉书")
mark_built(z.roster, {k: v.replace("\\", "/") for k, v in built.items()})
Hh = {"司马相如": [("上", 4), ("下", 65), ("下", 83)], "屈原": [("上", 4)], "刘骜": [("上", 18), ("上", 59)], "刘歆": [("下", 83), ("下", 84), ("下", 85)], "王恽": []}
nh = 0
for nm, v in Hh.items():
    if not v:
        continue
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    if not (ROOT / f"人物/{book}/{nm}.md").exists():
        print("无此人", nm); continue
    nh += add(nm, *[(pa(i) if h == "上" else pb(i)) for h, i in v], book=book)
for nm, v in (("王音", [pb(83)]), ("王莽", [pb(83), pb(84)]), ("董贤", [pb(26), pb(83)]), ("甄丰", [pb(84)]), ("王邑", [pb(86)]), ("桓谭", [pb(83), pb(86)])):
    daibu(nm, v)
SKIP = tuple(x[0] for x in NEW) + ("扬雄", "王音", "王莽", "董贤", "甄丰", "王邑", "桓谭") + tuple(Hh) + COMMON
na = hx_juan("汉书", A, skip=SKIP)[1] + hx_juan("汉书", B, skip=SKIP)[1]
print("互见", nh, "条；自动互见", na, "条")
