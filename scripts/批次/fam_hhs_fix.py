"""fam_hhs.py 建族后的人工修正（2026-12-23 复核）：合并被拆开的同族、补跨族连接、改名（补郡望或封号）。
在 fam_hhs.py、fam_hhs_yiju.py 之后运行。"""
import re, sys, yaml, glob
sys.path.insert(0, "scripts")
from corpus import ROOT, juan_paras
F = ROOT / "家族"
ID = {}
for t in glob.glob(str(ROOT / "人物/*/_*人物表.tsv")):
    for l in open(t, encoding="utf-8").read().splitlines()[1:]:
        c = l.split("\t")
        if len(c) > 1 and c[0]: ID.setdefault(c[1], c[0])
def L(j, pn, t):
    assert t in juan_paras("后汉书", j)[pn - 1], (j, pn, t)
    return f"后汉书·{j}·{pn}｜{t}"
def load(n):
    txt = (F / f"{n}.md").read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", txt, re.S)
    return yaml.safe_load(m.group(1)), txt[m.end():]
def save(n, y, body):
    (F / f"{n}.md").write_text("---\n" + yaml.dump(y, allow_unicode=True, sort_keys=False, width=1000) + "---\n" + body, encoding="utf-8")
def mem(y, nm):
    return next(m for m in y["成员"] if m["姓名"] == nm)
CAT = (ROOT / "docs/家族分类.tsv")
def cat_rename(a, b=None):
    s = CAT.read_text(encoding="utf-8").splitlines()
    out = []
    for l in s:
        if l.split("\t")[0] == a:
            if b: out.append(b + "\t" + l.split("\t")[1])
        else: out.append(l)
    CAT.write_text("\n".join(out) + "\n", encoding="utf-8")
def merge(src, dst, anchor_name, anchor_gen_from, rel_fix):
    """把 src 家族并入 dst：src 中 anchor_name 的世代对齐为 dst 中 anchor_gen_from 的世代 + 偏移；rel_fix(成员dict, dst)补连接"""
    if not (F / f"{src}.md").exists(): return
    ys, _ = load(src); yd, bd = load(dst)
    have = {m["id"] for m in yd["成员"]}
    off = None
    for m in ys["成员"]:
        if m["姓名"] == anchor_name:
            off = anchor_gen_from(yd) - m["世代"]
    for m in ys["成员"]:
        if m["id"] in have: continue
        m["世代"] += off
        rel_fix(m, yd)
        yd["成员"].append(m)
    save(dst, yd, bd); (F / f"{src}.md").unlink(); cat_rename(src)
def rename(a, b, wang):
    if not (F / f"{a}.md").exists(): return
    y, body = load(a); y["郡望"] = wang
    save(b, y, body); (F / f"{a}.md").unlink(); cat_rename(a, b)

# 窦章：窦万全少子
def fx(m, yd):
    if m["姓名"] == "窦章":
        m["父"] = mem(yd, "窦万全")["id"]; m["依据"] = L("23", 45, "万全少子章")
merge("窦（窦章）", "窦（扶风平陵·窦融）", "窦章", lambda yd: mem(yd, "窦万全")["世代"] + 1, fx)
# 桓鸾：桓焉弟之子
def fx(m, yd):
    if m["姓名"] == "桓鸾":
        m["其他关系"] = [{"对象": mem(yd, "桓焉")["id"], "关系": "伯叔父"}]; m["依据"] = L("37", 24, "鸾字始春，焉弟子也")
merge("桓（桓鸾）", "桓（沛郡龙亢·桓荣）", "桓鸾", lambda yd: mem(yd, "桓焉")["世代"] + 1, fx)
# 郭镇：郭躬弟之子
def fx(m, yd):
    if m["姓名"] == "郭镇":
        m["其他关系"] = [{"对象": mem(yd, "郭躬")["id"], "关系": "伯叔父"}]; m["依据"] = L("46", 4, "弟子镇")
merge("郭（郭镇）", "郭（颍川阳翟·郭弘）", "郭镇", lambda yd: mem(yd, "郭躬")["世代"] + 1, fx)
# 曹氏：曹腾养子嵩，嵩子操
if (F / "曹（曹嵩）.md").exists():
    y1, b1 = load("曹（曹嵩）"); y2, _ = load("曹（曹操）")
    teng = {"id": ID["曹腾"], "姓名": "曹腾", "世代": 1, "关系": "中常侍、大长秋，封费亭侯", "依据": L("78", 29, "腾卒，养子嵩嗣")}
    for m in y1["成员"]: m["世代"] += 1
    mem(y1, "曹嵩")["其他关系"] = [{"对象": teng["id"], "关系": "养父"}]; mem(y1, "曹嵩")["依据"] = L("78", 29, "腾卒，养子嵩嗣")
    g = mem(y1, "曹嵩")["世代"]
    off = g + 1 - mem(y2, "曹操")["世代"]
    for m in y2["成员"]: m["世代"] += off
    mem(y2, "曹操")["父"] = mem(y1, "曹嵩")["id"]; mem(y2, "曹操")["依据"] = L("78", 30, "及子操起兵")
    y1["成员"] = [teng] + y1["成员"] + y2["成员"]; y1["郡望"] = "沛国谯·曹腾"
    y1["备注"] = "据后汉书宦者曹腾传、灵帝纪、献帝纪等。曹嵩为曹腾养子，以虚线连。"
    save("曹（沛国谯·曹腾）", y1, b1)
    for n in ("曹（曹嵩）", "曹（曹操）"): (F / f"{n}.md").unlink(); cat_rename(n)
    cat_rename("曹（沛国谯·曹腾）"); open(CAT, "a", encoding="utf-8").write("曹（沛国谯·曹腾）\t群雄与异姓王\n")
# 更始：刘玄三子
if (F / "刘（刘求）.md").exists():
    y, b = load("刘（刘求）")
    for m in y["成员"]: m["世代"] += 0
    g = mem(y, "刘求")["世代"]
    xuan = {"id": ID["刘玄"], "姓名": "刘玄", "世代": g - 1, "关系": "更始帝，光武族兄", "依据": L("11", 2, "刘玄字圣公，光武族兄也")}
    mem(y, "刘求")["父"] = xuan["id"]; mem(y, "刘求")["依据"] = L("11", 20, "有三子：求，歆，鲤")
    extra = [{"id": ID["刘歆（谷孰侯）"], "姓名": "刘歆（谷孰侯）", "世代": g, "关系": "更始次子，封谷孰侯", "依据": L("11", 20, "歆为谷孰侯"), "父": xuan["id"]},
             {"id": ID["刘鲤（寿光侯）"], "姓名": "刘鲤（寿光侯）", "世代": g, "关系": "更始子，封寿光侯", "依据": L("11", 20, "鲤为寿光侯"), "父": xuan["id"]}]
    y["成员"] = [xuan] + y["成员"] + extra; y["郡望"] = "更始·刘玄"
    save("刘（更始·刘玄）", y, b); (F / "刘（刘求）.md").unlink(); cat_rename("刘（刘求）", "刘（更始·刘玄）")
# 耿袭一族：刘祜（安帝）误入，删去
if (F / "耿（耿袭）.md").exists():
    y, b = load("耿（耿袭）")
    y["成员"] = [m for m in y["成员"] if m["姓名"] != "刘祜"]
    save("耿（耿袭）", y, b)
for a, b, w in [("耿（耿袭）", "耿（牟平侯·耿袭）", "牟平侯·耿袭"), ("侯（侯昱）", "侯（于陵侯·侯昱）", "于陵侯·侯昱"),
                ("冯（冯柱）", "冯（杨邑侯·冯柱）", "杨邑侯·冯柱"), ("冯（冯顺）", "冯（平阳侯·冯顺）", "平阳侯·冯顺"),
                ("孔（孔志）", "孔（襃成侯·孔志）", "襃成侯·孔志"), ("王（王苞）", "王（赵国·王苞）", "赵国·王苞"),
                ("郭（郭况）", "郭（真定·郭况）", "真定·郭况"), ("阎（阎章）", "阎（河南荥阳·阎章）", "河南荥阳·阎章"),
                ("居（居车儿）", "南单于（居车儿）", "居车儿"), ("吴（吴雄）", "吴（司徒·吴雄）", "司徒·吴雄"),
                ("李（李傕）", "李（北地·李傕）", "北地·李傕"), ("王（王甫）", "王（中常侍·王甫）", "中常侍·王甫")]:
    rename(a, b, w)
y, b = load("南单于（居车儿）"); y["家族"] = "南单于"; save("南单于（居车儿）", y, b)
print("ok")
