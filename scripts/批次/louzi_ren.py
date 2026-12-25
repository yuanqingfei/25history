"""补底本漏字之后，改正因缺字而误立、重立的人名（晋书、后汉书）。一次性脚本。"""
import re, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
TS = [p for p in list((R / "人物").rglob("_*.tsv")) + list((R / "docs").glob("*.tsv")) if "众评" not in p.name]
def fp(b, n): return R / "人物" / b / f"{n}.md"
def gid(b, n): return re.search(r"^id: *(\S+)", fp(b, n).read_text("utf-8"), re.M)[1]
def setf(t, k, v):
    h, sep, body = t[4:].partition("\n---\n")
    h = re.sub(rf"^{k}:.*(?:\n[ -].*)*", "", h, flags=re.M).strip("\n")
    h = re.sub(r"\n{2,}", "\n", h)
    if v: h += f"\n{k}: {v}"
    return "---\n" + h + sep + body
def tsv(f):
    for p in TS:
        L = p.read_text("utf-8").split("\n"); N = [x for x in (f(l, p) for l in L) if x is not None]
        if N != L: p.write_text("\n".join(N), "utf-8")
def rename(b, a, n, **kw):
    i = gid(b, a); t = fp(b, a).read_text("utf-8")
    t = re.sub(r"^姓名:.*", lambda m: f"姓名: {n}", t, count=1, flags=re.M).replace(f"# {a}传", f"# {n}传")
    for k, v in kw.items(): t = setf(t, k, v)
    if a != n: fp(b, a).unlink()
    fp(b, n).write_text(t, "utf-8")
    def f(l, p):
        c = l.split("\t")
        if c[0] == i:
            c = [n if x == a else x.replace(f"/{a}.md", f"/{n}.md") for x in c]
        elif c[0] == a and p.name in ("待补互见.tsv", "补正文.tsv", "互见排除.tsv"): c[0] = n
        return "\t".join(c)
    tsv(f)
    for q in (R / "家族").glob("*.md"):
        s = q.read_text("utf-8")
        if i in s or a in s:
            z = s.replace(a, n) if len(a) > 1 else s
            if z != s: q.write_text(z, "utf-8")
def merge(b, a, n):
    """a 并入 n：引文、互见移入，删 a 的文件与各表行。"""
    i = gid(b, a); s = fp(b, a).read_text("utf-8"); t = fp(b, n).read_text("utf-8")
    body, _, hx = s.split("---\n", 2)[2].partition("## 互见")
    q = [l for l in body.split("\n") if l.startswith(">") and l not in t]
    h = [l for l in hx.split("\n") if l.startswith("- [") and l not in t]
    m, sep, x = t.partition("\n## ")
    t = m.rstrip("\n") + "\n" + "".join("\n" + l + "\n" for l in q) + (sep + x if sep else "\n")
    if h: t = t.rstrip("\n") + ("\n" if "## 互见" in t else "\n\n## 互见\n\n") + "\n".join(h) + "\n"
    js = set(re.findall(r"晋书·(\d+)·", t))
    old = re.search(r"^出现卷:\n  晋书: \[(.*?)\]", t, re.M)
    have = re.findall(r"'([^']+)'", old[1]); have += sorted(js - set(have), key=int)
    t = t[:old.start()] + "出现卷:\n  晋书: [" + ", ".join(f"'{x}'" for x in have) + "]" + t[old.end():]
    fp(b, n).write_text(t, "utf-8"); fp(b, a).unlink()
    def f(l, p):
        c = l.split("\t")
        if c[0] == i: return None
        if c[0] == a: c[0] = n
        return "\t".join(c)
    tsv(f)
if __name__ == "__main__":
    J = "晋书"; H = "后汉书"
    merge(J, "虞斐", "虞𬴊"); rename(J, "虞𬴊", "虞𩦎", 检索词="[虞𩦎, 虞斐]", 异文="底本“𩦎”字皆脱，据备选本（殆知阁本，分写作“马斐”）补。")
    merge(J, "石匆", "石聪")
    for a in ("李恒（王敦爪牙）", "李告", "李受", "李恒（周访将）"): merge(J, a, "李恒（王敦将）")
    rename(J, "李恒（王敦将）", "李恒（王敦将）", 备注="王敦督护、将军、庐江太守，敦之爪牙；受周访节度讨张彦、杜曾，督左甄；与魏乂攻湘州；承敦意诬告周札",
           消歧="源文件凡“恒”字皆脱，初分立为李告、李受、李恒（周访将）、李恒（王敦爪牙）等，据备选本补字后合并。", 异文="", 检索词="[李恒]")
    rename(J, "庾鸣角", "庾恒（振武将军）", 检索词="['振武将军庾恒']", 消歧="庾龢之子庾恒官至尚书仆射，是否一人，史无明文，未合。")
    rename(J, "赵于", "赵驡", 检索词="[赵驡]", 异文="源文件脱“驡”字，据备选本（殆知阁本）补。")
    rename(J, "掘河内", "叠掘河内", 检索词="[叠掘河内]", 异文="源文件脱“叠”字，据备选本（殆知阁本）补。")
    merge(J, "张渡", "张贺度")
    rename(J, "张贺度", "张贺度", 异文="毛宝传作“张狢渡二万骑攻邾城”（晋书·81·45，源文件脱“狢”字，据备选本补），与石季龙载记“张贺度攻陷邾城”同事，即一人。")
    rename(H, "马ブ", "马檀", 检索词="[马檀]"); rename(H, "ブ建", "檀建", 检索词="[檀建]")
    # 别称、检索词、备注、家族图中的乱码
    M = dict(ブ="檀", フ="擅", ザ="肇", ガ="瑨", カ="瓆", キ="キ")
    for f in (R / "人物").rglob("*"):
        if f.suffix not in (".md", ".tsv"): continue
        t = f.read_text("utf-8"); z = t
        if f.parts[-2] == "后汉书":
            for k, v in M.items(): z = z.replace(k, v)
            z = z.replace("原文字作“檀”，下文作檀；", "").replace("{GJ-A0E6}", "䊸").replace("{GJ-9FC1}", "荔").replace("{GJ-A0FC}", "敷")
        if f.parts[-2] == "三国志" and f.stem in ("赖厷", "谢厷"): z = re.sub(r"^(检索词:.*)ヵ(.*)", lambda m: m[0].replace("ヵ", "厷"), z, flags=re.M)
        if f.stem == "秃发傉檀": z = z.replace("检索词: [秃发檀]", "检索词: [傉檀]")
        if f.stem == "刘柏根": z = z.replace("{GJ-FA88}", "惤")
        if z != t: f.write_text(z, "utf-8")
    for f in (R / "家族").glob("*.md"):
        t = f.read_text("utf-8")
        if "ブ" in t: f.write_text(t.replace("ブ", "檀"), "utf-8")
