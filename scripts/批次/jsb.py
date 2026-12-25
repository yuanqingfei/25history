"""晋书立传辅助（卷44—58 用）：在 jskit.run 之外自动做三件事——
  1. 预编号传主本传在他卷而名见本卷者：列入 DEFER，并把本卷自动所得登入 docs/待补互见.tsv（重名者只报告，须在 EXTRA 指明）；
  2. EXTRA：“正名|正文定位”，手工登记待补互见；
  3. 本卷新立者若姓名不重，全书其余各卷中出现处列入互见（QX＝不做此事者；QQ＝“正名=检索词,检索词”另加者）。"""
import re, sys
sys.path.insert(0, "scripts")
from pathlib import Path
from corpus import ROOT, juan_paras, juan_list
import jskit
from jskit import run, rosters, auto, find_book, unhx, spec
from addhx import add


PREF = {"张昌": "张昌（晋）", "李雄": "李雄", "解系": "解系", "刘弘": "刘弘（晋）", "王廙": "王廙", "刘舆": "刘舆", "桓彝": "桓彝", "谢安": "谢安", "王沈": "王沈", "朱冲": "朱冲（晋）", "孙绰": "孙绰（晋）", "孙恩": "孙恩", "孙盛": "孙盛", "孟观": "孟观", "贾充": "贾充（公闾）", "张华": "张华", "张方": "张方", "刘曜": "刘曜", "陈寿": "陈寿", "傅祗": "傅祗"}   # 有同名旧人而晋书中必指此人者
MIS = tuple("""王生（魏将） 王氏（卞隆妻） 王氏（宋杨妻） 杜氏（郭满妻） 文武（文休子） 陈时 吴平 不降 王士 位居（夫余大使） 王允 王敬（西域长史） 左丞祖 韩康 法度 苻健（武都氐王） 桓彝（吴）
孙恩（孙𬘭弟） 孙盛（吴将） 孙绰 张玄（张纮子） 张统（张虎子） 刘曜（军营令史） 傅祗（魏博士） 王廙（王基孙） 王含（蜀监军） 曹氏（夏侯尚妻） 郭满 孙登（宣太子） 张华（张恭从弟） 张华（议郎）
周勰 王徽（王基子） 刘宏（灵帝） 王蒙（谒者） 吴国（新蔡侯） 谢安（下邳） 张湛 田畴 王道（宦者） 刘整（合肥新城士） 孙松 平乐 许生（越王） 蔡氏（刘表妻） 赵胤 孔安 王郎 安国（南单于） 安国（于窴王）""".split())
COMSKIP = MIS + ("刘雍（刘颂养子）", "于绰", "孔甲", "孙宏（孙资子）", "张修（虎贲）", "是仪", "马承", "孙秀（吴）", "常静", "王崇（吴将）", "马齐", "王延（王蕃弟）", "太康", "孟观（永宁衞尉）", "王同（乌丸归义侯）", "高尚（抚夷将军）", "成藩", "傅祗（魏博士）", "刘曜（军营令史）", "吴平", "贾充（贾逵子）", "贾充（汉赋家）", "陈寿（陈濞曾孙）", "张华（议郎）", "文武（文休子）", "张华（张恭从弟）", "张方（张燕子）", "刘陶（刘晔子）")   # 同名旧人，自动互见一律跳过


def daibu(J, txt):
    p = ROOT / "docs/待补互见.tsv"; L = p.read_text(encoding="utf-8").splitlines(); have = set(L)
    for ln in txt.strip().splitlines():
        nm, sp = ln.strip().split("|", 1)
        for l in spec(sp, J, [re.sub(r"（.*", "", nm)]):
            if f"{nm}\t{l}" not in have:
                L.append(f"{nm}\t{l}"); have.add(f"{nm}\t{l}")
    p.write_text("\n".join(L) + "\n", encoding="utf-8")


def go(J, title, NEW, BU="", FAM=None, HX="", SKIP=(), EXTRA="", ND="", QX="", QQ="", era="西晋", ALIAS=(), LIFE=None):
    J = str(J); text = "\n".join(juan_paras("晋书", J))
    R = rosters(); base = lambda k: re.sub(r"（.*", "", k)
    cnt = {}
    for k in R: cnt[base(k)] = cnt.get(base(k), 0) + 1
    new = [l.strip().split("|")[0] for l in NEW.strip().splitlines() if l.strip() and not l.strip().startswith("//")]
    for k in new:
        if k not in R: cnt[base(k)] = cnt.get(base(k), 0) + 1
    ext = {l.strip().split("|")[0] for l in EXTRA.strip().splitlines() if l.strip()}
    nd = set(ND.split()); D, amb = [], []
    for ln in (ROOT / "人物/晋书/_传主预编人物表.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        r = ln.split("\t"); k = r[1]; b = base(k)
        if k in new or k in nd or (k in R and R[k][5]) or b not in text: continue
        w = re.search(r"卷(\d+)", r[3]).group(1)
        if k in ext: D.append((k, w, False))
        elif cnt.get(b, 0) > 1 and PREF.get(b) != k: amb.append(f"{k}={w}")
        else: D.append((k, w, True))
    print("待立传见于本卷：", " ".join(f"{k}={w}" for k, w, _ in D)); print("重名未处理：", " ".join(amb))
    run(J, title, NEW, " ".join(f"{k}={w}" for k, w, _ in D), BU, FAM=FAM, era=era, SKIP=tuple(SKIP) + COMSKIP, ALIAS=ALIAS, LIFE=LIFE, HX=HX)
    daibu(J, "\n".join(f"{k}|*" for k, w, a in D if a))
    if EXTRA.strip(): daibu(J, EXTRA)
    q = {k: [base(k)] for k in new if cnt[base(k)] == 1 and len(base(k)) >= 2 and k not in QX.split() and "（" not in k and "氏" not in base(k)}
    lim = {}
    for x in QQ.split():
        k, _, v = x.partition("="); v, _, only = v.partition("@"); q[k] = v.split(",")      # “甲=词@卷,卷”：限于所列各卷
        if only: lim[k] = only.split(",")
    L = juan_list("晋书"); rep = []
    for k, ws in q.items():
        p = ROOT / f"人物/{find_book(k)}/{k}.md"; s = p.read_text(encoding="utf-8"); js = []
        for j, t, ps in L:
            if str(j) == J or (k in lim and str(j) not in lim[k]) or not any(w in x for w in ws for x in ps): continue
            hx = [l for l in auto(str(j), ws) if f"{l.split('｜')[0]}｜" not in s and f"{l.split('｜')[0]}](" not in s]
            if hx: add(k, *hx, book=find_book(k)); js.append(str(j))
        if js: rep.append(f"{k}:{','.join(js)}")
    print("他卷互见：", " ".join(rep))
