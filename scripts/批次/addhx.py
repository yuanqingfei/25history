"""给已立传者补互见：add(文件名, 定位符…)。只追加“## 互见”一节中尚无的定位符；无此节则在文末新建。之后须运行 reanchor.py。"""
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]


def paichu():
    """docs/互见排除.tsv：已核定为误中的互见（正名、位置），补互见与重写时均跳过"""
    p = ROOT / "docs" / "互见排除.tsv"
    out = {}
    if p.exists():
        for ln in p.read_text(encoding="utf-8").splitlines()[1:]:
            c = ln.split("\t")
            if len(c) >= 2:
                out.setdefault(c[0], set()).add(c[1])
    return out


def add(name, *locs, book="史记"):
    p = ROOT / "人物" / book / f"{name}.md"
    s = p.read_text(encoding="utf-8")
    key = lambda l: (l.split("｜")[0], l.split("｜", 1)[1][:8])   # 长文会被 reanchor 缩为“…”，故只比前8字
    have = {key(l) for l in re.findall(r"([^\s\[]+·[^\s\[]+·\d+(?:-\d+)?｜[^\]\n]+)", s)}
    ban = paichu().get(name, set())
    new = [l for l in locs if key(l) not in have and l.split("｜")[0] not in ban]
    if not new:
        return 0
    lines = "".join(f"- {l}\n" for l in new)
    if "\n## 互见\n" in s:
        head, tail = s.split("\n## 互见\n", 1)
        m = re.search(r"\n## ", tail)
        cut = m.start() + 1 if m else len(tail)
        sec = tail[:cut].rstrip("\n") + "\n" + lines
        s = head + "\n## 互见\n" + sec + ("\n" + tail[cut:] if m else "")
    else:
        s = s.rstrip("\n") + "\n\n## 互见\n\n" + lines
    p.write_text(s, encoding="utf-8")
    return len(new)
