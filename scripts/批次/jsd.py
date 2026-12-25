"""晋书卷75—91 批次共用：在 jskit.run 之外，自动登记他卷传主（预编号而未立传）之待补互见，并为本卷传主在他卷之出现补互见。
go(卷, 篇名, NEW, …, NOD=不作待补者（同名误中）, DA=额外待补“正名|定位”, ALL=“传主=检索词,…”（他卷互见）, UN=误中之自动互见)"""
import sys, re
sys.path.insert(0, "scripts/批次")
from jskit import run, unhx, auto, rosters, juan_paras, BOOK, find_book
from batch378 import daibu
from addhx import add
import batch378, jskit
batch378.spec = jskit.spec

# 自动互见常误中之同名异人、普通词语
MIS = tuple("""王生（魏将） 王氏（卞隆妻） 王氏（宋杨妻） 杜氏（郭满妻） 文武（文休子） 陈时 吴平 不降 王士 位居（夫余大使） 王允 王敬（西域长史） 左丞祖 韩康 法度 苻健（武都氐王） 桓彝（吴）
孙恩（孙𬘭弟） 孙盛（吴将） 孙绰 张玄（张纮子） 张统（张虎子） 刘曜（军营令史） 傅祗（魏博士） 王廙（王基孙） 王含（蜀监军） 曹氏（夏侯尚妻） 许允 郭满 孙登（宣太子） 徐邈 张华（张恭从弟） 张华（议郎）
周勰 王徽（王基子） 刘宏（灵帝） 王蒙（谒者） 吴国（新蔡侯） 谢安（下邳） 张湛 田畴 王道（宦者） 刘整（合肥新城士） 孙松 平乐 许生（越王） 蔡氏（刘表妻） 刘毅（中黄门） 周氏（阳都君） 杨亮（阳成亭侯） 马勋 刘胤（安平王） 王国（南阳中部尉） 少康 公刘 太康 张方（张燕子） 陈矫 王延（王蕃弟） 孙秀（吴） 刘陶（刘晔子） 何氏（袁遗母） 刘元（梁敬王） 然人（高句丽主簿） 刘延（曹操将） 士仁 赵胤 孔安 王郎 安国（南单于） 安国（于窴王）""".split())


def go(J, title, NEW, BU="", FAM=None, era="东晋", HX="", SKIP=(), NOD="", DA="", ALL="", UN=(), ALIAS=(), LIFE=None):
    t = "\n".join(juan_paras(BOOK, str(J))); nod = set(NOD.split())
    newn = {l.split("|")[0].strip() for l in NEW.strip().splitlines()}
    dnames = {l.split("|")[0].strip() for l in DA.strip().splitlines() if l.strip()}
    de, da = [], []
    pre = {l.split("\t")[1]: l.split("\t") for l in open("人物/晋书/_传主预编人物表.tsv", encoding="utf-8").read().splitlines()[1:]}
    pre = {k: v for k, v in pre.items() if v[5] == "" and not find_book(k)}
    for nm, r in pre.items():
        b = re.sub(r"（.*", "", nm)
        if nm in newn or nm in nod: continue
        if nm in dnames or (len(b) > 1 and b in t):
            w = re.search(r"卷(\d+)", r[3]); de.append(f"{nm}={w.group(1) if w else int(r[0][2:5])}")
            if nm not in dnames: da.append(f"{nm}|*")
    run(J, title, NEW, " ".join(de), BU, FAM=FAM, era=era, HX=HX, SKIP=tuple(SKIP) + MIS, ALIAS=ALIAS, LIFE=LIFE)
    dl = da + [l for l in DA.strip().splitlines() if l.strip() and not find_book(l.split("|")[0])]
    if dl: daibu(str(J), "\n".join(dl))
    print("待补：", " ".join(de))
    for it in ALL.split():
        nm, _, ks = it.partition("="); ks = ks.split(",") if ks else [re.sub(r"（.*", "", nm)]
        s = open(f"人物/晋书/{nm}.md", encoding="utf-8").read(); hx = []
        for k in range(1, 131):
            if k != int(J):
                hx += [l for l in auto(str(k), ks) if f"[{l.split('｜')[0]}｜" not in s]
        add(nm, *hx, book=BOOK)
    if UN: unhx(J, *UN)
