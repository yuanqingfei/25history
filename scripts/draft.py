"""立传半自动流程：每卷先出草稿，人工审定后再写传。

  python3 scripts/draft.py 名单 史记 6      # 列出本卷人名候选 → 草稿/史记006_候选.tsv
  python3 scripts/draft.py 编号 史记 6      # 按审定后的候选表编号 → 人物/史记/_<篇名>人物表.tsv
  python3 scripts/draft.py 传稿 史记 6      # 为待立传者生成写传脚本草稿 → 草稿/史记006_传稿.py
  python3 scripts/draft.py 世系 史记 6      # 列出“某卒，子某立”一类世系句，供起家族图

候选表的“处理”一栏由人工填写：
  立传   本卷立传（新编号，或沿用前卷编号）
  待     本传在后面的卷，只编号，不立传
  群体   群体、氏族，不立传
  删     不是人名（地名、官名、误切等）
程序预填的“处理”只是建议。

候选来源（“来源”栏）：
  已知   已编号人物的姓名、别称
  人表   汉书古今人表中的名字
  句式   “子某立”“将军某”“某曰”等句式
  分词   jieba 分词标为人名者（噪声较多，需审）
"""
import collections, csv, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from corpus import ROOT, juan_paras, juan_list   # noqa: E402

DRAFT = ROOT / "草稿"
HAN = r"[一-鿿\U00020000-\U0003134f]"
STOP = set("""诸侯 宗庙 太后 诸生 诸公子 秦军 后嗣 仁义 万世 公卿 郎中 帝王 侯王 牛马 诸子 宾客 天下 百姓 将军 丞相 大夫 群臣 左右 夫人 太子
天子 陛下 寡人 先王 先帝 圣人 君子 小人 闻之 弗许 盛德 安危 从军 少恩 毋爱 万岁 皇帝 始皇 二世 王冠 秦王 赵王 齐王 魏王 燕王 楚王 韩王 荆王
吏民 黔首 博士 方士 卒史 使者 父老 宗室 大臣 丞相府 皇后 公子 王子 王孙 世子 社稷 宗族""".split())
TITLES = "将军|丞相|左丞相|右丞相|大夫|太尉|御史大夫|郎中令|中车府令|客卿|庶长|大庶长|五大夫|博士|太史|内史|假守|都尉|校尉|长史|司马|令|守|尉"
SURNAME1 = set("""赵钱孙李周吴郑王冯陈褚卫蒋沈韩杨朱秦尤许何吕施张孔曹严华金魏陶姜戚谢邹喻柏窦章云苏潘葛奚范彭郎鲁韦昌马苗凤花方俞任袁柳酆鲍史唐
费廉岑薛雷贺倪汤滕殷罗毕郝邬安常乐于时傅皮卞齐康伍余元卜顾孟平黄和穆萧尹姚邵湛汪祁毛禹狄米贝明臧计伏成戴谈宋茅庞熊纪舒屈项祝董梁杜阮蓝闵席季麻强贾路娄危江童颜郭梅盛林
刁钟徐邱骆高夏蔡田樊胡凌霍虞万支柯昝管卢莫经房裘缪干解应宗丁宣贲邓郁单杭洪包诸左石崔吉钮龚程嵇邢滑裴陆荣翁荀羊於惠甄曲家封芮羿储靳汲邴糜松井段富巫乌焦巴弓牧隗山谷车侯宓蓬全郗班仰秋仲伊宫
宁仇栾暴甘钭厉戎祖武符刘景詹束龙叶幸司韶郜黎蓟薄印宿白怀蒲邰从鄂索咸籍赖卓蔺屠蒙池乔阴胥能苍双闻莘党翟谭贡劳逄姬申扶堵冉宰郦雍却璩桑桂濮牛寿通边扈燕冀郏浦尚农温别庄晏柴瞿阎充慕连茹习宦艾鱼容向古易慎戈廖庾终暨居衡步都耿满弘匡国文寇广禄阙东欧殳沃利蔚越夔隆师巩厍聂晁勾敖融冷訾辛阚那简饶空曾毋沙乜养鞠须丰巢关蒯相查后荆红游竺权逯盖益桓公""")
SURNAME2 = set("司马 上官 欧阳 夏侯 诸葛 东方 皇甫 尉迟 公羊 澹台 公冶 宗政 濮阳 淳于 单于 太叔 申屠 公孙 仲孙 轩辕 令狐 钟离 宇文 长孙 慕容 鲜于 闾丘 司徒 司空 亓官 司寇 子车 颛孙 端木 巫马 公西 漆雕 乐正 壤驷 公良 拓跋 夹谷 宰父 谷梁 段干 百里 东郭 南门 呼延 羊舌 微生 梁丘 左丘 东门 西门 南宫 第五 公子 王孙".split())
FUNC = set("之者也乃曰以于而其所为与及今亦遂则因且又皆已将使令自从至得不无有是此彼何焉矣哉乎兮诸所曰等闻谓言请")
TITLES = "将军|丞相|左丞相|右丞相|太尉|御史大夫|郎中令|中车府令|客卿|庶长|大庶长|五大夫|内史|假守|都尉|校尉|长史|上卿|上将军|大将军|相国"
PATTERNS = [
    re.compile(rf"(?:子|弟|兄|孙|太子)({HAN}{{1,2}})(?:立|代立|嗣)"),
    re.compile(rf"(?:{TITLES})({HAN}{{2,3}}?)(?=[，。、攻将击伐曰与])"),
    re.compile(rf"({HAN}{{2}})(?:君|侯)(?=[，。、为与以])"),
]


def plausible(nm):
    """像不像人名：有姓氏开头、末字非虚词。"""
    if len(nm) < 2 or nm[-1] in FUNC or any(c in FUNC for c in nm[1:]):
        return False
    return nm[0] in SURNAME1 or nm[:2] in SURNAME2


def book_code(book):
    for ln in (ROOT / "scripts" / "books.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        c = ln.split("\t")
        if c[1] == book:
            return c[0]
    raise KeyError(book)


def known():
    """已编号人物：名 → (编号, 状态, 文件, 正名)"""
    import yaml
    out = {}
    for t in (ROOT / "人物").rglob("_*人物表.tsv"):
        for ln in t.read_text(encoding="utf-8").splitlines()[1:]:
            if ln.startswith("#") or "\t" not in ln:
                continue
            c = ln.split("\t") + [""] * 6
            for nm in {c[1], c[1].split("（")[0], c[2]}:
                if nm and nm != "—" and c[0].startswith(("SJ", "HS")):
                    out.setdefault(nm, (c[0], c[4], c[5], c[1]))
    for p in (ROOT / "人物").rglob("*.md"):
        t = p.read_text(encoding="utf-8")
        if not t.startswith("---"):
            continue
        m = yaml.safe_load(t.split("---", 2)[1]) or {}
        for nm in [m.get("姓名")] + list(m.get("别称") or []):
            if nm and len(nm) >= 2 and m.get("id"):
                out.setdefault(nm, (m["id"], "已立传", str(p.relative_to(ROOT / "人物")), m.get("姓名")))
    return out


def gujin_names():
    from gujin import table
    out = {}
    for cell, g, pn in table():
        nm = re.sub(r"[（(].*?[)）]", "", cell).strip()
        if len(nm) >= 2:
            out.setdefault(nm, (g, pn))
    return out


def all_text(book):
    return [(j, i, p) for j, _, ps in juan_list(book) for i, p in enumerate(ps, 1)]


def cmd_names(book, juan):
    import jieba, jieba.posseg as pg
    jieba.setLogLevel(60)
    paras = juan_paras(book, juan)
    K, GJ = known(), gujin_names()
    found = collections.OrderedDict()

    def add(nm, src, pn, ctx):
        if nm in STOP or len(nm) < 1 or re.search(r"[，。、；：“”！？]", nm):
            return
        f = found.setdefault(nm, {"src": set(), "pn": pn, "n": 0, "ctx": ctx})
        f["src"].add(src)

    for pn, p in enumerate(paras, 1):
        if pn == 1:
            continue
        masked = p
        for nm in sorted(list(K) + list(GJ), key=len, reverse=True):   # 长名优先，命中后遮住，免得短名再命中
            if len(nm) >= 2 and nm in masked:
                i = masked.find(nm)
                add(nm, "已知" if nm in K else "人表", pn, p[max(0, i - 12):i + len(nm) + 12])
                masked = masked.replace(nm, "□" * len(nm))
        for rx in PATTERNS:
            for m in rx.finditer(p):
                if m.group(1)[-1] not in FUNC:
                    add(m.group(1) + ("君" if rx is PATTERNS[2] and m.group(0).endswith("君") else "侯" if rx is PATTERNS[2] else ""),
                        "句式", pn, p[max(0, m.start() - 10):m.end() + 10])
        for w in pg.cut(p):
            if w.flag == "nr" and 2 <= len(w.word) <= 4 and plausible(w.word):
                i = p.find(w.word)
                add(w.word, "分词", pn, p[max(0, i - 12):i + len(w.word) + 12])
    # 去掉被更长候选完全包含、且从不单独出现的短名
    names = list(found)
    for nm in names:
        if any(nm != o and nm in o for o in names) and all(
                nm not in p.replace(o, "") for o in names if nm in o and o != nm for p in paras):
            found[nm]["src"].add("含于长名")
    sj = all_text("史记")
    try:
        hs = all_text("汉书")
    except Exception:
        hs = []
    rows = []
    for nm, f in found.items():
        f["n"] = sum(p.count(nm) for p in paras)
        if f["n"] == 0:
            continue
        other = sum(1 for j, i, p in sj if j != juan and nm in p)
        hsn = sum(1 for j, i, p in hs if nm in p)
        k = K.get(nm)
        state = f"{k[0]} {k[1]}" if k else "新"
        g = GJ.get(nm)
        guess = ("删" if "含于长名" in f["src"] else
                 "立传" if (k and k[1] != "已立传") or (not k and (f["src"] & {"已知", "人表", "句式"})) else
                 "已立传" if k else "审")
        rows.append([nm, guess, f["n"], f["pn"], "、".join(sorted(f["src"])), state,
                     f"{g[0]}·20·{g[1]}" if g else "", other, hsn, f["ctx"]])
    rows.sort(key=lambda r: (r[3], -r[2]))
    DRAFT.mkdir(exist_ok=True)
    out = DRAFT / f"{book}{int(re.match(r'\d+', juan).group()):03d}{re.sub(r'^\d+', '', juan)}_候选.tsv"
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["名", "处理", "本卷次数", "首见段", "来源", "状态", "古今人表", "史记他卷段数", "汉书段数", "例句", "正名", "备注"])
        w.writerows(rows)
    print(f"候选 {len(rows)} 个 → {out.relative_to(ROOT)}")


def roster_path(book, juan):
    for j, title, _ in juan_list(book):
        if j == juan:
            nm = re.sub(r"第.*$", "", title)
            return ROOT / "人物" / book / f"_{nm}人物表.tsv"
    raise KeyError(juan)


def cmd_ids(book, juan):
    src = DRAFT / f"{book}{int(re.match(r'\d+', juan).group()):03d}{re.sub(r'^\d+', '', juan)}_候选.tsv"
    rows = list(csv.DictReader(src.open(encoding="utf-8"), delimiter="\t"))
    code = book_code(book)
    rp = roster_path(book, juan)
    old = {}
    if rp.exists():
        for ln in rp.read_text(encoding="utf-8").splitlines()[1:]:
            if "\t" in ln and not ln.startswith("#"):
                c = ln.split("\t"); old[c[1]] = ln
    n = len([1 for k in old if old[k].startswith(code)])
    out = ["编号\t正名\t本卷称谓\t备注\t状态\t文件"] + list(old.values())
    seen = []
    for r in rows:
        if r["处理"] not in ("立传", "待", "群体"):
            continue
        nm = r.get("正名") or r["名"]
        if nm in old or r["状态"] != "新":
            if r["状态"] != "新":
                seen.append(f"{nm} {r['状态'].split()[0]}")
            continue
        if r["处理"] == "群体":
            out.append(f"—\t{nm}\t{r['名']}\t{r.get('备注', '')}\t群体不立传\t"); continue
        n += 1
        st = "待立传" if r["处理"] in ("立传", "待") else ""
        note = r.get("备注", "") + ("" if r["处理"] == "立传" else "（本传在后卷）")
        out.append(f"{code}{int(re.sub(r'\\D', '', juan)):03d}-{n:03d}\t{nm}\t{r['名']}\t{note}\t{st}\t")
    if seen:
        out.append("# 本卷亦见前卷已编号者：" + "、".join(seen))
    rp.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"人物表 → {rp.relative_to(ROOT)}（新编号至 {n}）")


def cmd_stub(book, juan):
    """为人物表中“待立传”者生成写传脚本草稿。"""
    from gujin import lookup
    from scan import sentence
    rp = roster_path(book, juan)
    K = known()
    paras = juan_paras(book, juan)
    sj = all_text("史记")
    lines = ['import sys; sys.path.insert(0, "scripts")',
             "from lizhuan import S, P, write_person, mark_built",
             "from stubkit import *   # L, G, GJ, NB, dz, die, W, built",
             f'ROSTER = "{rp.relative_to(ROOT / "人物")}"', "load_ids(ROSTER)", ""]
    for ln in rp.read_text(encoding="utf-8").splitlines()[1:]:
        if ln.startswith("#") or "\t" not in ln:
            continue
        c = ln.split("\t") + [""] * 6
        if c[4] != "待立传" or re.search(r"本传在|立传于|本纪在", c[3]):
            continue
        nm = c[1]
        keys = sorted({nm.split("（")[0], *re.split("[、，,]", c[2])} - {""}, key=len, reverse=True)
        keys = [k for k in keys if len(k) >= 2] or keys
        main, others = [], []
        for pn, p in enumerate(paras, 1):
            for k in keys:
                if k in p:
                    main.append(f'S("{book}","{juan}",{pn},"{k}")'); break
        for j, pn, p in sj:
            if j != juan and any(k in p for k in keys if len(k) >= 2):
                k = next(k for k in keys if k in p)
                i = p.find(k)
                a, b = sentence(p, i, i + len(k))
                others.append(f'#   S("史记","{j}",{pn},"{k}")  …{p[a:b][:50]}')
        g = lookup([nm.split("（")[0]])
        gj = [f'#   GJ("{x[2]}", {x[3].split("·")[2].split("｜")[0]}, "{x[1]}")' for x in g if x[1] == nm.split("（")[0] or len(x[1]) <= len(nm) + 2]
        lines += [f"# —— {nm}（{c[0]}）{c[3]}",
                  *(gj or ["#   古今人表：无"]),
                  f'W("{nm}", dict(身份="?", 品评="普通", 品评依据类型="无", 备注="{c[3]}", 检索词={keys!r}),',
                  f"  main=[{', '.join(main)}],",
                  "  pingping=[], huxian=[])",
                  *(["#   他卷所见（择要移入 main 或 huxian）："] + others[:25] if others else []), ""]
    lines.append("mark_built(ROSTER, built); print('写入', len(built), '人')")
    DRAFT.mkdir(exist_ok=True)
    out = DRAFT / f"{book}{int(re.sub(r'\\D', '', juan)):03d}_传稿.py"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"传稿 → {out.relative_to(ROOT)}")


def cmd_lineage(book, juan):
    rx = re.compile(rf"({HAN}{{1,4}}?)(?:卒|崩|薨|死)，(?:立)?(?:其)?(子|弟|太子|长子|少子|孙)({HAN}{{1,4}}?)(?:立|代立)")
    for pn, p in enumerate(juan_paras(book, juan), 1):
        for m in rx.finditer(p):
            print(f"{book}·{juan}·{pn}\t{m.group(1)} →{m.group(2)}→ {m.group(3)}\t{m.group(0)}")


if __name__ == "__main__":
    cmd, book, juan = sys.argv[1], sys.argv[2], sys.argv[3]
    {"名单": cmd_names, "编号": cmd_ids, "传稿": cmd_stub, "世系": cmd_lineage}[cmd](book, juan)
