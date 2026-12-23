"""后汉书人物补卒年（及据“年若干”推生年）。
来源一：本纪逐条记事，按纪年推进确定年月，找“某某薨/卒/自杀/伏诛/下狱死”或“杀/诛某某”。
来源二：列传中同一句有明确年号纪年、本人名字与死亡字样者。
两源皆有而年份不同者，取本纪，列传之说写入推算说明并加“？”。只填 卒 为空者。"""
import re, sys, glob, json, yaml, collections
sys.path.insert(0, "scripts")
from corpus import ROOT, juan_paras, juan_list
from gongyuan import month_range, human

ERA = {"建武中元": 56, "中元": 56, "建武": 25, "永平": 58, "建初": 76, "元和": 84, "章和": 87, "永元": 89, "元兴": 105, "延平": 106, "永初": 107,
       "元初": 114, "永宁": 120, "建光": 121, "延光": 122, "永建": 126, "阳嘉": 132, "永和": 136, "汉安": 142, "建康": 144, "永憙": 145, "永嘉": 145,
       "本初": 146, "建和": 147, "和平": 150, "元嘉": 151, "永兴": 153, "永寿": 155, "延熹": 158, "永康": 167, "建宁": 168, "熹平": 172, "光和": 178,
       "中平": 184, "光熹": 189, "昭宁": 189, "永汉": 189, "初平": 190, "兴平": 194, "建安": 196, "延康": 220,
       "始建国": 9, "天凤": 14, "地皇": 20, "更始": 23, "居摄": 6, "初始": 8, "元始": 1, "黄初": 220, "青龙": 233}
NUM = {"元": 1, "正": 1, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
def cn(s):
    if s == "元": return 1
    if s.startswith("二十"): return 20 + (NUM[s[2]] if len(s) > 2 else 0)
    if s.startswith("三十"): return 30 + (NUM[s[2]] if len(s) > 2 else 0)
    if s.startswith("十"): return 10 + (NUM[s[1]] if len(s) > 1 else 0)
    if len(s) == 2 and s[1] == "十": return NUM[s[0]] * 10
    if len(s) == 3 and s[1] == "十": return NUM[s[0]] * 10 + NUM[s[2]]
    return NUM.get(s)
ERAS = "|".join(sorted(ERA, key=len, reverse=True))
YR = re.compile(r"(" + ERAS + r")?(元|[一二三四五六七八九十]{1,3})年")
MO = re.compile(r"(闰)?(正|十一|十二|[一二三四五六七八九十])月")
DEATH = "薨|卒|崩|自杀|伏诛|下狱死|死狱中|死于狱|被杀|遇害|见杀|弃市|暴卒|饮药死|饮鸩|物故|战殁|战死|殁于|死于|病死|忧死|诛死"
KILL = "诛|杀|害|斩|鸩"

# ———— 人物与别名 ————
rows = {}
for t in glob.glob(str(ROOT / "人物/*/_*人物表.tsv")):
    for l in open(t, encoding="utf-8").read().splitlines()[1:]:
        c = l.split("\t")
        if len(c) >= 6 and c[0] and c[4] == "已立传" and c[0] not in rows:
            rows[c[0]] = dict(id=c[0], nm=c[1], ch=c[2], file=c[5])
def head(f):
    s = (ROOT / f).read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---", s, re.S)
    return yaml.safe_load(m.group(1)) if m else {}
base = lambda n: re.sub(r"（.*?）", "", n)
targets, alias = {}, collections.defaultdict(set)
for i, r in rows.items():
    if not (ROOT / r["file"]).exists(): continue
    y = head(r["file"])
    if "后汉书" not in (y.get("出现卷") or {}): continue
    if ((y.get("生卒") or {}).get("卒")): continue
    targets[i] = y
    b = base(r["nm"])
    if len(b) >= 2: alias[i].add(b)
    for a in y.get("别称") or []:
        if len(a) >= 2 and a[0] == b[0]: alias[i].add(a)
    m = re.search(r"（(.*?)）", r["nm"])
    if m and b.startswith("刘") and re.search(r"[王侯]$", m.group(1)):
        t = m.group(1); g = b[1:]
        alias[i].add(t + g)
        short = re.sub(r"^(.{1,3}?)[一-鿿]?([王侯])$", lambda x: x.group(1) + x.group(2), t)
        if len(t) >= 3: alias[i].add(t[:-2] + t[-1] + g)   # 阜陵质王→阜陵王延
# 名字→人：一名多人者不用
owner = collections.defaultdict(set)
for i, s in alias.items():
    for a in s: owner[a].add(i)
GLOBAL = collections.Counter(base(r["nm"]) for r in rows.values())
NAMES = sorted((a for a, s in owner.items() if len(s) == 1 and GLOBAL.get(a, 0) <= 1 and not a.endswith("氏")), key=len, reverse=True)
KINGDOMS = set()
for r in rows.values():
    m = re.search(r"（([一-鿿]{1,3}?)[一-鿿]?王）", r["nm"])
    if m and r["nm"].startswith("刘"): KINGDOMS.add(m.group(1))

def era_year(era, n):
    return ERA[era] + n - 1

_EMPJ_UNUSED = {"1下": ["刘秀"], "2": ["刘庄"], "3": ["刘炟"], "4": ["刘肇", "刘隆（殇帝）"], "5": ["刘祜"], "6": ["刘保", "刘炳", "刘缵"],
        "7": ["刘志（桓帝）"], "8": ["刘宏（灵帝）"]}
BYNM = {r["nm"]: i for i, r in rows.items()}
def scan_benji():
    out = {}
    for j in ["1上", "1下", "2", "3", "4", "5", "6", "7", "8", "9"]:
        era, yr, mo, yloc = None, None, None, None
        for pn, p in enumerate(juan_paras("后汉书", j), 1):
            for sent in re.split(r"(?<=。)", p):
                # 纪年推进
                for m in YR.finditer(sent[:12]):
                    if m.group(1): era = m.group(1)
                    if era: yr = cn(m.group(2)); mo = None; yloc = f"后汉书·{j}·{pn}｜" + re.split(r"[，。]", sent)[0]
                    break
                mm = MO.search(sent[:8])
                if mm: mo = (cn(mm.group(2)), bool(mm.group(1)))
                if not era or not yr: continue
                for a in NAMES:
                    for mk in re.finditer(re.escape(a), sent):
                        k = mk.start()
                        after = sent[k + len(a):]
                        before = sent[max(0, k - 2): k]
                        if a[0] == "王" and any(sent[:k].endswith(kd) for kd in KINGDOMS): continue
                        if re.search(r"谋|欲|密诏|议", sent[max(0, k - 6): k]): continue
                        ok = re.match(r"(" + DEATH + r")", after) or re.match(r"(?:[、及与]?[一-鿿]{1,12}?)?[、及与][一-鿿]{2,5}(?:等)?(?:皆|并|俱)?(" + DEATH + r")", after[:30]) and "，" not in after[:30].split("死")[0]
                        ok = ok or re.match(r"(?:皆|并|俱)(" + DEATH + r")", after) or (re.search(r"(斩|诛)$", before) and re.match(r"[，、]?(传首|首)", after))
                        if ok:
                            i = next(iter(owner[a]))
                            if i not in out:
                                out[i] = dict(y=era_year(era, yr), era=era, n=yr, mo=mo, loc=f"后汉书·{j}·{pn}", sent=sent.strip(), yloc=yloc)
                            break
    return out

def mainlocs(i):
    s = (ROOT / rows[i]["file"]).read_text(encoding="utf-8")
    body = s.split("\n## 互见")[0]
    return [(j, int(pn)) for j, pn in re.findall(r"\[后汉书·([0-9上下]+)·(\d+)｜", body)]
OWN = {}
def para_owner(j):
    if j in OWN: return OWN[j]
    num = re.match(r"\d+", j).group()
    cand = {}
    for i, r in rows.items():
        if i.startswith("HHS") and int(i[3:6]) == int(num) or i in targets and j in [str(x) for x in (targets[i].get("出现卷") or {}).get("后汉书", [])]:
            b = base(r["nm"]); cand.setdefault(b, i); cand.setdefault(b[1:] if len(b) >= 2 else b, i)
    own, cur = [], None
    for p in juan_paras("后汉书", j):
        m = re.match(r"([一-鿿]{1,4})字", p)
        if m and m.group(1) in cand: cur = cand[m.group(1)]
        own.append(cur)
    OWN[j] = own
    return own
OKPRE = r"(?:以病|病|遂|寻|后|因|竟|坐事|乃)?"
def scan_liezhuan():
    out = {}
    for i, y in targets.items():
        for (j, pn) in reversed(mainlocs(i)[-6:]):
            p = juan_paras("后汉书", j)[pn - 1]
            first = re.split(r"(?<=。)", p)[0]
            gvn = base(rows[i]["nm"])[1:]
            about_me = para_owner(j)[pn - 1] == i
            for sent in re.split(r"(?<=。)", p):
                cl = re.split(r"，", sent)
                for k, c in enumerate(cl):
                    m = re.fullmatch(r"(?:[春夏秋冬]?(?:" + ERAS + r"))?.*?(" + ERAS + r")(元|[一二三四五六七八九十]{1,3})年(?:[春夏秋冬]?.{0,4}月)?(" + OKPRE + r"(?:" + DEATH + r").*)?", c)
                    if not m: continue
                    tail = m.group(3) or (cl[k + 1] if k + 1 < len(cl) else "")
                    if not re.match(OKPRE + r"(" + DEATH + r")", tail): continue
                    if c.find(m.group(1)) > 6: continue
                    subj = None
                    for c2 in reversed(cl[:k]):
                        hit = [a for a in NAMES if a in c2]
                        if hit: subj = next(iter(owner[hit[0]])); break
                        if re.search(r"[父母兄弟妻子孙]", c2): subj = "other"; break
                    if subj is None and not about_me: continue
                    if subj not in (None, i): continue
                    if gvn and re.search(r"[子弟孙](" + re.escape(gvn) + r")[嗣立]", sent): continue
                    age = re.search(r"年([一二三四五六七八九十]{1,3})(?!年)", "，".join(cl[max(0, k - 1):k + 3]))
                    if i not in out:
                        out[i] = dict(y=era_year(m.group(1), cn(m.group(2))), era=m.group(1), n=cn(m.group(2)), mo=None, loc=f"后汉书·{j}·{pn}", sent=sent.strip(),
                                      age=cn(age.group(1)) if age else None)
    return out

# 诸帝崩年：本纪“帝崩”句无名，逐一指定（段号、所据句、纪年、月、年岁）
EMP = [("刘秀", "1下", 243, "帝崩于南宫前殿，年六十二", "建武中元", 2, 2, 62),
       ("刘庄", "2", 103, "秋八月壬子，帝崩于东宫前殿", "永平", 18, 8, None),
       ("刘炟", "3", 116, "壬辰、帝崩于章德前殿，年三十三", "章和", 2, 2, 33),
       ("刘肇", "4", 189, "冬十二月辛未，帝崩于章德前殿，年二十七", "元兴", 1, 12, 27),
       ("刘隆（殇帝）", "4", 207, "八月辛亥，帝崩", "延平", 1, 8, None),
       ("刘祜", "5", 304, "丁卯，幸叶，帝崩于乘舆，年三十二", "延光", 4, 3, 32),
       ("刘保", "6", 216, "庚午，帝崩于玉堂前殿，时年三十", "建康", 1, 8, 30),
       ("刘炳", "6", 233, "春正月戊戌，帝崩于玉堂前殿，年三岁", "永憙", 1, 1, 3),
       ("刘缵", "6", 265, "大将军梁冀潜行鸩弑，帝崩于玉堂前殿，年九岁", "本初", 1, 6, 9),
       ("刘志（桓帝）", "7", 260, "丁丑，帝崩于德阳前殿，年三十六", "永康", 1, 12, 36),
       ("刘宏（灵帝）", "8", 280, "丙辰，帝崩于南宫嘉德殿，年三十四", "中平", 6, 4, 34),
       ("刘协（献帝）", "9", 181, "魏青龙二年三月庚寅，山阳公薨", "青龙", 2, 3, None)]
def yr_h(y):
    return f"前{1 - y}年" if y <= 0 else f"{y}年"
CNUM = "〇一二三四五六七八九"
def zh(n):
    if n == 1: return "元"
    if n < 10: return CNUM[n]
    if n < 20: return "十" + (CNUM[n % 10] if n % 10 else "")
    return CNUM[n // 10] + "十" + (CNUM[n % 10] if n % 10 else "")
def zm(m):
    return "正" if m == 1 else ("十" + (CNUM[m - 10] if m > 10 else "") if m >= 10 else CNUM[m])
def block(v):
    y = v["y"]
    era_txt = f"{v['era']}{zh(v['n'])}年"
    calc = f"{v['era']}元年为{yr_h(ERA[v['era']])}，{era_txt}即{yr_h(y)}"
    if v.get("mo"):
        try:
            rng = month_range(ERA[v["era"]], v["n"], v["mo"][0], v["mo"][1], 1)
            calc += f"；{'闰' if v['mo'][1] else ''}{zm(v['mo'][0])}月合{yr_h(rng[0][0])}{rng[0][1]}月{rng[0][2]}日至{rng[1][1]}月{rng[1][2]}日"
            era_txt += f"{'闰' if v['mo'][1] else ''}{zm(v['mo'][0])}月"
        except Exception:
            pass
    if v.get("src") == "列传" and v.get("note"): calc += v["note"]
    yj = [f"{v['loc']}｜{v['sent'].rstrip('。')}"]
    if v.get("yloc") and not v["yloc"].startswith(v["loc"] + "｜"):
        yj.append(v["yloc"])
    out = {"卒": {"公元": yr_h(y), "原文纪年": era_txt, "推算": calc, "依据": yj}}
    if v.get("age"):
        b = y - v["age"] + 1
        out["生"] = {"公元": yr_h(b) + "？", "原文纪年": "", "推算": f"卒于{yr_h(y)}，时年{v['age']}，按虚岁上推", "依据": [f"{v['loc']}｜{v['sent'].rstrip('。')}"]}
    return out
def write(i, v):
    f = ROOT / rows[i]["file"]
    s = f.read_text(encoding="utf-8")
    h = s.split("\n---", 1)
    if "\n  卒: null" not in h[0] and "生卒: null" not in h[0]:
        return False
    bl = block(v)
    def dump(k):
        if k not in bl: return f"  {k}: null"
        txt = yaml.dump({k: bl[k]}, allow_unicode=True, sort_keys=False, width=1000)
        return "\n".join("  " + l for l in txt.rstrip().splitlines())
    if "生卒: null" in h[0]:
        new = "生卒:\n" + dump("生") + "\n" + dump("卒")
        h0 = h[0].replace("生卒: null", new, 1)
    else:
        h0 = h[0].replace("\n  卒: null", "\n" + dump("卒"), 1)
        if "生" in bl and "\n  生: null" in h0:
            h0 = h0.replace("\n  生: null", "\n" + dump("生"), 1)
    f.write_text(h0 + "\n---" + h[1], encoding="utf-8")
    return True

if __name__ == "__main__":
    a = scan_benji(); b = scan_liezhuan()
    for nm, j, pn, sent, era, n, mo, age in EMP:
        i = BYNM[nm]
        assert sent in juan_paras("后汉书", j)[pn - 1], (nm, sent)
        a[i] = dict(y=ERA[era] + n - 1, era=era, n=n, mo=(mo, False), loc=f"后汉书·{j}·{pn}", sent=sent, age=age)
    for i, v in b.items():
        v["src"] = "列传"
        if i in a and a[i]["y"] != v["y"]:
            a[i]["note"] = f"；列传作{v['era']}{v['n']}年（{yr_h(v['y'])}），二说不同，从本纪"
    merged = {**b, **a}
    if "--write" in sys.argv:
        n = sum(write(i, v) for i, v in merged.items() if i in targets or i in BYNM.values())
        print("写入", n)
    json.dump(dict(a=a, b=b), open("/tmp/f/sz.json", "w"), ensure_ascii=False)
    print("targets", len(targets), "本纪", len(a), "列传", len(b), "合计", len(set(a) | set(b)))
