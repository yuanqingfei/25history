"""把 scripts/louzi.tsv 所列漏字、乱码据备选本补入 sources/<书名>/（在 apply_jiaokan_jian.py 之后运行，只能对新导入的底本运行一次）。
同一轮内各行的“前文＋原作＋后文”都就该轮开始时的段落定位，须在段内唯一。
用法: python3 scripts/apply_louzi.py 书名 [只应用第几轮]"""
import sys, collections
from pathlib import Path
R = Path(__file__).resolve().parent
sys.path.insert(0, str(R))
import corpus
book = sys.argv[1]; only = int(sys.argv[2]) if len(sys.argv) > 2 else None
f = R / "louzi.tsv"
rows = [l.split("\t") for l in f.read_text(encoding="utf-8").split("\n")[1:] if l] if f.exists() else []
by = collections.defaultdict(lambda: collections.defaultdict(list)); n = 0
for lun, b, j, i, kind, l, o, w, r in rows:
    if b == book and only in (None, int(lun)): by[int(lun)][j].append((int(i), l, o, w, r))
for lun in sorted(by):
    for j, es in by[lun].items():
        p = corpus.juan_file(book, j)
        lines = p.read_text(encoding="utf-8").split("\n")
        # 与 corpus.juan_paras 同序：非空、非标题行
        ix = [k for k, x in enumerate(lines) if x.strip() and not x.startswith("#")]
        g = collections.defaultdict(list)
        for i, l, o, w, r in es:
            s = lines[ix[i - 1]]
            assert s.count(l + o + r) == 1, (book, j, i, l, o, r, s.count(l + o + r))
            a = s.index(l + o + r) + len(l); g[i].append((a, a + len(o), w))
        for i, e in g.items():
            s = lines[ix[i - 1]]
            for a, b, w in sorted(e, reverse=True): s = s[:a] + w + s[b:]; n += 1
            lines[ix[i - 1]] = s
        p.write_text("\n".join(lines), encoding="utf-8")
if n: print(book, "补漏字、正乱码", n, "处")
