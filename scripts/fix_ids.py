"""把底本与人物文件中的 IDS（如“[⿱𠫓廾]”）替换为字。

先用 scripts/ids_fix.tsv（人工校定，含简繁两种写法），再用 scripts/ids_map.tsv（cjkvi-ids 机器反查）。
繁体文件（sources/_繁）用“繁”栏，其余用“简”栏；机器反查的字简繁同用（再经 OpenCC t2s 转简体）。
未解的 IDS 保留原样。可重复运行。

用法：python3 scripts/fix_ids.py [路径…]   默认处理 sources/ 人物/ 家族/ scripts/jiaokan*.tsv
"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def tables():
    import opencc
    t2s = opencc.OpenCC("t2s")
    fan, jian = {}, {}
    for ln in (ROOT / "scripts" / "ids_map.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        c = ln.split("\t")
        if len(c) >= 2 and c[1]:
            fan[c[0]] = c[1]; jian[c[0]] = t2s.convert(c[1])
    for ln in (ROOT / "scripts" / "ids_fix.tsv").read_text(encoding="utf-8").splitlines():
        if ln.startswith("#") or ln.startswith("IDS\t"):
            continue
        c = ln.split("\t")
        fan[c[0]] = c[1]; jian[c[0]] = c[2]
    return fan, jian


def apply(text, table):
    for k in sorted(table, key=len, reverse=True):   # 先换双字组合
        if k in text:
            text = text.replace(k, table[k])
    return text


def main(paths):
    fan, jian = tables()
    n = 0
    for base in paths:
        base = Path(base)
        files = [base] if base.is_file() else list(base.rglob("*.md")) + list(base.rglob("*.tsv"))
        for p in files:
            t = p.read_text(encoding="utf-8")
            if "[⿰" not in t and not re.search(r"\[[⿱⿲⿳⿴⿵⿶⿷⿸⿹⿺⿻]", t):
                continue
            new = apply(t, fan if "_繁" in p.parts else jian)
            if new != t:
                p.write_text(new, encoding="utf-8"); n += 1
    print("改动文件", n)


if __name__ == "__main__":
    main(sys.argv[1:] or [ROOT / "sources", ROOT / "人物", ROOT / "家族"] + list((ROOT / "scripts").glob("jiaokan*.tsv")))
