"""应用 scripts/jiaokan_jian.tsv：在简体工作文本 sources/<书名>/ 上做修补（繁体原本 sources/_繁/ 不动）。
操作：替换段（起段—止段整段替换为新文字，多段以‖分隔）、删除段、插入段（插在起段之前）、
      插入（“锚点→补文”，补在段内锚点之后）、段首补入、替换（“原字串→新字串”）。
用法: python3 scripts/apply_jiaokan_jian.py 书名
"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from corpus import ROOT, SOURCES

book = sys.argv[1]
rows = [l.split("\t") for l in (ROOT / "scripts" / "jiaokan_jian.tsv").read_text(encoding="utf-8").splitlines()
        if l and not l.startswith("#")]
# 同一卷内按起段从大到小应用，免得前面的修改改变后面的段号；同段内的“插入”按文件中的顺序
rows = [r for r in rows if r[0] == book]
rows = sorted(rows, key=lambda r: (r[1], -int(r[2])))
for b, juan, lo, hi, op, new, why in rows:
    m = re.match(r"(\d+)(.*)", juan)
    f = SOURCES / book / f"{int(m[1]):03d}{m[2]}.md"
    lines = f.read_text(encoding="utf-8").split("\n")
    head, paras = lines[0], [l for l in lines[1:] if l.strip()]
    lo, hi = int(lo), int(hi)
    if op == "替换段":
        paras[lo - 1:hi] = new.split("‖")
    elif op == "删除段":
        del paras[lo - 1:hi]
    elif op == "段首补入":
        paras[lo - 1] = new + paras[lo - 1]
    elif op == "插入段":                 # 新段落插在第 lo 段之前
        paras[lo - 1:lo - 1] = new.split("‖")
    elif op == "插入":                   # “锚点→补文”：补文插在段内锚点之后；锚点为空则插在段首
        anchor, add = new.split("→", 1)
        if anchor:
            assert paras[lo - 1].count(anchor) >= 1, (book, juan, lo, anchor)
            i = paras[lo - 1].find(anchor) + len(anchor)
        else:
            i = 0
        paras[lo - 1] = paras[lo - 1][:i] + add + paras[lo - 1][i:]
    elif op == "替换":
        old, rep = new.split("→")
        assert old in paras[lo - 1], (book, juan, lo, old)
        paras[lo - 1] = paras[lo - 1].replace(old, rep, 1)
    f.write_text(head + "\n\n" + "\n\n".join(paras) + "\n", encoding="utf-8")
    pf = f.with_suffix(".pages.tsv")
    if pf.exists() and op == "删除段":       # 页码表同步删去这几段，其后段号前移
        pg = [l.split("\t", 1) for l in pf.read_text(encoding="utf-8").splitlines() if "\t" in l]
        cut = hi - lo + 1
        pf.write_text("".join(f"{k if not k.isdigit() or int(k) < lo else int(k) - cut}\t{v}\n"
                              for k, v in pg if not (k.isdigit() and lo <= int(k) <= hi)), encoding="utf-8")
    elif pf.exists() and op in ("替换段", "插入段"):
        pf.unlink()            # 段数变了，中华本页码表作废
    print(f"  简体校勘 {book} 卷{juan} 第{lo}—{hi}段：{op}")
