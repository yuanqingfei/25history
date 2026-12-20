"""修正：杜衍侯王翳（SJ007-107）的文件曾被越王王翳（SJ041-010，batch43）覆盖。
杜衍侯改立为“王翳（杜衍侯）”，按 batch11 原样重写；越王文件中误收的汉书卷16互见移回杜衍侯。"""
import re, sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
src = open("scripts/批次/batch11.py", encoding="utf-8").read()
head = src.split("# —— 项籍")[0]
loop = src.split("# —— 分项王尸者")[1].split("# —— 项氏赐姓刘者")[0]
loop = re.sub(r'\n    \("杨喜".*?\n    \("吕胜".*?\]\)\]:', ']:', loop, flags=re.S)
exec(head + loop)
from addhx import add
from pathlib import Path
f = Path("人物/史记/王翳.md"); s = f.read_text(encoding="utf-8")
moved = re.findall(r"^- \[(汉书·16·127｜[^\]]*)\]\([^)]*\)\n", s, re.M)
s = re.sub(r"^- \[汉书·16·127｜[^\n]*\n", "", s, flags=re.M)
s = re.sub(r"\n## 互见\n+(?=\n|$)", "\n", s)
f.write_text(s, encoding="utf-8")
add("王翳（杜衍侯）", *moved)
mark_built(ROSTER, built)
print("重写", list(built), "；移回互见", len(moved))
