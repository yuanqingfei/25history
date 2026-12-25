"""按 docs/扫描复核.tsv 清除人物文件中已剔除的后世、互见条目（晋书以外诸书），并改计数。用法：jsa_clean.py 编号…"""
import re, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
rows = [l.split("\t") for l in (R / "docs/扫描复核.tsv").read_text(encoding="utf-8").splitlines()]
for f in (R / "人物").glob("*/*.md"):
    t = f.read_text(encoding="utf-8"); m = re.search(r"^id: (\S+)", t, re.M)
    if not m or m.group(1) not in sys.argv[1:]: continue
    ok = {r[3].split("｜")[0] for r in rows if r[0] == m.group(1) and r[2] in ("互见", "后世")}
    head, body = t.split("\n---\n", 1); out = []; sec = ""; n = {"后世": 0, "互见": 0}; k = 0
    for l in body.split("\n"):
        if l.startswith("## "): sec = l[3:]
        if sec in n and l.startswith(("> ", "- ")):
            loc = (re.search(r"([^\s\[〔>-]+·[^·\s]+·[\d-]+)(?=｜|\])", l) or [None, ""])[1]
            bk = loc.split("·")[0]
            if bk not in ("晋书", "三国志", "后汉书", "汉书", "史记"):
                if loc not in ok: k += 1; continue
                n[sec] += 1
        out.append(l)
    if not k: continue
    body = re.sub(r"\n## (后世|互见)\n+(?=\n## |\Z)", "\n", "\n".join(out)); body = re.sub(r"\n{3,}", "\n\n", body)
    head = re.sub(r"收入后世: \d+", f"收入后世: {n['后世']}", head); head = re.sub(r"列入互见: \d+", f"列入互见: {n['互见']}", head)
    f.write_text(head + "\n---\n" + body, encoding="utf-8"); print(f.stem, "删", k, n)
