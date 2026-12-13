"""史汉对照：列出汉书某卷每段中“史记无”的句子（按 4 字串覆盖率判断），并标出段中出现的已立传者。
用法: python3 scripts/shihan.py 卷 [--min 0.5] [--all]
  覆盖率 < min 的句子视为汉书独有（默认 0.5）；--all 连同与史记重合的段也列出概况。
供汉书阶段决定哪些内容补入已立传者正文（见编写规范“汉书阶段”）。"""
import argparse, re, sys, pickle
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from corpus import ROOT, juan_list, juan_paras

HAN = re.compile(r"[㐀-䶿一-鿿]")
CACHE = ROOT / ".cache_sj4.pkl"


def grams(t, n=4):
    t = "".join(HAN.findall(t))
    return {t[i:i + n] for i in range(len(t) - n + 1)}


def sj_grams():
    if CACHE.exists():
        return pickle.loads(CACHE.read_bytes())
    g = set()
    for j, _, paras in juan_list("史记"):
        for p in paras:
            g |= grams(p)
    CACHE.write_bytes(pickle.dumps(g))
    return g


def sents(p):
    return [x for x in re.split(r"(?<=[。！？；])", p) if x.strip()]


def built_names():
    import yaml
    out = {}
    for f in (ROOT / "人物").glob("*/*.md"):
        s = f.read_text(encoding="utf-8")
        m = re.match(r"---\n(.*?)\n---", s, re.S)
        if not m:
            continue
        y = yaml.safe_load(m.group(1))
        names = set([y.get("姓名")] + list(y.get("别称") or []) + list(y.get("检索词") or []))
        names = {n for n in names if n and len(n) >= 2}
        out[f.stem] = (names, set(y.get("检索排除") or []))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("juan"); ap.add_argument("--min", type=float, default=0.5); ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    G = sj_grams()
    B = built_names()
    for i, p in enumerate(juan_paras("汉书", a.juan), 1):
        ss = sents(p)
        cov = []
        for s in ss:
            g = grams(s)
            cov.append(len(g & G) / len(g) if g else 1.0)
        uniq = [s for s, c in zip(ss, cov) if c < a.min]
        tot = sum(len(grams(s)) for s in ss) or 1
        if not uniq and not a.all:
            continue
        who = sorted(k for k, (ns, ex) in B.items() if any(n in p for n in ns) and not any(e in p for e in ex))
        share = 1 - sum(len(grams(s)) for s in uniq) / tot
        print(f"## 汉书·{a.juan}·{i}  与史记重合约{share:.0%}  人物：{'、'.join(who[:12])}{'…' if len(who) > 12 else ''}")
        for s in uniq:
            print("  +", s)


if __name__ == "__main__":
    main()
