"""把各卷人物表中“待立传”而实已在他卷立传者（同编号、文件存在）改标为已立传"""
import glob, os
from corpus import ROOT

built = {}
files = sorted(glob.glob(str(ROOT / "人物" / "*" / "_*.tsv")))
for f in files:
    for ln in open(f, encoding="utf-8").read().splitlines()[1:]:
        c = ln.split("\t") + [""] * 6
        if c[4] == "已立传" and c[5]:
            built[c[0]] = c[5]
n = 0
for f in files:
    L = open(f, encoding="utf-8").read().splitlines(); out = [L[0]]
    for ln in L[1:]:
        c = ln.split("\t") + [""] * 6
        if c[0] in built and c[4] == "待立传" and (ROOT / built[c[0]]).exists():
            c[4], c[5] = "已立传", built[c[0]]; n += 1; ln = "\t".join(c[:6])
        out.append(ln)
    open(f, "w", encoding="utf-8").write("\n".join(out) + "\n")
print("同步", n, "行")
