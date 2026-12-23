"""rq.py 卷…：通读三国志某卷，逾 180 字的长篇引语（奏疏、书信）只示首尾，余全录"""
import sys, re; sys.path.insert(0, "scripts")
from corpus import juan_paras
def cut(m):
    t = m.group(0); return t if len(t) <= 180 else t[:55] + "…〔略%d〕…" % (len(t) - 90) + t[-35:]
for j in sys.argv[1:]:
    print("####", j)
    for i, t in enumerate(juan_paras("三国志", j), 1):
        t = re.sub(r"\((?:音|{GJ)[^)]*\)", "", t)
        t = re.sub(r"“[^”]*”", cut, t)
        print(i, t if "“" in t or "，" not in t or len(t) < 1500 else t[:1500] + "…")
