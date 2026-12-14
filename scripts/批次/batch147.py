"""汉书卷14 诸侯王表：已立传诸王补表格互见；表中新见诸王（多为武帝以后嗣王）编号待立，其本传附于汉书各王传（卷35、36、38、44、47、53、63、80），届时据表补生卒。
重复者归并：刘建（燕太子）即刘建（广阳王）。"""
import sys, glob
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from lizhuan import S
from addhx import add
from hb14 import resolve, benzhuan

ps, res = resolve()
ROWS = {}
for f in glob.glob("人物/*/_*人物表.tsv"):
    for l in open(f, encoding="utf-8").read().splitlines()[1:]:
        c = l.split("\t")
        if len(c) >= 5 and c[4] != "已立传":
            ROWS.setdefault(c[1], c[0])
REUSE = {185: ("HS009-018", "刘舆（中山孝王）")}
hs, sj, rows_hs, rows_sj = 0, 3, [], []
n = 0
for i, (d, r) in enumerate(zip(ps, res)):
    loc = S("汉书", "14", d["段"], d["格"]) if d["格"] else S("汉书", "14", d["段"], d["称"])
    if r:
        n += add(r, loc, book="汉书" if r.startswith("刘") and False else "史记") if __import__("os").path.exists(f"人物/史记/{r}.md") else add(r, loc, book="汉书")
        continue
    if not d["名"]:
        continue
    title = d["国"] + (d["谥"] or "") + "王"
    if i in REUSE:
        id_, nm = REUSE[i]
    else:
        ex = [k for k in ROWS if (k.startswith("刘" + d["名"] + "（") and d["国"] in k) or k == "刘" + d["名"]]
        if ex:
            nm, id_ = ex[0], ROWS[ex[0]]
        elif d["始年"] is not None and d["始年"] <= -101:   # 史记汉兴以来诸侯王年表已见
            sj += 1; nm, id_ = f"刘{d['名']}（{title}）", f"SJ017-{sj:03d}"
        else:
            hs += 1; nm, id_ = f"刘{d['名']}（{title}）", f"HS014-{hs:03d}"
    row = f"{id_}\t{nm}\t{d['国']}{d['谥']}王{d['名']}\t本传附汉书{benzhuan(d, i, ps)}\t待立传\t"
    (rows_sj if id_.startswith("SJ017") else rows_hs).append(row)
open("人物/汉书/_诸侯王表人物表.tsv", "w", encoding="utf-8").write("编号\t正名\t本卷称谓\t备注\t状态\t文件\n" + "\n".join(rows_hs + [r for r in rows_sj]) + "\n")
print("已立传者补互见", n, "条；新编号", len(rows_hs) + len(rows_sj), "人（其中史记表已见者", len(rows_sj), "）")
