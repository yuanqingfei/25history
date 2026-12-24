"""kwjs.py 词… [-w 宽] ：晋书中各词的出现（卷/段:前后文），供写批次时核对关键词"""
import sys; sys.path.insert(0, "scripts")
from corpus import juan_list
a = sys.argv[1:]; w = 50
if "-w" in a: i = a.index("-w"); w = int(a[i + 1]); del a[i:i + 2]
for n in a:
    for j, t, ps in juan_list("晋书"):
        for pn, p in enumerate(ps, 1):
            i = p.find(n)
            while i >= 0:
                print(f"{n} {j}/{pn}:{p[max(0, i - w):i + w]}"); i = p.find(n, i + w)
