#!/usr/bin/env python3
"""为已有人物文件补“全史扫描”的“列入互见”“复核”两项（不重写正文）。规则同 lizhuan.write_person。"""
import re, sys, yaml
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from corpus import ROOT
from lizhuan import GENERIC_NOTES

n = 0
for f in sorted((ROOT / "人物").glob("*/*.md")):
    txt = f.read_text(encoding="utf-8")
    _, head, body = txt.split("---\n", 2)
    m = yaml.safe_load(head)
    sc = m.get("全史扫描")
    if not isinstance(sc, dict):
        continue
    sec = lambda t: body.split(f"## {t}\n", 1)[1].split("\n## ", 1)[0] if f"## {t}\n" in body else ""
    later = lambda t: len([x for x in re.findall(r"^- \[?([^·\s\[]+)·", sec(t), re.M) if x not in ("史记", "汉书", f.parent.name)])
    hx = later("互见")
    rv = bool((sc.get("收入后世") or 0) or hx or (sc.get("排除") and sc["排除"] != "无" and sc["排除"] not in GENERIC_NOTES)) or not sc.get("命中")
    lines = head.splitlines()
    i = next(k for k, l in enumerate(lines) if l.startswith("全史扫描:"))
    j = i + 1
    while j < len(lines) and lines[j].startswith("  "):
        j += 1
    blk = [l for l in lines[i + 1:j] if not l.startswith(("  列入互见:", "  复核:"))]
    k = next((q for q, l in enumerate(blk) if l.startswith("  排除:")), len(blk))
    blk[k:k] = [f"  列入互见: {hx}", f"  复核: {'true' if rv else 'false'}"]
    new = lines[:i + 1] + blk + lines[j:]
    if new != lines:
        f.write_text("---\n" + "\n".join(new) + "\n---\n" + body, encoding="utf-8"); n += 1
print("更新", n, "个文件")
