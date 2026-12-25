"""晋书卷75—91 改待立传：宋书、魏书另有本传（而非晋书传主）者，撤去晋书新传，只留编号；其晋书事迹登记待补互见。
传主预编表所列晋书传主（徐广、刘敬宣、袁湛、毛德祖、吴逵等）不在此列。"""
import re, sys
from pathlib import Path
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from corpus import juan_paras
R = Path(".")
D = """刘穆之=宋书卷42 谢晦=宋书卷44 王镇恶=宋书卷45 檀韶=宋书卷45 毛修之=宋书卷48 蒯恩=宋书卷49 庾悦=宋书卷52 孔静=宋书卷54 孔琳之=宋书卷56
谢弘微=宋书卷58 范泰=宋书卷60 王敬弘=宋书卷66 谢灵运=宋书卷67 徐豁=宋书卷92 王弘（刘裕将）=宋书卷42 李宝（李翻子）=魏书卷39 宋繇=魏书卷52"""
REN = {"王弘（刘裕将）": ("王弘（王珣子）", "JS065-046"), "庾悦": ("庾悦", "JS073-058")}   # 与卷65、73 所编同号
db = R / "docs/待补互见.tsv"; L = db.read_text(encoding="utf-8").splitlines(); have = set(L)
for it in D.split():
    nm, _, w = it.partition("=")
    f = R / f"人物/晋书/{nm}.md"
    if not f.exists(): continue
    s = f.read_text(encoding="utf-8"); i = re.search(r"^id: (\S+)", s, re.M).group(1); new, ni = REN.get(nm, (nm, i)); c = 0
    qs = re.findall(r"\[晋书·(\S+?)·(\d+)(?:-\d+)?｜([^\]]+)\]", s) + [(j, p, q) for q, j, p in re.findall(r"^> (.+)〔\[晋书·(\S+?)·(\d+)", s, re.M)]
    for j, p, q in qs:
        t = juan_paras("晋书", j)[int(p) - 1]
        if "…" in q:
            a, b = q.split("…")[0], q.split("…")[-1]; x = t.find(a); y = t.find(b, x + len(a))
            assert x >= 0 and y >= 0, (nm, j, p, q); q = t[x:y + len(b)]
        assert q in t, (nm, j, p, q)
        l = f"{new}\t晋书·{j}·{p}｜{q}"
        if l not in have: L.append(l); have.add(l); c += 1
    f.unlink()
    for x in [*R.glob("人物/*/_*人物表.tsv")]:
        o = x.read_text(encoding="utf-8"); out = []
        for ln in o.splitlines():
            r = ln.split("\t")
            if r[0] == i: r = [ni, new, r[2], f"本传在{w}" + ("；讨刘毅之王弘，疑即王珣子弘" if "刘裕将" in nm else ""), "待立传", ""]; ln = "\t".join(r)
            out.append(ln)
        if (n := "\n".join(out) + "\n") != o: x.write_text(n, encoding="utf-8")
    for x in R.glob("家族/*.md"):
        o = x.read_text(encoding="utf-8")
        if i in o and ni != i: x.write_text(o.replace(i, ni), encoding="utf-8")
    q = R / "docs/扫描复核.tsv"; q.write_text("".join(l for l in q.read_text(encoding="utf-8").splitlines(True) if l.split("\t")[0] != i), encoding="utf-8")
    print(nm, "→", new, ni, "待补", c)
db.write_text("\n".join(L) + "\n", encoding="utf-8")
