"""晋书诸志（js011—js030）批次共用：
run  同 jskit.run，但自动互见改用本文件的 hu()；
hu(卷, BAD, PREF, MAN)  本卷所见已立传者（本仓库晋书、三国志；及 wt/a—e 各工作区晋书人物表）逐段登记互见：
    本仓库已有人物文件者直接补互见，余者写 docs/待补互见.tsv（正名照其工作区人物表）。
    BAD 误中之名；PREF {称谓: 正名} 指定同名者归谁（“12,15:正名”限段，多条以“;”隔开）；MAN 手工条目（“正名|定位简式”，史书只称官名、帝号、单名者，及长篇议论），已手工登记之段不再自动登记。
"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import jsa, jskit, hxj
from jskit import ROOT, spec, find_book, fam, unhx
from jsa import BAD as BAD0
from corpus import juan_paras
from scan import sentence
from addhx import add
hxj.hx_juan = lambda *a, **k: ({}, 0)
WS = [Path(f"/home/claude/wt/{w}") for w in "abcde"]
base = lambda n: re.sub("（.*", "", n)
# 常与寻常词语、地名相混者
ZAO = set("张雅 丁夫人 万嗣 严敬 五梁 何定 何穆 侯礼 侯都 刘蜀 厥机 周姬 周文 和鸾 大桥 孔子 孙弘 宋侯 宣隆 康宁 康平 张曜 成当 文武 斯从 曹云 李固 李寒 杨宣 枯木 殷礼 然人 王周 王孚 王宪 王异 王旅 王统 王观 王遂 王金 白山 石同 石武 礼仪 秦兴 罗云 罗英 董宏 赵姬 郭太 郭汜 金光 阳景 陈时 马融 高尚 高盖 黄淮 齐肃 晋兴 吴平 强国 承福 吴安 吴定 临深 乐就 高昌 黄金 魏平 成宜 武延 于武 祖武 高胜 赵云 田畴 张南 王起 王正 王桑 孙氏 石氏 王氏 张氏 李氏 杨氏 桓氏 庾氏 羊氏 曹氏 杜氏 郭氏 甄氏 甘氏 卢氏 衞京 冯翊 祖考 太康 王生 太祖 高祖 世祖 显宗 肃祖 张平 王腾 王兴 王亮 王颖 王承 王攸 王始 王鉴 王该 王延 王嘉 杜夷".split()) - {"杜夷"}
PREF0 = {"孙晧": "孙皓", "王景侯": "王肃（王朗子）", "王弘": "王弘（王珣子）", "王愉": "王愉", "郭景纯": "郭璞", "公孙文懿": "公孙渊", "韩谧": "贾谧", "姚略": "姚兴", "王朗": "王朗", "王修": "王修", "傅纯": "傅纯", "石遵": "石遵", "张华": "张华", "孙恩": "孙恩", "王敦": "王敦", "刘裕": "刘裕", "石生": "石生（后赵）", "刘胤": "刘胤", "谢安": "谢安", "刘毅": "刘毅（东晋）", "李雄": "李雄", "王肃": "王肃（王朗子）", "孔安国": "孔安国（晋）", "刘显": "刘显（后赵）", "何皇后": "何皇后（穆章）", "刘曜": "刘曜", "张方": "张方", "张就": "张就（张恭子）", "周抚": "周抚", "张昌": "张昌（晋）", "苻健": "苻健", "刘轨": "刘轨（东平）", "周玘": "周玘", "士燮": "士燮（交阯）", "张津": "张津（交州刺史）", "张良": "", "王隐": "王隐", "司马承": "司马承", "王彪之": "王彪之", "刘宁": "刘宁（后赵）", "陈逵": "陈逵", "张茂": "张茂（前凉）", "张骏": "张骏", "贾逵": "", "张衡": "", "杜皇后": "杜皇后（成恭）"}


_U = {}


def names():
    if _U: return _U
    U = _U
    for w in WS:
        for f in sorted((w / "人物").glob("*/_*人物表.tsv")) if w.exists() else ():
            if f.parent.name not in ("晋书", "三国志"): continue
            if f.parent.name == "三国志" and w != WS[0]: continue
            for l in f.read_text(encoding="utf-8").splitlines()[1:]:
                r = l.split("\t")
                if len(r) == 6 and r[4] in ("已立传", "待立传"): U.setdefault(Path(r[5]).stem if r[5] else r[1], (f.parent.name, w.name))
    for n, r in jskit.rosters().items(): U.setdefault(n, ("本", "a")) if r[0].startswith(("JS", "SGZ")) else None
    return U


def put(J, nm, ls, buf):
    b = find_book(nm)
    if b not in ("晋书", "三国志") and nm in names(): b = None     # 与两汉人同正名者，实为他段所立晋人
    if b: return add(nm, *ls, book=b)
    for l in ls:
        if f"{nm}\t{l}" not in buf[1]: buf[0].append(f"{nm}\t{l}"); buf[1].add(f"{nm}\t{l}")
    return len(ls)


def hu(J, BAD="", PREF=None, MAN="", NEWN=()):
    J = str(J); U = names(); B = {}
    for n in U:
        if len(base(n)) >= 2 and not (len(base(n)) == 2 and base(n)[1] == "氏"): B.setdefault(base(n), []).append(n)
    bad = ZAO | set(BAD.split()) | set(NEWN); pref = {**PREF0, **(PREF or {})}
    p = ROOT / "docs/待补互见.tsv"; L = p.read_text(encoding="utf-8").splitlines(); buf = (L, set(L)); done = set(); err = []; amb = {}; n = [0, 0]
    for ln in MAN.strip().splitlines():
        if not ln.strip(): continue
        nm, sp = ln.strip().split("|", 1)
        if nm[0] == "?": nm = nm[1:]   # “?名”：本纪等卷尚未做完，先按此名登记
        elif nm not in U and not find_book(nm): err.append(f"MAN 无此人 {nm}"); continue
        try: ls = [l for l in spec(sp, J, [base(nm)]) if not l.startswith("### ")]
        except Exception as e: err.append(f"MAN {nm} {type(e).__name__} {e}"); continue
        done |= {(nm, l.split("｜")[0].split("·")[-1]) for l in ls}; n[0] += put(J, nm, ls, buf)
    for x in pref.values():
        for y in re.sub(r"[\d,\-]+:", "", x).split(";"):
            if y and y not in U and not find_book(y): err.append(f"PREF 无此人 {y}")
    order = sorted(set(B) | set(pref), key=len, reverse=True)
    for i, q in enumerate(juan_paras("晋书", J), 1):
        t = q
        for b in order:
            ps = [m.start() for m in re.finditer(re.escape(b), t)]
            if not ps: continue
            t = t.replace(b, "□" * len(b))
            if b in bad and b not in (PREF or {}): continue
            if b in pref:
                nm = ""
                for x in pref[b].split(";"):
                    m = re.match(r"([\d,\-]+):(.*)", x)
                    if not m: nm = nm or x
                    elif any(int(r.split("-")[0]) <= i <= int(r.split("-")[-1]) for r in m.group(1).split(",")): nm = m.group(2); break
                if not nm: continue
            elif len(B[b]) > 1 and any((x, str(i)) in done for x in B[b]): continue
            elif len(B[b]) > 1: amb.setdefault(b, []).append(f"{i}:{q[max(0, ps[0] - 8):ps[0] + len(b) + 8]}"); continue
            else: nm = B[b][0]
            if (nm, str(i)) in done: continue
            ls, last = [], -1
            for k in ps[:12]:
                if k < last: continue
                a, e = sentence(q, k, k + len(b)); last = e
                s = q[a:e].lstrip("”’")
                if s: ls.append(f"晋书·{J}·{i}｜{s}")
            n[1] += put(J, nm, ls[:4], buf)
    if err: raise SystemExit("\n".join(err))
    p.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"卷{J} 互见：手工 {n[0]} 自动 {n[1]}；同名待定：" + " ‖ ".join(f"{k}[{'/'.join(x[len(k):] or '本' for x in B[k])}]" + " ".join(v[:4]) for k, v in amb.items()))


def run(J, title, NEW="", DEFER="", BU="", FAM=None, era="东晋", HX="", LIFE=None, BAD="", PREF=None, MAN="", FALSE=()):
    if sys.argv[1:] and str(J) not in sys.argv[1:]: return      # 可只跑指定卷：js011.py 14 15
    if NEW or DEFER or BU or FAM or HX: jskit.run(J, title, NEW, DEFER, BU, FAM=FAM, era=era, HX=HX, LIFE=LIFE)
    hu(J, BAD, PREF, MAN)
