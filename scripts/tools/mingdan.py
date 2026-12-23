"""核名：mingdan.py <书> <卷> 名1 名2 …：列出各名是否已在人物表／人物文件（姓名或别称）中，及其在本书各卷的出现次数（定本传所在）。
名单也可从标准输入读。输出：名｜本卷段号｜他卷:次数｜已有编号·文件·状态·备注"""
import sys, re, collections
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / "scripts"))
from corpus import juan_list, juan_paras
import yaml
bk, J = sys.argv[1:3]
names = sys.argv[3:] or sys.stdin.read().split()
idx = collections.defaultdict(dict)
for f in (R / "人物").glob("*/_*人物表.tsv"):
    for l in f.read_text(encoding="utf-8").splitlines()[1:]:
        c = l.split("\t") + [""] * 6
        if c[1]:
            idx[re.sub(r"（.*", "", c[1])].setdefault(c[0], (c[1], c[4], c[5].split("/")[0], c[3][:36]))
al = re.compile(r"^别称: \[(.*)\]", re.M)
for f in (R / "人物").glob("*/*.md"):
    s = f.read_text(encoding="utf-8")[:1500]; m = al.search(s)
    if m:
        i = re.search(r"^id: (\S+)", s, re.M).group(1)
        for a in m.group(1).split(", "):
            idx[a.strip()].setdefault(i, (f.stem + "*", "已立传", f.parent.name, (re.search(r"^时代: (.*)", s, re.M) or [0, ""])[1]))
L = juan_list(bk)
P = juan_paras(bk, J)
for n in names:
    c = {j: sum(p.count(n) for p in ps) for j, t, ps in L}
    here = ",".join(str(i) for i, p in enumerate(P, 1) if n in p)
    ot = " ".join(f"{j}:{k}" for j, k in sorted(c.items(), key=lambda x: -x[1]) if k and j != J)[:70]
    ex = " ".join(f"[{i} {v[0]} {v[2]} {v[1]} {v[3]}]" for i, v in idx.get(n, {}).items() if not i.startswith("SJ") or len(idx[n]) == 1)
    print(f"{n}|{here}|{ot}|{ex[:330]}")
