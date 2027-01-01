"""回归测试：把已判定过的误例、共引、合并和世系结论固定下来，防止以后改动时重犯。

用法（仓库根目录）：
    python3 scripts/回归.py            查数据（约半分钟，网站构建前自动运行）
    python3 scripts/回归.py --网站      查生成好的 _site/：旧网址跳转、数据接口、站内链接

数据来源：
- docs/同名引文复核.tsv、docs/同名引文重叠复核.tsv：判归一人的，另一人不得再引；判为共引的，各人都须保留。
- docs/互见排除.tsv：误中的条目不得再出现在互见。
- docs/裁定.tsv：用户的确认与改判须与人物文件的品评一致。
- docs/旧编号.tsv：旧编号、旧家族名都须有现存的去处。
- docs/回归用例.tsv：手写用例，列为 类、对象、期望、说明。类有：
    父、母      对象之父、母须为期望者（凡记其父母的家族文件都要合）
    非父、非母  对象之父、母不得为期望者
    分立        两个编号须各有其人，不得合并
    同族、非同族  对象须在（不得在）期望的家族文件中
    生、卒      生年、卒年（公元栏去掉月日与“？”）须为期望者，如 83、前14
    含、不含    人物文件须引（不得引）期望的“书·卷·段｜文字”
- 家族结构：成员不重复，父母须在本族，世代须合（史书本就错代的见 CUODAI）。
改判旧结论时，先改上述表格，再改人物、家族文件。
"""
import collections
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bodyline import parse_line
from corpus import ROOT
from reanchor import split_huxian, split_section
from refs import resolve

ID = r"[A-Z]+\d+-\d+"
Loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
# 母与子女按史文相隔不止一代（续嫁前夫之孙辈），不查
CUODAI = {("少夫", "刘细君"), ("鸱靡", "解忧"), ("须卜居次云", "王樯"), ("当于居次", "王樯")}
ERR = []


def err(*a):
    ERR.append(" ".join(map(str, a)))


def tsv(name):
    L = [ln.split("\t") for ln in (ROOT / "docs" / name).read_text(encoding="utf-8").splitlines() if ln.strip()]
    return [dict(zip(L[0], r + [""] * (len(L[0]) - len(r)))) for r in L[1:]]


def people():
    out = {}
    for f in sorted((ROOT / "人物").glob("*/[!_]*.md")):
        t = f.read_text(encoding="utf-8")
        i = re.search(r"(?m)^id: (\S+)", t)[1]
        if i in out:
            err("编号重复", i, f.name, out[i][0].name)
        out[i] = (f, t)
    return out


class Quotes:
    """某人所引的（书·卷·段, 展开文字, 节）。"""
    def __init__(self, ren):
        self.ren, self.memo = ren, {}

    def __call__(self, i):
        if i not in self.memo:
            out = []
            body, links = split_huxian(self.ren[i][1].split("---\n", 2)[2])
            main, hou = split_section(body, "后世") if "\n## 后世" in body else (body, [])
            for loc, sec in [(r[0], "正文") for r in map(parse_line, body.splitlines()) if r] + [(x, "互见") for x in links]:
                text, _ = resolve(loc)
                out.append((loc.split("｜")[0], text, sec))
            self.memo[i] = out
        return self.memo[i]

    def cites(self, i, pos, text="", sec=None):
        b, j, p = pos.split("·")
        for loc, t, s in self(i):
            bb, jj, pp = loc.split("·")
            lo, hi = (pp.split("-") * 2)[:2]
            if (bb, jj) == (b, j) and int(lo) <= int(p.split("-")[0]) <= int(hi) and text in t and sec in (None, s):
                return True
        return False


def core(s):
    """摘录首尾的省略号去掉；中间有省略号的取最长一截。"""
    return max(re.split(r"…+", s), key=len).strip()


def test_tongming(Q, ren):
    n = 0
    for r in tsv("同名引文复核.tsv"):
        ids, keep, w = re.findall(ID, r["原引编号"]), re.findall(ID, r["保留编号或处理"]), core(r["引文摘录"])
        if keep:
            for i in set(ids) - set(keep):
                n += 1
                if i in ren and Q.cites(i, r["位置"], w):
                    err("同名误引", i, r["同名"], r["位置"], w[:20], "应只归", "、".join(keep))
        elif r["保留编号或处理"] == "共引":
            for i in ids:
                n += 1
                if not Q.cites(i, r["位置"]):
                    err("共引脱落", i, r["同名"], r["位置"], w[:20])
    for r in tsv("同名引文重叠复核.tsv"):
        keep = re.findall(ID, r["保留编号或处理"])
        for k in "甲乙":
            i, w = r["编号" + k], core(r["引文" + k + "摘录"])
            if keep and i not in keep and i in ren:
                n += 1
                if Q.cites(i, r["位置" + k], w):
                    err("同名误引", i, r["同名"], r["位置" + k], w[:20], "应只归", "、".join(keep))
            elif r["保留编号或处理"] == "共引":
                n += 1
                if not Q.cites(i, r["位置" + k]):
                    err("共引脱落", i, r["同名"], r["位置" + k])
    return n


def test_paichu(Q, ren):
    stem = collections.defaultdict(list)
    for i, (f, _) in ren.items():
        stem[f.stem].append(i)
    n = 0
    for r in tsv("互见排除.tsv"):
        for i in stem.get(r["正名"], []) if len(stem.get(r["正名"], [])) == 1 else []:
            n += 1
            if Q.cites(i, r["位置"], sec="互见"):
                err("误中复现", i, r["正名"], r["位置"], r["说明"][:30])
    return n


def test_caiding(ren):
    n = 0
    for r in tsv("裁定.tsv"):
        if r["处理"] in ("确认", "改判") and r["编号"] in ren:
            n += 1
            v = re.search(r"(?m)^品评: (\S+)", ren[r["编号"]][1])[1]
            if r["品评"] and v != r["品评"]:
                err("与裁定不符", r["编号"], r["姓名"], "裁定", r["品评"], "现为", v)
    return n


def test_jiu(ren, fams):
    rows = tsv("旧编号.tsv")
    old = {(r["类"], r["旧"]): r["新"] for r in rows}
    for (k, a), b in old.items():
        now = ren if k == "人物" else fams
        if a in now:
            err("旧编号仍在用", k, a)
        if b not in now:
            err("旧编号无去处", k, a, "→", b)
    for f in (ROOT / "人物").glob("*/_*人物表.tsv"):
        for a in re.findall(rf"原编号({ID})", f.read_text(encoding="utf-8")):
            if ("人物", a) not in old:
                err("旧编号未登记", a, f.name, "（补入 docs/旧编号.tsv）")
    return len(rows)


def load_fams():
    return {f.stem: yaml.load(f.read_text(encoding="utf-8").split("---\n")[1], Loader)["成员"] for f in sorted((ROOT / "家族").glob("*.md"))}


def test_jiazu(fams, ren):
    n = 0
    for name, L in fams.items():
        M = {x["id"]: x for x in L}
        if len(M) != len(L):
            err("家族成员重复", name, [i for i, c in collections.Counter(x["id"] for x in L).items() if c > 1])
        for x in L:
            n += 1
            for k in ("父", "母"):
                p = x.get(k)
                if not p:
                    continue
                if p not in M:
                    err("父母不在本族", name, x["姓名"], k, p)
                    continue
                a, b = x.get("世代"), M[p].get("世代")
                pair = (x["姓名"].split("（")[0], M[p]["姓名"].split("（")[0])
                if isinstance(a, int) and isinstance(b, int) and a != b + 1 and pair not in CUODAI:
                    err("世代不合", name, x["姓名"], a, k, M[p]["姓名"], b)
            if x.get("父") and x.get("父") == x.get("母"):
                err("父母同一人", name, x["姓名"])
    return n


def test_yongli(Q, ren, fams):
    rows = tsv("回归用例.tsv")
    for r in rows:
        k, a, b, why = r["类"], r["对象"], r["期望"], r["说明"]
        if k in ("父", "母", "非父", "非母"):
            got = {x.get(k[-1]) for L in fams.values() for x in L if x["id"] == a} - {None}
            if k[0] == "非" and b in got or k[0] != "非" and got != {b}:
                err("世系回归", k, a, "期望", b, "现为", got or "无", why)
        elif k == "分立":
            if a not in ren or b not in ren:
                err("误合", a, b, why)
        elif k == "同族":
            if a not in {x["id"] for x in fams.get(b, [])}:
                err("家族脱漏", a, "不在", b, why)
        elif k == "非同族":
            if a in {x["id"] for x in fams.get(b, [])}:
                err("家族误并", a, "在", b, why)
        elif k in ("生", "卒"):
            z = re.search(rf"(?m)^  {k}:\n    公元: .*?(前?\d+)年", ren[a][1]) if a in ren else None
            if not z or z[1] != b:
                err("生卒回归", a, k, "期望", b, "现为", z and z[1], why)
        elif k in ("含", "不含"):
            pos, _, w = b.partition("｜")
            if a not in ren or Q.cites(a, pos, w) != (k == "含"):
                err("引文回归", a, k, b, why)
        else:
            err("回归用例类别不明", k)
    return len(rows)


# 时间轴：编号 → 须有、不得有的公元年
SHIJIAN = {"HHS047-001": ({62, 73, 78, 80, 83, 90}, {130 - 1}), "SJ006-002": ({-237, -213, -208}, {-259}), "JS065-001": ({339}, {307})}


def test_shijian():
    import build_site as B
    import shijian
    for p in sorted((ROOT / "人物").glob("*/[!_]*.md")):
        if re.search(r"(?m)^id: (\S+)", p.read_text(encoding="utf-8")[:300])[1] not in SHIJIAN:
            continue
        meta, body = B.read_doc(p)
        yes, no = SHIJIAN[meta["id"]]
        got = {e[0] for e in shijian.events(meta, B.parse_body(body), B.period)}
        if yes - got or no & got:
            err("时间轴", meta["姓名"], "缺", sorted(yes - got), "误", sorted(no & got))
    return len(SHIJIAN)


def test_guanxi(fams, ren):
    """亲属称谓须能换成步子；换不成的（X）应极少"""
    import guanxi
    E = guanxi.edges([(None, {"成员": L}, None) for L in fams.values()], ren)
    bad = sorted({e[2] for e in E if e[3] == "X"})
    if len(bad) > 10:
        err("关系查询", "未识别的亲属称谓", bad)
    return len(E)


def data():
    ren, fams = people(), load_fams()
    Q = Quotes(ren)
    print("回归：同名引文", test_tongming(Q, ren), "，互见排除", test_paichu(Q, ren), "，裁定", test_caiding(ren),
          "，旧编号", test_jiu(ren, fams), "，家族成员", test_jiazu(fams, ren), "，手写用例", test_yongli(Q, ren, fams),
          "，时间轴", test_shijian(), "，亲属记录", test_guanxi(fams, ren))


def site():
    out = ROOT / "_site"
    ren = {re.search(r"(?m)^id: (\S+)", f.read_text(encoding="utf-8"))[1] for f in (ROOT / "人物").glob("*/[!_]*.md")}
    fams = {f.stem for f in (ROOT / "家族").glob("*.md")}
    have = {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()}
    for d, want in (("p", ren), ("f", fams)):
        for x in want:
            for p in (f"{d}/{x}.html", f"api/{d}/{x}.json"):
                if p not in have:
                    err("缺网页或接口", p)
    for r in tsv("旧编号.tsv"):
        d = "p" if r["类"] == "人物" else "f"
        p, q = out / d / f"{r['旧']}.html", out / "api" / d / f"{r['旧']}.json"
        if not p.exists() or f"url={r['新']}.html" not in p.read_text(encoding="utf-8"):
            err("旧网址未跳转", p.name)
        if not q.exists() or json.loads(q.read_text(encoding="utf-8")).get("moved_to") != r["新"]:
            err("旧接口未指明去处", q.name)
    idx = json.loads((out / "api" / "index.json").read_text(encoding="utf-8"))["counts"]
    if (idx["人物"], idx["家族"]) != (len(ren), len(fams)):
        err("接口计数不符", idx, len(ren), len(fams))
    js = (out / "t2s.js").read_text(encoding="utf-8")       # 繁简表须按字（不是按 UTF-16 码位）成对，曾因此错位，“诸葛亮”搜不到
    T = re.search(r'T2S="([^"]*)"', js)[1]
    T = dict(zip(T[::2], T[1::2]))
    if "Array.from(T2S)" not in js or T.get("諸") != "诸" or T.get("龍") != "龙" or {"诸", "葛", "司", "马", "达"} & set(T):
        err("繁简表错位")
    n, bad = 0, collections.Counter()
    for p in have:
        if not p.endswith(".html"):
            continue
        base = p.split("/")[:-1]
        for h in set(re.findall(r'(?<!data-)href="([^"#?]+)', (out / p).read_text(encoding="utf-8"))):
            if re.match(r"[a-z]+:|//|/", h) or h.startswith("pagefind/") or "${" in h or "'" in h:
                continue
            parts = list(base)
            for s in unquote(h.replace("&amp;", "&")).split("/"):
                if s == "..":
                    parts = parts[:-1]
                elif s not in (".", ""):
                    parts.append(s)
            t = "/".join(parts)
            n += 1
            if t not in have and f"{t}/index.html".lstrip("/") not in have:
                bad[t] += 1
                if bad[t] == 1:
                    err("断链", p, "→", t)
    print("回归：站内链接", n, "，断链目标", len(bad))


if __name__ == "__main__":
    site() if "--网站" in sys.argv else data()
    for e in ERR[:80]:
        print("错误:", e)
    print("回归测试", f"未通过，{len(ERR)} 处" if ERR else "通过")
    sys.exit(bool(ERR))
