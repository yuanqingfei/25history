"""把维基文库的表格补进 TLS 主底本（TLS 的“表”卷只剩序言，表格内容缺失）。

在 sources/_繁/... 之前的导入阶段运行（主底本刚由 import_tls.py 写入 sources/<书名>/，尚未转简体）：
  python3 scripts/import_tables.py <书名> <维基书名> <起-止>
做法：
- 每个表卷保留 TLS 的序言段落，在其后追加维基文库同卷的表格部分（每行一段，单元格以“｜”分隔）。
- 维基文库页名 卷015 / 卷015b 分别对应上、下卷（TLS 有上下分卷时）；同一行在下卷页出现的，不再补入上卷。
- 去掉注文（〈…〉中的内容，即颜师古注等）；去掉维基文库编者加的“西元”列；去掉全空的行。
- 表格前紧挨着的小标题（如“高祖系王子侯表”）一并补入。
- 在 sources/<书名>/来源.tsv 中注明“表格据维基文库”。
"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from corpus import ROOT, SOURCES

NOTE = re.compile(r"〈[^〈〉]*〉")


def clean(p):
    p = NOTE.sub("", p)
    return p.strip()


def table_part(lines):
    paras = [clean(l) for l in lines[1:] if l.strip()]
    paras = [p for p in paras if p]
    first = next((i for i, p in enumerate(paras) if "｜" in p), None)
    if first is None:
        return []
    s = first
    while s > 0 and len(paras[s - 1]) <= 16 and "。" not in paras[s - 1] and "曰" not in paras[s - 1]:
        s -= 1
    out, drop_first = [], False
    for p in paras[s:]:
        if "｜" not in p:
            drop_first = False
            out.append(p)
            continue
        cells = p.split("｜")
        if cells[0] in ("西元", "公元"):
            drop_first = True
        if drop_first:
            cells = cells[1:]
        if any(c.strip() for c in cells):
            out.append("｜".join(cells))
    return out


def main(book, wiki, rng):
    lo, hi = map(int, rng.split("-"))
    src = ROOT / "底本" / "维基文库" / wiki
    dst = SOURCES / book
    rev = {}
    mf = src / "manifest.tsv"
    for ln in mf.read_text(encoding="utf-8").splitlines() if mf.exists() else []:
        c = ln.split("\t"); rev[c[1]] = (c[4], c[2])
    stems = sorted(f.stem for f in src.glob("[0-9]*.md") if lo <= int(f.stem[:3]) <= hi)
    prov = {}
    pv = dst / "来源.tsv"
    for ln in pv.read_text(encoding="utf-8").splitlines() if pv.exists() else []:
        prov[ln.split("\t")[0]] = ln
    n_rows = 0
    for st in stems:
        num, suf = st[:3], st[3:]
        if suf == "b":
            label = num + "下"
        elif suf == "" and (src / f"{num}b.md").exists():
            label = num + "上"
        else:
            label = st
        f = dst / f"{label}.md"
        if not f.exists():
            print(f"  ！主底本没有 {book} {label}，跳过"); continue
        rows = table_part((src / f"{st}.md").read_text(encoding="utf-8").split("\n"))
        if suf == "" and (src / f"{num}b.md").exists():
            other = set(table_part((src / f"{num}b.md").read_text(encoding="utf-8").split("\n")))
            rows = [r for r in rows if r not in other]
        if not rows:
            continue
        txt = f.read_text(encoding="utf-8").rstrip("\n")
        f.write_text(txt + "\n\n" + "\n\n".join(rows) + "\n", encoding="utf-8")
        url, rid = rev.get(st, ("", ""))
        prov[label] = (prov.get(label, f"{label}\tTLS\t\t").rstrip("\n")
                       + f"\t表格据维基文库 {url} revid={rid}")
        n_rows += len(rows)
        print(f"  {book} 卷{label}：补入表格 {len(rows)} 行（据维基文库 {st}）")
    pv.write_text("".join(v + "\n" for _, v in sorted(prov.items())), encoding="utf-8")
    print(f"{book}：共补入表格 {n_rows} 行")


if __name__ == "__main__":
    main(*sys.argv[1:4])
