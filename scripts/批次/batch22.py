"""史记卷18 高祖功臣侯者年表：逐国为历代侯立传。

  · 首封之侯已有本传（世家、列传）者，人物表登记“待立传”，到本传卷再写；
  · 已立传者（多见于本纪）补入表格互见；
  · 其余首封之侯及嗣侯在此立传：正文取其侯功及在位期间各栏表格，并收史记他卷所载事；
  · 卒年：嗣侯元年之前一年（前侯有谥、非因罪绝而复封者），或表中明言“薨”之年；
  · 品评：表中所载谋反、杀人、禽兽行者恶贼，奸、受赇、谩罪等小人（行事推断），余皆普通。
"""
import re, sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from corpus import juan_paras, ROOT
from lizhuan import S, P, H, mark_built
from stubkit import W, L, ID, load_ids, built, dz
from houbiao import year_of
from addhx import add
import hz18

T = juan_paras("史记", "18")
HAN = juan_paras("汉书", "16")
ROSTER = "史记/_高祖功臣侯者年表人物表.tsv"
COLS = ["国名", "侯功", "高祖", "孝惠", "高后", "孝文", "孝景", "孝武", "侯第"]
BARE = re.compile(r"^[元一二三四五六七八九十百。]*$")
NT = str.maketrans({"矦": "侯", "亖": "四", "髙": "高", "竒": "奇"})

# ---------- 人物表 ----------
load_ids()
rows = [("SJ007-085", "审食其", "辟阳侯", "立传于此（卷9时漏写）")]
k = 0
for r in hz18.out:
    for p in r["人"]:
        if p["处理"] == "新":
            k += 1
            p["id"] = f"SJ018-{k:03d}"
            rows.append((p["id"], p["文件"], f"{r['国']}{p['谥']}侯", "首封" if p is r["人"][0] or (r["段"] == 52 and p["full"] == "疵") else "嗣侯"))
        elif p["处理"] == "待":
            if p["full"] == "审食其":
                continue
            k += 1
            p["id"] = ID.get(p["文件"]) or ID.get({"王陵": "王陵（汉）", "张仓": "张苍", "周惞": "周緤"}.get(p["full"], p["full"])) or f"SJ018-{k:03d}"
            rows.append((p["id"], {"王陵": "王陵（汉）", "张仓": "张苍", "周惞": "周緤"}.get(p["full"], p["full"]), f"{r['国']}{p['谥']}侯", p["备注"]))
load_ids()
with open(ROOT / "人物" / ROSTER, "w", encoding="utf-8") as f:
    f.write("编号\t正名\t本卷称谓\t备注\t状态\t文件\n")
    seen = set()
    for i, n, c, b in rows:
        if n in seen:
            continue
        seen.add(n)
        f.write(f"{i}\t{n}\t{c}\t{b}\t待立传\t\n")
load_ids(ROSTER)


def cell(pn, k):
    return L("史记", "18", pn, T[pn - 1].split("｜")[k])


def colno(col):
    return COLS.index(col)


def sentences(text):
    return [s for s in re.split(r"(?<=。)", text) if s.strip("。")]


EVT = ("坐", "罪", "薨", "反", "国除", "绝", "免", "夺", "诛", "受", "自杀", "死", "谩", "弃市")


def events(p, pn, c0, c1, last):
    """该侯在位诸栏中关于本人的纪事句（末代侯国除之句无名者亦收）"""
    out = []
    g = p["full"][2:] if p["full"][:2] in ("夏侯", "公孙", "公上", "单父", "昭涉", "司马", "申屠", "阳成") else p["full"][1:] if len(p["full"]) > 1 else p["full"]
    keys = {p["full"], p["名"]} if len(p["名"]) > 1 else {p["full"]}
    keys |= {x + y for x in {g, p["名"]} for y in ("坐", "反", "有罪", "薨", "受", "为")} | {"侯" + x for x in {g, p["名"]}}
    for k in range(c0, c1 + 1):
        for s in sentences(T[pn - 1].split("｜")[k]):
            if (any(t in s for t in keys) or (last and k == c1 and not out and "国除" in s)) and any(e in s for e in EVT):
                out.append((k, s))
    return out


def judge(evs):
    for k, s in evs:
        if re.search(r"谋反|坐反|反，国除|禽兽|杀人|贼杀|谋杀|坐杀|略人|祝诅|咒诅|伤人二旬内死|姊妹奸|与姊奸|与女弟奸", s):
            return "恶贼", s, k
    for k, s in evs:
        if re.search(r"奸|受赇|行赇|谩|诈|受淮南王财物|盗|伤人|与淮南王女陵通|争财|枉法|不偿人责|铸白金|买塞外禁物|请求吏|不法|擅繇|听谒|不以实|篡死罪|遗淮南书", s):
            return "小人", s, k
    return None


def han_row(r):
    """汉书功臣表中对应的一行（首封者姓名或国名须相合）"""
    f = r["人"][0]["full"]
    best = None
    for n, x in enumerate(HAN, 1):
        c = x.split("｜")
        if len(c) < 6:
            continue
        c0 = c[0].translate(NT)
        m = re.match(re.escape(r["国"]) + r"([^侯]{0,3})侯(.+)$", c0)
        if m and (set(m.group(2)) & set(f) or f in ("襄",)):
            best = (n, c[0], m.group(2))
            break
    return best


EXTRA = {  # 史记他卷所载（按时间插在受封之后）
    (12, "薛泽"): [S("史记", "108", 12, "天子议置相，欲用安国", "乃更以平棘侯薛泽为丞相")],
    (38, "庄青翟"): [S("史记", "107", 9, "窦太后大怒，乃罢逐赵绾、王臧等"), S("史记", "107", 10, "建元六年，窦太后崩，丞相昌、御史大夫青翟坐丧事不办，免"),
                    S("史记", "122", 23, "会人有盗发孝文园瘗钱"), S("史记", "122", 25, "丞相青翟自杀")],
    (81, "许昌"): [S("史记", "107", 9, "窦太后大怒，乃罢逐赵绾、王臧等"), S("史记", "107", 10, "建元六年，窦太后崩，丞相昌、御史大夫青翟坐丧事不办，免")],
    (24, "灌何"): [S("史记", "107", 13, "吴楚反时，颍阴侯灌何为将军")],
    (31, "周灶"): [S("史记", "110", 25, "而拜昌侯卢卿为上郡将军")],
    (96, "卢卿"): [S("史记", "110", 25, "而拜昌侯卢卿为上郡将军")],
    (95, "魏选"): [S("史记", "110", 25, "而拜昌侯卢卿为上郡将军")],
}
HUXIAN = {(12, "薛泽"): [S("史记", "96", 20, "及今上时")], (38, "庄青翟"): [S("史记", "96", 20, "及今上时")], (81, "许昌"): [S("史记", "96", 20, "及今上时")]}
YI = {(95, "魏选"): "匈奴列传作“宁侯魏遫”，汉书作“魏遬”",
      (39, "傅胡害"): "史记表作“齐侯吕”，姓名据汉书功臣表补", (46, "耏跖"): "史记表作“侯昭”，姓名据汉书功臣表补",
      (74, "其石"): "史记表作“齐哀侯”，失其名，姓名据汉书功臣表补", (78, "林挚"): "史记表作“懿侯执”，姓据汉书功臣表补",
      (126, "秘彭祖"): "史记表作“敬侯彭祖”，姓据汉书功臣表补", (140, "奚意"): "史记表作“定侯意”，姓据汉书功臣表补",
      (145, "革朱"): "史记表作“靖侯赤”，汉书功臣表作“端侯革朱”，姓名据汉书补"}
NAMEALT = {(95, "魏选"): ["魏遫", "魏遬"], (38, "庄青翟"): ["青翟"], (81, "许昌"): ["柏至侯许昌"], (12, "薛泽"): ["平棘侯薛泽"]}

n_new = n_hx = 0
for r in hz18.out:
    pn, guo, ppl = r["段"], r["国"], r["人"]
    c = T[pn - 1].split("｜")
    hr = han_row(r)
    for i, p in enumerate(ppl):
        first = i == 0 or (pn == 52)
        c0 = p["格号"] if p["格号"] >= 2 else 2
        nxt = next((q for q in ppl[i + 1:] if q["元年"]), None) if pn != 52 or p["full"] != "奚涓" else None
        c1 = nxt["格号"] if nxt else len(c) - 2
        span = [k for k in range(c0, c1 + 1) if not BARE.match(c[k])]
        locs = ([cell(pn, 1)] if i == 0 or (pn == 52 and p["full"] == "奚涓") else []) + [cell(pn, k) for k in span]
        if pn == 52 and p["full"] == "奚涓":
            locs = [cell(pn, 1)]
        if p["处理"] == "已有":
            n_hx += add(p["文件"], *locs)
            continue
        if p["处理"] == "待":
            continue
        # 卒年
        evs = events(p, pn, c0, c1, nxt is None)
        if not p["谥"]:
            p["谥"] = next((q["谥"] for q in p.get("复", []) if q["谥"]), "")
        die = None
        for k, s in evs:
            m = re.match(r"([^，]*?年)[^，]*，[^，]*?薨", s)
            if "薨" in s and m:
                y = year_of(COLS[k], m.group(1))
                if y:
                    die = dz(y, m.group(1), f"表中{COLS[k]}栏“{s.rstrip('。')}”", L("史记", "18", pn, c[k]))
        if not die and nxt and nxt["元年"] and p["谥"] and not any(re.search(r"罪|免|绝|夺|反", s) for _, s in evs) \
                and not nxt["称"].startswith(("封", "复封")):
            y = nxt["元年"] + 1
            die = dz(y, f"{nxt['栏']}{nxt['元年文'] or ''}嗣侯元年之前一年", f"表中{nxt['栏']}栏“{nxt['元年文']}，{nxt['称']}元年”，嗣侯元年为前{nxt['元年']}年，则{p['full']}卒于前一年",
                     L("史记", "18", pn, c[nxt["格号"]]))
        pj = judge(evs)
        meta = dict(别称=sorted({f"{guo}侯", f"{guo}{p['谥']}侯"} | set(NAMEALT.get((pn, p["full"]), []))), 身份="臣属", 品评="普通", 品评依据类型="无")
        if p["文件"] != p["full"]:
            meta["姓名"] = p["full"]
        if first and p["full"] != "疵":
            meta["身份"] = "将领" if re.search(r"将|击|都尉|骑|卒|执盾", c[1]) else "臣属"
            meta["备注"] = f"高祖功臣，封{guo}侯" + (f"，谥{p['谥']}" if p["谥"] else "") + (f"；位次第{c[-1].strip()}" if c[-1].strip() else "")
        elif p["full"] == "疵":
            meta["身份"] = "妇女"
            meta["备注"] = f"奚涓之母；涓死事，以母代为{guo}侯"
        else:
            prev = ppl[i - 1]["full"]
            rel = re.match(r"^(?:复)?封(.+?)(子|孙|曾孙|弟)", p["称"])
            meta["备注"] = (f"{rel.group(1)}之{rel.group(2)}，" if rel else "") + f"继{prev}为{guo}侯" + (f"，谥{p['谥']}" if p["谥"] and p["谥"] != "今" else "")
        if evs:
            meta["备注"] += "；" + evs[-1][1].rstrip("。")
        if die:
            meta["生卒"] = {"生": None, "卒": die}
        if (pn, p["full"]) in YI:
            meta["异文"] = YI[(pn, p["full"])]
        if first and hr and hr[2] != p["full"] and p["full"] not in ("疵",) and (pn, p["full"]) not in YI:
            meta["异文"] = (meta.get("异文", "") + "；" if meta.get("异文") else "") + f"汉书功臣表作“{hr[1]}”"
        meta["检索词"] = [p["full"]] if len(p["full"]) >= 2 else [f"{guo}侯"]
        pp = []
        if pj:
            meta.update(品评=pj[0], 品评依据类型="行事推断", 推断理由=pj[1].rstrip("。"))
            pp = [L("史记", "18", pn, c[pj[2]])]
        main = locs[:2] + EXTRA.get((pn, p["full"]), []) + locs[2:]
        hx = HUXIAN.get((pn, p["full"]), []) + ([L("汉书", "16", hr[0], hr[1])] if hr and first else [])
        y0 = p["元年"] or 201
        jd = "秦汉之际—西汉初" if first else "西汉初" if y0 >= 180 else "西汉文景时" if y0 >= 141 else "西汉武帝时"
        W(p["文件"], meta, main=main, pingping=pp, huxian=hx, 时代=jd, scan_note="侯者年表中人，他书多仅见汉书功臣表")
        n_new += 1

# ---------- 审食其 ----------
s9 = lambda pn, a, b=None: S("史记", "9", pn, a, b)
W("审食其", dict(别称=["辟阳侯", "辟阳幽侯", "食其", "左丞相食其", "帝太傅食其"], 籍贯="沛", 身份="臣属", 品评="小人", 品评依据类型="史家叙评",
    备注="沛人；以舍人侍吕后，从太公、吕后为楚所质；封辟阳侯，得幸吕太后，为左丞相、帝太傅；诸吕诛而独全；孝文三年为淮南厉王所椎杀",
    生卒={"生": None, "卒": dz(177, "孝文三年", "孝文元年为前179年，三年为前177年；本纪系于三年四月之后，侯者年表孝文栏“三。二十。四年，侯平元年”",
                              S("史记", "10", 20, "淮南王长与从者魏敬杀辟阳侯审食其"), cell(66, 5))},
    检索词=["审食其", "辟阳侯"]),
  main=[H("侍吕后"), S("史记", "56", 22, "食其亦沛人", "食其以舍人侍吕后"), S("史记", "7", 26, "审食其从太公、吕后闲行"),
        H("封辟阳侯"), cell(66, 1), cell(66, 2), S("史记", "118", 2, "厉王母弟赵兼因辟阳侯言吕后", "辟阳侯不彊争"),
        S("史记", "93", 12, "上又使辟阳侯审食其、御史大夫赵尧往迎燕王", "上益怒"),
        H("高帝崩，谋诛诸将"), S("史记", "8", 87, "吕后与审食其谋曰", "乃以丁未发丧，大赦天下"),
        H("得幸吕太后"), P("史记", "97", 18), P("史记", "97", 19),
        H("为左丞相"), s9(8, "迺以左丞相平为右丞相，以辟阳侯审食其为左丞相", "公卿皆因而决事"), s9(22, "高后已葬，以左丞相审食其为帝太傅"),
        s9(27, "左丞相食其免"), s9(30, "壬戌，以帝太傅食其复为左丞相"), P("史记", "97", 20),
        H("为淮南厉王所杀"), S("史记", "118", 3, "厉王有材力，力能扛鼎", "谨伏阙下请罪"), cell(66, 5), cell(66, 6)],
  houshi=[S("史记", "118", 24, "是时故辟阳侯孙审卿善丞相公孙弘", "深穷治其狱")],
  pingping=[S("史记", "97", 18, "辟阳侯行不正，得幸吕太后"), S("史记", "118", 3, "臣谨为天下诛贼臣辟阳侯，报母之仇")],
  huxian=[S("史记", "56", 21, "陵之免丞相，吕太后乃徙平为右丞相，以辟阳侯审食其为左丞相"), S("史记", "56", 24, "审食其免相"),
          S("史记", "10", 20, "淮南王长与从者魏敬杀辟阳侯审食其"), S("史记", "97", 21, "孝文帝时，淮南厉王杀辟阳侯，以诸吕故")],
  时代="秦汉之际—西汉初")

mark_built(ROSTER, built)
for r in ("史记/_吕太后本纪人物表.tsv", "史记/_项羽本纪人物表.tsv", "史记/_高祖本纪人物表.tsv"):
    mark_built(r, built)
print("立传", n_new + 1, "人；补互见", n_hx, "条")
