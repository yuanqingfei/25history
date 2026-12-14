"""汉书卷14 诸侯王表：解析结果与已立传者的对应（batch147 用）。"""
import sys, re, glob, yaml
sys.path.insert(0, "scripts")
from pathlib import Path
from hanbiao import parse

GUO = "楚 代 齐 城阳 济北 菑川 胶西 胶东 荆 淮南 衡山 赵 燕 梁 济川 济东 山阳 济阴 河间 临江 鲁 江都 广川 平干 长沙 中山 广平 广德 六安 清河 常山 真定 泗水 昌邑 广阳 广陵 高密 淮阳 东平 定陶 信都 广宗 广世 吴".split()
# 序号 → 文件（已立传）或 None（新编号）；人工核定
OVR = {8: "刘仲", 11: "刘襄", 15: "刘次景", 24: None, 34: "刘辟光", 35: "刘贤", 46: "刘恒", 52: "刘建", 57: "刘武（梁孝王）", 62: None,
       37: "刘雄渠", 83: "刘阏于", 91: "刘建（江都王）", 93: "刘彭祖", 117: "刘彻", 154: "刘建（广阳王）", 169: None, 186: "刘衎", 181: "刘景（定陶王）"}
# 本传所在（新编号者备注用）
BENZHUAN = [("楚", "楚元王传（卷36）"), ("齐 城阳 菑川 济北 胶西 胶东", "高五王传（卷38）"), ("赵 河间", "高五王传（卷38）"), ("燕", "荆燕吴传（卷35）"),
            ("淮南 衡山", "淮南衡山济北王传（卷44）"), ("梁 济川 济东 山阳 济阴 代 清河 广宗", "文三王传（卷47）"),
            ("鲁 江都 广世 长沙 中山 广德 广平 临江 广川 胶东 六安 常山 真定 泗水 平干", "景十三王传（卷53）"),
            ("广阳 广陵 高密 昌邑", "武五子传（卷63）"), ("淮阳 东平 定陶 信都", "宣元六王传（卷80）")]


def benzhuan(d, idx, ps):
    """新编号者本传所在：按表中所属之系"""
    pn = d["段"]
    j = idx
    while ps[j]["父"] is not None:
        j = ps[j]["父"]
    root = ps[j]["国"]
    if pn < 35:
        if root == "楚":
            return "楚元王传（卷36）"
        if root in ("淮南",) or (root == "" and d["国"] in ("淮南", "衡山")):
            return "淮南衡山济北王传（卷44）"
        if root in ("燕", "代", "荆", "吴"):
            return "荆燕吴传（卷35）"
        return "高五王传（卷38）"
    if pn < 46:
        return "文三王传（卷47）"
    if pn < 75:
        return "景十三王传（卷53）"
    if pn < 84:
        return "武五子传（卷63）"
    return "宣元六王传（卷80）"


def files():
    out = {}
    for f in glob.glob("人物/*/*.md"):
        s = open(f, encoding="utf-8").read()
        m = re.match(r"---\n(.*?)\n---", s, re.S)
        out[Path(f).stem] = (yaml.safe_load(m.group(1)), s[:3000])
    return out


def resolve():
    ps = parse("14", GUO)
    F = files()
    res = []
    for i, d in enumerate(ps):
        if i in OVR:
            res.append(OVR[i]); continue
        if not d["名"]:
            res.append(None); continue
        nm = "刘" + d["名"]
        title = d["国"] + (d["谥"] or "") + "王"
        c = [k for k, (y, s) in F.items() if y.get("姓名") in (nm,) or k.startswith(nm + "（")]
        good = [k for k in c if (d["国"] + "王") in F[k][1] or title in F[k][1] or (d["国"] and d["国"] in k)]
        if len(good) > 1:
            good = [k for k in good if title in F[k][1]] or good
        res.append(good[0] if len(good) == 1 else None)
    return ps, res
