"""家族分类表补“时期”一列并重分两晋家族类别（2026-12-25 用户指出两晋家族多落入“其他”、无皇室宗室）。一次性脚本。
时期：起讫只在一段者照旧；自东汉、三国延及晋者，主要出晋书（成员编号半数以上为晋书新编）者归两晋；其余看成员“时代”所涉各段，取人数最多的一段（平手取晚），写死在表中。"""
import re, sys, collections
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / "scripts"))
import build_site as b
P = {}
for f in (R / "人物").rglob("*.md"):
    t = f.read_text("utf-8")[:3000]; i = re.search(r"^id: (\S+)", t, re.M); e = re.search(r"^时代: *(.*)$", t, re.M)
    if i: P[i[1]] = e[1].strip() if e else ""
def segs(p):
    r = set()
    if re.search("东汉|建武|汉魏", p): r.add("东汉")
    if "三国" in p: r.add("三国")
    if "晋" in p or b.period(p) in ("十六国", "南北朝"): r.add("两晋南北朝")
    return r
S = {
 "皇室宗室": "司马（河内温）",
 "十六国及割据诸国": "刘（匈奴·刘元海） 石（上党武乡·石勒） 苻（略阳临渭·氐） 姚（南安赤亭·羌） 慕容（昌黎棘城·鲜卑） 乞伏（陇西·鲜卑） 秃发（河西·鲜卑） 沮渠（临松·卢水胡） 赫连（朔方·匈奴） 冯（长乐信都·冯跋） 张（安定乌氏·张轨） 李（巴西宕渠·李特） 李（陇西狄道·李玄盛） 吕（略阳·氐） 高（高句丽·慕容云） 冉（魏郡内黄·冉闵） 杨（略阳清水·仇池） 翟（丁零·翟斌） 谯（巴西南充·谯纵） 拓跋（代·鲜卑）",
 "外戚": "杨（弘农华阴·杨文宗） 虞（济阳外黄·虞豫） 褚（河南阳翟） 庾（颍川鄢陵） 谢（谢玖） 赵（武帝充华赵粲）",
 "群雄与异姓王": "张（义阳蛮·张昌） 杜（蜀郡成都·杜弢） 陈（庐江·陈敏） 王（东莱·王弥） 苏（长广掖·苏峻）",
 "四夷": "吐谷浑（河西·鲜卑） 段（辽西·鲜卑） 龙（焉耆） 范（林邑） 乌（乙弗鲜卑·乌地延） 斛律（蝚蠕） 彭（安定卢水胡·彭荡仲） 越质（平襄·鲜卑） 曹（匈奴·曹毂）",
 "士民": "翟（寻阳·翟汤） 郭（武昌·郭翻） 戴（谯国·戴逵） 龚（武陵汉寿·龚玄之） 桑（魏郡黎阳·桑虞） 刘（济南东平·刘兆） 宋（清河·宋士宗） 鸠摩（天竺·鸠摩罗什） 邵（殿中帐吏·邵广） 左（齐国临淄·左思）",
}
CAT = {}
for k, v in S.items():
    for n in v.split():
        assert (R / "家族" / f"{n}.md").exists(), n
        CAT[n] = k
F = R / "docs" / "家族分类.tsv"; L = F.read_text("utf-8").splitlines(); out = []; mv = collections.Counter(); have = set(); seen = set()
for l in L:
    c = l.split("\t")
    if l.startswith("#") or len(c) < 2: out.append(l); continue
    if c[0] == "家族": out.append("家族\t类别\t时期" + "".join("\t" + x for x in c[2:])); continue
    p = R / "家族" / f"{c[0]}.md"
    if not p.exists(): print("表有文件无", c[0]); out.append(l); continue
    have.add(c[0]); t = p.read_text("utf-8"); e = re.search(r"^时代: *(.*)$", t, re.M)[1]
    old = b.fam_era(e)[0]; g = old
    ids = re.findall(r"^- id: (\S+)", t, re.M)
    if old == "其他" or old in ("东汉", "三国") and "晋" in e:
        n = collections.Counter(x for i in ids for x in segs(P.get(i, "")))
        g = "两晋南北朝" if sum(i.startswith("JS") for i in ids) * 2 >= len(ids) else max(n, key=lambda x: (n[x], ["东汉", "三国", "两晋南北朝"].index(x)))
    if c[0] in seen: continue
    seen.add(c[0])
    if g == "其他": print("仍其他", c[0], e)
    if g != old:
        mv[old + "→" + g] += 1
        if g != "两晋南北朝" or old == "西汉": print(old, "→", g, c[0], e)
    out.append("\t".join([c[0], CAT.get(c[0], c[1]), g] + c[2:]))
F.write_text("\n".join(out) + "\n", "utf-8"); print(mv); print("缺登记", [n.stem for n in (R / "家族").glob("*.md") if n.stem not in have][:20])
# 逐条改定
FIX = {"吕（略阳·氐）": ("十六国及割据诸国", "两晋南北朝"), "东汉（刘氏）": ("皇室宗室", "东汉"), "南单于（居车儿）": ("四夷", "东汉"),
       "延（莎车王·延）": ("四夷", "东汉"), "公孙（扶风茂陵·公孙仁）": ("群雄与异姓王", "东汉")}     # 末一条为公孙述家
L = F.read_text("utf-8").splitlines()
F.write_text("\n".join("\t".join((l.split("\t")[0], *FIX[l.split("\t")[0]])) if l.split("\t")[0] in FIX else l for l in L) + "\n", "utf-8")
