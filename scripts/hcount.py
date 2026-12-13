"""某书各卷中名字出现的段数：python3 scripts/hcount.py 汉书 名1 名2 …"""
import sys
sys.path.insert(0, "scripts")
from corpus import juan_list
book = sys.argv[1]
J = juan_list(book)
for n in sys.argv[2:]:
    hits = []
    for j, _, paras in J:
        k = sum(1 for p in paras if n in p)
        if k: hits.append(f"{j}:{k}")
    print(n, " ".join(hits[:15]))
