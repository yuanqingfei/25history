"""列出某书人物在后出诸史中命中检索词、而人物文件尚未引到该段的句子（一次扫完全书人物，约半分钟）。只供逐条判断，不自动收入。
用法: python3 scripts/tools/漏收.py 晋书 [编号或正名…]     不给人名则只列各人未引句数，多者在前
      python3 scripts/tools/漏收.py 晋书 --立传             只列后史段首即为其名者（多为后史本传，宜先看）
依赖: pip install pyahocorasick
"""
import re, sys, yaml
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ahocorasick
from corpus import ROOT, juan_list
from scan import ORDER, sentence

LOC = re.compile(r"([\u4e00-\u9fff]+·\d+[上中下附\d]*)·(\d+)(?:-(\d+))?")


def cited(body):
    out = set()
    for j, a, b in LOC.findall(body):
        out |= {f"{j}·{n}" for n in range(int(a), int(b or a) + 1)}
    return out


def collect(book):
    people, terms = {}, {}
    for f in sorted((ROOT / "人物" / book).glob("*.md")):
        head, body = f.read_text(encoding="utf-8").split("---\n", 2)[1:]
        m = yaml.safe_load(head)
        ws = m.get("检索词") or [m["姓名"]] + [a for a in m.get("别称") or [] if len(a) > 1]
        people[m["id"]] = {"名": m["姓名"], "文件": f, "备注": str(m.get("备注") or ""), "已引": cited(body),
                           "排除": [re.compile(x) for x in m.get("检索排除") or []], "句": []}
        for w in set(map(str, ws)):
            terms.setdefault(w, []).append(m["id"])
    ac = ahocorasick.Automaton()
    for w in terms:
        ac.add_word(w, w)
    ac.make_automaton()
    for b in ORDER[ORDER.index(book) + 1:]:
        for j, _, ps in juan_list(b):
            for n, p in enumerate(ps, 1):
                loc = f"{b}·{j}·{n}"
                for e, w in ac.iter(p):
                    i = e - len(w) + 1
                    ctx = p[max(0, i - 6):e + 7]
                    a, z = sentence(p, i, e + 1)
                    for pid in terms[w]:
                        q = people[pid]
                        if loc in q["已引"] or any(x.search(ctx) for x in q["排除"]):
                            continue
                        h = (loc, p[a:z].lstrip("”’"), w, i <= 6 and bool(re.match(r"[，,]?(?:字|本|其先|.{1,8}人也|者，)", p[e + 1:e + 14])))
                        if h not in q["句"][-3:]:
                            q["句"].append(h)
    return people


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    book, rest = args[0], args[1:]
    P = collect(book)
    head = rest == ["--立传"]
    if not rest:
        for pid, q in sorted(P.items(), key=lambda x: -len(x[1]["句"])):
            if q["句"]:
                print(pid, q["名"], len(q["句"]), sep="\t")
    for pid, q in P.items():
        if head or pid in rest or q["名"] in rest:
            hs = [(k, h) for k, h in enumerate(q["句"]) if h[3] or not head]
            if hs:
                print(f"## {pid} {q['名']} {q['备注'][:40]}")
            for k, (loc, s, w, _) in hs:
                i = s.find(w)
                print(f"{k}|{loc}|{s[max(0, i - 24):i + len(w) + 40]}")
