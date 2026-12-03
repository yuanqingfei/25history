#!/usr/bin/env python3
"""全史扫描逐条复核的结果（docs/扫描复核.tsv）。

表的每行：编号、姓名、去向（后世/互见/排除）、定位、说明。
- 去向为“后世”“互见”者，定位为收入的那一条（书·卷·段｜原文）；
- 去向为“排除”者，说明其余命中为何不收，写入 YAML 全史扫描.排除。
凡在表中出现的编号，即视为已逐条复核（复核: true）。

用法：
  lizhuan.write_person 生成文件时自动读取（重跑批次不会丢失复核结果）；
  python3 scripts/scanreview.py      把表中结果补进现有人物文件（可重复运行），之后运行 reanchor.py。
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
    later = lambda t: len([x for x in re.findall(r"^(?:- |> )\[?([^·\s\[]+)·", sec(t), re.M) if x not in ("史记", "汉书")])
    later_hs = len([x for x in re.findall(r"〔\[([^·\]]+)·", sec("后世")) if x not in ("史记", "汉书")]) + later("后世")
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


if __name__ == "__main__":
    main()
