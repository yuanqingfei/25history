"""汉书等后书补入已立传者正文：bu(文件名, 定位符, after="书·卷·段" 或 "末", head="小标题", book="史记")。
登记到 docs/补正文.tsv（重跑批次时 write_person 会按表插入），并直接改人物文件；之后须运行 reanchor.py。"""
import re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from lizhuan import loc_of, loc_key, BU_TSV


def bu(name, loc, after="末", head="", book="史记"):
    p = ROOT / "人物" / book / f"{name}.md"
    s = p.read_text(encoding="utf-8")
    pid = re.search(r"^id: (\S+)", s, re.M).group(1)
    if not BU_TSV.exists():
        BU_TSV.write_text("编号\t定位符\t插在\t小标题\n", encoding="utf-8")
    rows = BU_TSV.read_text(encoding="utf-8")
    if not any(ln.split("\t")[0] == pid and loc_key(ln.split("\t")[1]) == loc_key(loc) for ln in rows.splitlines()[1:] if "\t" in ln):
        BU_TSV.write_text(rows.rstrip("\n") + f"\n{pid}\t{loc}\t{after}\t{head}\n", encoding="utf-8")
    # 正文区：自动生成块之后到第一个“## ”节之前
    body_start = s.index("<!-- 自动生成：结束 -->") + len("<!-- 自动生成：结束 -->") if "<!-- 自动生成：结束 -->" in s else s.index("\n# ") + 1
    m = re.search(r"^## ", s[body_start:], re.M)
    body_end = body_start + m.start() if m else len(s)
    body = s[body_start:body_end]
    lines = body.split("\n")
    if loc_key(loc) in {loc_key(l) for l in lines if l.startswith("> ")}:
        return 0
    ins = len(lines)
    while ins > 0 and not lines[ins - 1].strip():
        ins -= 1
    if after == "首":   # 插在正文最前（第一条引文或小标题之前）
        ins = next((i for i, l in enumerate(lines) if l.startswith(("> ", "### "))), ins)
        lines[ins:ins] = ([f"### {head}", ""] if head else []) + [f"> {loc}", ""]
        ins = None
    if ins is not None and after != "末":
        hit = [i for i, l in enumerate(lines) if l.startswith("> ") and loc_of(l).split("｜")[0] == after]
        if hit:
            ins = hit[-1] + 1
            rows = [ln.split("\t") + [""] * 4 for ln in BU_TSV.read_text(encoding="utf-8").splitlines()[1:]]
            rows = [c for c in rows if c[0] == pid and c[2] == after and loc_key(c[1]) != loc_key(loc)]
            same = {loc_key(c[1]) for c in rows}
            heads = {f"### {c[3]}" for c in rows if c[3]}
            j = ins   # 同一锚点后已补入的条目，按登记顺序排在其后
            while True:
                k = j
                while k < len(lines) and not lines[k].strip():
                    k += 1
                if k < len(lines) and (lines[k] in heads or (lines[k].startswith("> ") and loc_key(lines[k]) in same)):
                    j = k + 1; ins = j
                else:
                    break
    if ins is not None:
        new = ([""] + [f"### {head}"] if head else []) + ["", f"> {loc}"]
        lines[ins:ins] = new
    body = "\n".join(lines)
    if not body.endswith("\n\n"):
        body = body.rstrip("\n") + "\n\n"
    s = s[:body_start] + body + s[body_end:]
    # 已入正文者从互见移除
    if "\n## 互见\n" in s:
        a, b = s.split("\n## 互见\n", 1)
        keep = [l for l in b.split("\n") if not (l.startswith("- ") and loc_key(l[2:]) == loc_key(loc))]
        s = a + "\n## 互见\n" + "\n".join(keep)
    p.write_text(s, encoding="utf-8")
    return 1
