#!/usr/bin/env python3
"""全史扫描逐条复核的结果（docs/扫描复核.tsv）。

表的每行：编号、姓名、去向（后世/互见/排除）、定位、说明。
- 去向为“后世”“互见”者，定位为收入的那一条（书·卷·段｜原文）；
- 去向为“排除”者，说明其余命中为何不收，写入 YAML 全史扫描.排除。
凡在表中出现的编号，即视为已逐条复核（复核: true）。

用法：
  lizhuan.write_person 生成文件时自动读取（重跑批次不会丢失复核结果）；
  python3 scripts/scanreview.py      把表中结果补进现有人物文件（可重复运行），之后运行 reanchor.py。

立传后复核新人物（两步）：
  python3 scripts/scanreview.py 列出 SJ032          列出编号以 SJ032 开头、尚未复核者的全部命中（带序号）
  python3 scripts/scanreview.py 决定 决定.txt        按决定文件写入本表并补进人物文件
决定文件每行一人：“编号 互见 0,3 ; 后世 1,2” 或 “编号 无”（命中全不收）；序号即“列出”所示序号。
"""
import re
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TSV = ROOT / "docs" / "扫描复核.tsv"


@lru_cache(maxsize=None)
def load():
    out = {}
    if not TSV.exists():
        return out
    for ln in TSV.read_text(encoding="utf-8").splitlines():
        if ln.startswith("#") or ln.startswith("编号\t") or not ln.strip():
            continue
        c = (ln.split("\t") + [""] * 5)[:5]
        d = out.setdefault(c[0], {"姓名": c[1], "后世": [], "互见": [], "排除": ""})
        if c[2] in ("后世", "互见") and c[3]:
            d[c[2]].append(c[3])
        elif c[2] == "排除":
            d["排除"] = c[4]
    return out


def _key(l):
    return (l.split("｜")[0], l.split("｜", 1)[1].lstrip("“‘")[:8])


def merge(pid, houshi, huxian, scan_note):
    """write_person 用：并入复核结果。返回 (houshi, huxian, scan_note, reviewed或None)"""
    d = load().get(pid)
    if not d:
        return list(houshi), list(huxian), scan_note, None
    have = {_key(l) for l in list(houshi) + list(huxian) if "｜" in l}
    hs = list(houshi) + [l for l in d["后世"] if _key(l) not in have]
    hx = list(huxian) + [l for l in d["互见"] if _key(l) not in have]
    note = d["排除"] or scan_note
    if scan_note and scan_note not in ("无", note) and not scan_note.startswith("侯者年表中人，他书") and "褚先生补" not in scan_note:
        note = scan_note   # 立传时已有专门说明者，保留原说明
    return hs, hx, note, True


def _locs_in(text):
    """文件中已有的引文（定位符写法与 reanchor 后的“原文〔[书·卷·段](链接)〕”写法都认）"""
    have = {_key(l) for l in re.findall(r"([^\s\[>（(]+·[^\s\[]+·\d+(?:-\d+)?｜[^\]\n〔]+)", text)}
    have |= {(loc, t.lstrip("“‘")[:8]) for t, loc in re.findall(r"^> (.+?)〔\[([^\]｜]+)\]\(", text, re.M)}
    have |= {(loc, t.lstrip("“‘")[:8]) for t, loc in re.findall(r"^[->] (.+?)〔\[([^\]｜]+)\]\(", text, re.M)}
    return have


def _add_section(s, name, lines):
    if not lines:
        return s
    if f"\n## {name}\n" in s:
        head, tail = s.split(f"\n## {name}\n", 1)
        m = re.search(r"\n## ", tail)
        cut = m.start() + 1 if m else len(tail)
        sec = tail[:cut].rstrip("\n") + ("\n\n" if name == "后世" else "\n") + lines
        return head + f"\n## {name}\n" + sec + ("\n" + tail[cut:] if m else "")
    if name == "后世":   # 后世一节放在品评依据/互见之前
        for nxt in ("品评依据", "互见"):
            if f"\n## {nxt}\n" in s:
                a, b = s.split(f"\n## {nxt}\n", 1)
                return a.rstrip("\n") + f"\n\n## 后世\n\n{lines}\n## {nxt}\n" + b
    return s.rstrip("\n") + f"\n\n## {name}\n\n" + lines


def patch(path, d):
    s = path.read_text(encoding="utf-8")
    have = _locs_in(s)
    hs = [l for l in d["后世"] if _key(l) not in have]
    hx = [l for l in d["互见"] if _key(l) not in have]
    s2 = _add_section(s, "后世", "".join(f"> {l}\n\n" for l in hs).rstrip("\n") + "\n")  if hs else s
    s2 = _add_section(s2, "互见", "".join(f"- {l}\n" for l in hx)) if hx else s2
    # 全史扫描块
    _, head, body = s2.split("---\n", 2)
    sec = lambda t: body.split(f"## {t}\n", 1)[1].split("\n## ", 1)[0] if f"## {t}\n" in body else ""
    later = lambda t: len([x for x in re.findall(r"^(?:- |> )\[?([^·\s\[]+)·", sec(t), re.M) if x not in ("史记", "汉书", path.parent.name)])
    later_hs = len([x for x in re.findall(r"〔\[([^·\]]+)·", sec("后世")) if x not in ("史记", "汉书", path.parent.name)]) + later("后世")
    lines = head.splitlines()
    i = next((k for k, l in enumerate(lines) if l.startswith("全史扫描:")), None)
    if i is None:
        return False
    j = i + 1
    while j < len(lines) and lines[j].startswith("  "):
        j += 1
    blk = lines[i + 1:j]
    note = d["排除"]
    old = next((l.split(":", 1)[1].strip() for l in blk if l.startswith("  排除:")), "无")
    if old not in ("无", "") and not old.startswith("侯者年表中人，他书") and "褚先生补" not in old:
        note = old
    keep = [l for l in blk if not l.startswith(("  收入后世:", "  列入互见:", "  复核:", "  排除:"))]
    keep += [f"  收入后世: {later_hs}", f"  列入互见: {later('互见')}", "  复核: true", f"  排除: {note}"]
    new = lines[:i + 1] + keep + lines[j:]
    out = "---\n" + "\n".join(new) + "\n---\n" + body
    if out != path.read_text(encoding="utf-8"):
        path.write_text(out, encoding="utf-8")
        return True
    return False


def sync_juans(path):
    """出现卷补上正文中新引到的卷（只增不删）"""
    import yaml
    txt = path.read_text(encoding="utf-8")
    _, head, body = txt.split("---\n", 2)
    lines = head.splitlines()
    i = next((k for k, l in enumerate(lines) if l.startswith("出现卷:")), None)
    if i is None:
        return False
    j = i + 1
    while j < len(lines) and lines[j].startswith("  "):
        j += 1
    cur = yaml.safe_load("\n".join(lines[i:j]))["出现卷"] or {}
    cur = {k: [str(x) for x in v] for k, v in cur.items()}
    for b, jn in re.findall(r"\[([^·\[\]｜\s〔]+)·([^·\]｜]+)·\d", body):
        if jn not in cur.setdefault(b, []):
            cur[b].append(jn)
    blk = [f"  {b}: [" + ", ".join(f"'{x}'" for x in v) + "]" for b, v in cur.items()]
    if blk == lines[i + 1:j]:
        return False
    path.write_text("---\n" + "\n".join(lines[:i + 1] + blk + lines[j:]) + "\n---\n" + body, encoding="utf-8")
    return True


def main():
    import yaml
    data = load()
    n = miss = 0
    for f in sorted((ROOT / "人物").glob("*/*.md")):
        txt = f.read_text(encoding="utf-8")
        if not txt.startswith("---\n"):
            continue
        m = re.search(r"^id: (\S+)", txt, re.M)
        if m and m.group(1) in data:
            n += patch(f, data[m.group(1)])
            sync_juans(f)
    found = {re.search(r"^id: (\S+)", f.read_text(encoding="utf-8"), re.M).group(1)
             for f in (ROOT / "人物").glob("*/*.md") if re.search(r"^id: (\S+)", f.read_text(encoding="utf-8"), re.M)}
    miss = [k for k in data if k not in found]
    print("更新", n, "个文件；表中未找到文件者", len(miss), miss[:10])


def _person(pid):
    for f in sorted((ROOT / "人物").glob("*/*.md")):
        t = f.read_text(encoding="utf-8")
        if re.search(rf"^id: {re.escape(pid)}$", t, re.M):
            return f, t
    raise KeyError(pid)


def _meta(t):
    import yaml
    return yaml.safe_load(t.split("---\n")[1])


def _als(m):
    return [a for a in [m["姓名"].split("（")[0]] + list(m.get("别称") or []) + list(m.get("检索词") or []) if a and len(a) >= 2]


def list_todo(prefix):
    from scan import scan
    for f in sorted((ROOT / "人物").glob("*/*.md")):
        t = f.read_text(encoding="utf-8")
        m = re.search(r"^id: (\S+)", t, re.M)
        if not m or not m.group(1).startswith(prefix):
            continue
        meta = _meta(t); sc = meta.get("全史扫描") or {}
        if not isinstance(sc, dict) or sc.get("复核") is not False or not sc.get("命中"):
            continue
        _, hits, _ = scan(f)
        als = _als(meta)
        print(f"## {meta['id']} {meta['姓名']}（{meta.get('时代', '')}）{(meta.get('备注') or '')[:40]}")
        for i, (b, j, pn, _t, x) in enumerate(hits):
            k = min([x.find(a) for a in als if a in x] or [0])
            print(f"{i}|{b}{j}·{pn}|{x[max(0, k - 28):k + 34]}")


def decide(path):
    from scan import scan
    rows = {}
    for ln in Path(path).read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        pid, rest = ln.split(None, 1)
        f, t = _person(pid); meta = _meta(t)
        sel = {"后世": [], "互见": []}
        if rest.strip() != "无":
            for part in rest.split(";"):
                k, v = part.split()
                sel[k] += [int(x) for x in v.split(",")]
        _, hits, _ = scan(f)
        als = _als(meta); out = []
        for k in ("互见", "后世"):
            for i in sel[k]:
                b, j, pn, _t, x = hits[i]
                if len(x) > 120:
                    kk = min([x.find(a) for a in als if a in x] or [0])
                    x = x[max(0, kk - 40):kk + 50]
                out.append([pid, meta["姓名"], k, f"{b}·{j}·{pn}｜{x}", ""])
        note = "全史命中逐条看过，" + ("其余" if out else "") + "皆同名异人、字面误中或泛泛引用"
        out.append([pid, meta["姓名"], "排除", "", note])
        rows[pid] = out
    lines = TSV.read_text(encoding="utf-8").splitlines() if TSV.exists() else []
    keep = [l for l in lines if l.split("\t")[0] not in rows]
    for out in rows.values():
        keep += ["\t".join(str(c).replace("\t", " ") for c in r) for r in out]
    TSV.write_text("\n".join(keep) + "\n", encoding="utf-8")
    load.cache_clear()
    print("写入复核表", len(rows), "人")
    main()


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "scripts"))
    if len(sys.argv) > 2 and sys.argv[1] == "列出":
        list_todo(sys.argv[2])
    elif len(sys.argv) > 2 and sys.argv[1] == "决定":
        decide(sys.argv[2])
    else:
        main()
