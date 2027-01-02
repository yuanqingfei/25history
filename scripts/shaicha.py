#!/usr/bin/env python3
"""筛查人物页里常见的几类错误。只读不改；输出是“候选”，须逐条读原文再定。

用法：
  python3 scripts/shaicha.py                     全库筛查，结果写 .cache/shaicha/<类>.tsv
  python3 scripts/shaicha.py --书 宋书           只查首见该书的人物
  python3 scripts/shaicha.py --看 曹操 司马懿    过目清单：正文没写全名、靠别称匹配的“后世”“互见”条目

类别：
  重复  同节或低一级小节的引文被另一条完整包含（应删）
  单名  《百官公卿表》（汉书19下）里没写全名的条目：表只书“官名＋单名”，须核对年代
  长名  《宋史》以下，本名后面紧跟像名字的字（刘曜→刘曜唐、子贡→贝子贡噶）
  称号  称号被长称号套住（曹操的“武皇帝”配到“世祖武皇帝”）
  表缺  表格引文里找不到本人姓名的任何部分（跨段范围写宽了）
"""
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent))
import bodyline
from corpus import ROOT
from reanchor import HX_ITEM, item_loc

RANK = {"正文": 0, "后世": 1, "互见": 2}
LATE = {"宋史", "辽史", "金史", "元史", "明史", "清史稿"}
EARLY = {"史记", "汉书", "后汉书", "三国志"}
# 本名后面是这些字时，多半只是行文，不是更长的名字
STOP = set("之以为与等者也曰所及而不亦其于则乃皆又使将并相共自言云事传书议故后时尝有无在至从亲虽若如犹被见先复请奏上疏表谓称赞论诗赋集卷"
           "公侯王帝兄弟父子母妻女孙氏生死薨卒立封拜迁令守尉军庙祠墓")
TITLE = re.compile(r"(皇帝|帝|祖|宗|宣王|孝武|皇后|太后)$")
POST = set("孝昭武文宣元景成明章和安顺桓灵献怀惠穆简哀庄敬肃懿僖光烈")
TEMPLE = ("世祖", "世宗", "高祖", "高宗", "中宗", "肃宗", "显宗", "太宗", "烈祖", "太祖")
DYN = set("元清宋辽金魏齐梁陈周隋唐明晋燕秦赵凉夏")


def loc_of(line):
    """正文引文行的定位符；两种写法（“> 原文〔[定位]〕”与“- [定位｜起…止]”）都要认"""
    s = line.strip()
    r = bodyline.parse_line(s)
    if r:
        return r[0]
    m = HX_ITEM.match(s)
    return item_loc(m) if m else None


def person(path):
    """→ (meta, [(节, 行, 定位, 键, (起,止), 引文)])"""
    _, head, body = path.read_text(encoding="utf-8").split("---\n", 2)
    meta = yaml.safe_load(head)
    sec, out = "正文", []
    for line in body.split("\n"):
        if line.startswith("## "):
            sec = line[3:].strip()
            if sec not in RANK and sec != "品评依据":
                sec = "正文"
        loc = loc_of(line)
        if not loc:
            continue
        try:
            key, span = bodyline.span(loc)
            text = bodyline.resolve(loc)[0]
        except Exception as e:                                   # 定位符坏了归 verify.py 管
            print(f"无法解析 {path.stem}: {line[:60]} ({e})", file=sys.stderr)
            continue
        out.append((sec, line, loc, key, span, text))
    return meta, out


def names_of(meta):
    base = meta["姓名"].split("（")[0]
    zi = str(meta.get("字") or "").split("、")
    return base, [n for n in [base, *zi, *(str(a) for a in meta.get("别称") or [])] if n]


def check(meta, entries):
    base, names = names_of(meta)
    found = []
    for i, (sec, line, loc, key, (a, b), text) in enumerate(entries):
        if sec == "品评依据":
            continue
        book = loc.split("·")[0]
        for j, (s2, _, _, k2, (x, y), _) in enumerate(entries):
            if j != i and s2 in RANK and k2 == key and x <= a and b <= y and RANK[s2] <= RANK[sec] \
                    and ((x, y) != (a, b) or RANK[s2] < RANK[sec] or j < i):
                found.append(("重复", sec, line))
                break
        if loc.startswith("汉书·19下·") and base not in line:
            found.append(("单名", sec, line))
        if "｜" in text and not any(n in text for n in (*names, base[1:], base[2:]) if n):
            found.append(("表缺", sec, line))
        if sec not in ("后世", "互见"):
            continue
        if book in LATE and 2 <= len(base) <= 3 and "卷" not in text:
            ends = [m.end() for m in re.finditer(re.escape(base), text)]
            if ends and all(e < len(text) and "一" <= text[e] <= "鿿" and text[e] not in STOP for e in ends):
                found.append(("长名", sec, line))
        if base not in text:
            hits = [(n, m.start()) for n in names if n != base for m in re.finditer(re.escape(n), text)]
            # 被本人更长的称呼包住的短称呼不单独判
            rest = [(n, p) for n, p in hits
                    if not any(o != n and n in o and q <= p and p + len(n) <= q + len(o) for o, q in hits)]
            if rest and all(wrapped(meta, names, n, p, text) for n, p in rest):
                found.append(("称号", sec, line))
    return found


def wrapped(meta, names, title, pos, text):
    """称号前面还接着别的庙号、谥字或朝代名，多半是另一个皇帝"""
    if not TITLE.search(title):
        return False
    before = text[max(0, pos - 2):pos]
    if title in TEMPLE:
        return bool(before) and before[-1] in DYN and before[-1] != str(meta.get("时代", ""))[:1]
    if before in TEMPLE and before not in names:
        return True
    return bool(before) and before[-1] in POST and not (before[-1] == "孝" and title.startswith("武"))


def review(who):
    """过目清单：一人一组，每条一行，只截称呼前后各十八字"""
    for name in who:
        paths = sorted((ROOT / "人物").rglob(name + ".md"))
        if not paths:
            print("未找到", name)
            continue
        meta, entries = person(paths[0])
        base, names = names_of(meta)
        pick = [e for e in entries if e[0] in ("后世", "互见") and base not in e[5]
                and (e[0] == "后世" or e[2].split("·")[0] not in EARLY)]
        print(f"## {name}：{len(pick)}/{len(entries)} 条")
        for sec, _, loc, _, _, text in pick:
            p, n = next(((text.find(n), n) for n in sorted(names, key=len, reverse=True) if n in text), (0, ""))
            print(sec[0], loc.split("｜")[0], text[max(0, p - 18):p + len(n) + 18].replace("\n", ""), sep="｜")


def main(argv):
    if argv[:1] == ["--看"]:
        return review(argv[1:])
    book = argv[1] if argv[:1] == ["--书"] else None
    rows = {k: [] for k in ("重复", "单名", "长名", "称号", "表缺")}
    for path in bodyline.all_files():
        if book and path.parent.name != book:
            continue
        meta, entries = person(path)
        if meta and meta.get("姓名"):
            for kind, sec, line in check(meta, entries):
                rows[kind].append(f"{path.parent.name}/{path.stem}\t{sec}\t{line.split('](../')[0][:160]}")
    out = ROOT / ".cache" / "shaicha"
    out.mkdir(parents=True, exist_ok=True)
    for kind, lines in rows.items():
        (out / f"{kind}.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(kind, len(lines))
    print("结果在", out)


if __name__ == "__main__":
    main(sys.argv[1:])
