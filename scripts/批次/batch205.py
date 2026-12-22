"""汉书卷64上 严朱吾丘主父徐严终王贾传上：庄助（汉书避讳作严助）、朱买臣、吾丘寿王在此立传；
主父偃、徐乐与史记平津侯主父列传相复，列互见。合并：严助（食货志人物表 HS024-010）即庄助（SJ113-017）。
新立胶仓、严葱奇、南海王、间忌、中大夫玉、朱买臣妻；朱山拊（百官表已立）补正文。"""
import sys, csv
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import Zhi, P, S, part
from stubkit import W, WEIPING, built, load_ids
from lizhuan import H, mark_built
from addhx import add
from hxj import hx_juan
from houhs import daibu
from corpus import ROOT

J = "64上"
z = Zhi(64, "严朱吾丘主父徐严终王贾传上")
p = lambda i: P("汉书", J, i)
s = lambda i, x, y=None: S("汉书", J, i, x, y)
q = lambda i, a, b: part(J, i, a, b)
rng = lambda a, b: list(range(a, b + 1))
WD = "西汉武帝时"
L2 = q(2, "后得朱买臣、吾丘寿王", "并在左右。")
NEW = [
    ("胶仓", "胶仓", "武帝时文学侍从之臣，与严助、朱买臣、吾丘寿王等并在左右", [L2], ["胶仓"], WD, None, None),
    ("严葱奇", "严葱奇", "武帝时文学侍从之臣，与严助、朱买臣、吾丘寿王等并在左右", [L2], ["严葱奇"], WD, None, None),
    ("南海王", "南海王", "汉初南海王。反汉，文帝遣将军间忌击之，以其军降，处之上淦；后复反", [q(21, "时南海王反", "会"), q(22, "天暑多雨", "破家散")], ["南海王反"], "西汉文帝时", "国王", True),
    ("间忌", "将军间忌", "文帝时将军。南海王反，将兵击之，以其军降，处之上淦", [q(21, "时南海王反", "处之上淦。")], ["将军间忌"], "西汉文帝时", None, None),
    ("玉（中大夫）", "中大夫玉", "淮南王安之中大夫。安使之上书谏伐闽越", [q(59, "皇帝问淮南王", "闻之。")], ["中大夫玉"], WD, None, None),
    ("朱买臣妻", "妻", "朱买臣之故妻。买臣家贫负薪行歌，妻羞之求去，改嫁；买臣为会稽太守，见之治道，载置园中给食，居一月自经死",
     [q(64, "其妻亦负戴相随", "呼饭饮之。"), q(67, "入吴界，见其故妻、妻夫治道。", "令葬。")], ["买臣妻"], WD, "妇女", True),
]
for i, (nm, t, note, main, terms, era, role, wm) in enumerate(NEW, 1):
    kw = {"role": role} if role else {}
    if wm:
        kw["无名"] = True
    z.person(i, nm, t, note, main, terms, era=era, **kw)
for nm in ("庄助", "朱买臣", "吾丘寿王"):
    z.defer(nm, nm, p(2))
z.wait = []
z.run()
load_ids(z.roster)
W("庄助", dict(别称=["严助"], 籍贯="会稽吴", 身份="臣属", 异文="汉书避明帝讳作“严助”，史记作“庄助”",
    消歧="汉书言其为“严夫子子也，或言族家子也”；严夫子或即辞赋家庄忌（号夫子），原文未明言，暂不相连。",
    备注="会稽吴人。举贤良对策，武帝独擢为中大夫，最先进用。建元三年闽越围东瓯，诘田蚡，以节发会稽兵浮海救之；闽越击南越，奉使谕南越、淮南王。出为会稽太守，复留侍中。淮南王来朝厚赂之，淮南王反事连及，张汤争之，弃市",
    检索词=["庄助", "严助"], **WEIPING),
  main=[p(2), H("救东瓯"), p(3), s(4, "后三岁，闽越复兴兵击南越。"), H("谕南越淮南"), p(58), p(59), p(60), p(61), H("会稽太守"), p(62), p(63)],
  huxian=[s(65, "会邑子严助贵幸，荐买臣。"), q(69, "始买臣与严助俱侍中", "买臣怨汤。")], 时代=WD, first="汉书")
W("朱买臣", dict(别称=["翁子"], 字="翁子", 籍贯="会稽吴", 身份="臣属",
    备注="吴人，家贫好读书，负薪行歌。随上计吏至长安，严助荐之，说春秋、楚辞，拜中大夫。言破东越之策，拜会稽太守，与韩说击破东越，征为主爵都尉。后为丞相长史，与张汤有隙，告汤阴事，汤自杀，武帝亦诛买臣",
    检索词=["朱买臣", "朱翁子"], **WEIPING),
  main=[p(64), H("待诏侍中"), p(65), H("会稽太守"), p(66), p(67), p(68), H("与张汤相倾"), p(69)], huxian=[], 时代=WD, first="汉书")
W("吾丘寿王", dict(别称=["子赣", "虞丘寿王"], 字="子赣", 籍贯="赵", 身份="臣属",
    备注="赵人，以善格五待诏，从董仲舒受春秋。为侍中中郎，坐法免，复为郎；出为东郡都尉，征为光禄大夫侍中。驳公孙弘禁民挟弓弩之议；汾阴得宝鼎，独言非周鼎而为汉宝，赐黄金。后坐事诛",
    检索词=["吾丘寿王"], **WEIPING),
  main=[p(70), p(71), H("驳禁弓弩议"), p(72)] + [p(i) for i in rng(73, 85)] + [H("宝鼎对"), p(86)], huxian=[], 时代=WD, first="汉书")
mark_built(z.roster, {k: v.replace("\\", "/") for k, v in built.items()})
# 合并：HS024-010 严助 → SJ113-017 庄助
fp = None
for f in (ROOT / "人物").glob("*/_*人物表.tsv"):
    for r in csv.DictReader(open(f, encoding="utf-8"), delimiter="\t"):
        if r["编号"] == "SJ113-017" and r.get("文件"):
            fp = r["文件"]
for f in (ROOT / "人物").glob("*/_*人物表.tsv"):
    L = f.read_text(encoding="utf-8").splitlines(); ch = False
    for k, ln in enumerate(L):
        c = ln.split("\t")
        if len(c) >= 6 and c[0] == "HS024-010":
            c[3] = "即庄助（原编号HS024-010并入；汉书避讳作严）"
            c[0], c[1], c[4], c[5] = "SJ113-017", "庄助", "已立传", fp
            L[k] = "\t".join(c); ch = True
    if ch:
        f.write_text("\n".join(L) + "\n", encoding="utf-8")
Hh = {"主父偃": [2] + rng(87, 115), "徐乐": [2, 109] + rng(116, 134), "严安": [2, 109], "司马相如": [2], "东方朔": [2], "枚皋": [2], "公孙弘": [2, 65, 72], "田蚡": [3],
      "刘安": rng(4, 61) + [63], "余善": [58, 60], "赵胡（南越文王）": [58, 60], "赵婴齐（南越明王）": [60], "驺郢": [60], "韩说": [68], "张汤": [63, 69], "董仲舒": [70],
      "刘彭祖": [114], "孔车": [115], "卫子夫": [111], "刘定国（燕王）": [111, 114]}
nh = 0
for nm, v in Hh.items():
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    if not (ROOT / f"人物/{book}/{nm}.md").exists():
        print("无此人", nm); continue
    nh += add(nm, *[p(i) for i in v], book=book)
daibu("终军", [p(2)])
from bu import bu
from fm import setnote
bu("朱山拊", s(69, "买臣子山拊官至郡守，右扶风。"), after="首", book="汉书")
setnote("朱山拊", "朱买臣之子，官至郡守、右扶风", book="汉书")
SKIP = tuple(Hh) + tuple(x[0] for x in NEW) + ("庄助", "朱买臣", "吾丘寿王", "邯郸", "出于", "王当", "王喜", "王安", "王行", "史中", "不疑", "子之", "严延年", "王襃（郑通里男子）", "安期生", "殷周", "王黄", "周德", "婴齐（郎中）")
na = hx_juan("汉书", J, skip=SKIP)[1]
print("互见", nh, "条；自动互见", na, "条")
