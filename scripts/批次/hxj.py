"""汉书（或他书）某卷：给段中出现的已立传者自动补互见（每人每段一条，取含其名之句）。
只用姓名与别称（≥2字）；一名对应多个人物文件者跳过（须手工补）；长名先匹配并遮蔽，免得“李广利”误中“李广”。
hx_juan(书, 卷, skip=(文件名…), extra_skip_names=(…), dry=False) → {文件名: [定位符…]}"""
import re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "scripts" / "批次"))
import yaml
from corpus import juan_paras
from lizhuan import S
from addhx import add

_IDX = None
ERA = re.compile(r"秦|楚汉|汉|新莽|新朝")   # 汉书所涉时代；他书可改
DIHAO = re.compile(r"^(孝[一-鿿]{1,2}(皇帝|帝)?|[高惠文景武昭宣元成哀平]帝|[高惠文景武昭宣元成哀平]皇帝|高后|吕太后)$")


def ok_alias(a, xm):
    """别称能否用于自动匹配：帝号；或≥3字且含本名之字；或2字而首字同姓。称号（赵王、大将军、公主之类）不用。"""
    if DIHAO.match(a):
        return True
    core = set(xm) - set("王侯公君子氏帝后夫人太皇大小将军相国尉史令中母女")
    if len(a) >= 3:
        return bool(core & set(a))
    return bool(xm) and a[0] == xm[0] and a[0] not in "王刘陈张李赵"


def index():
    global _IDX
    if _IDX is None:
        names = {}
        for f in (ROOT / "人物").glob("*/*.md"):
            s = f.read_text(encoding="utf-8")
            m = re.match(r"---\n(.*?)\n---", s, re.S)
            if not m:
                continue
            y = yaml.safe_load(m.group(1))
            if y.get("无名") or (ERA and not ERA.search(str(y.get("时代") or ""))):
                continue
            xm = y.get("姓名") or ""
            for n in set([xm] + list(y.get("别称") or [])):
                if n and len(n) >= 2 and (n == xm or ok_alias(n, xm)):
                    names.setdefault(n, set()).add((f.parent.name, f.stem))
        _IDX = names
    return _IDX


def hx_juan(book, juan, skip=(), extra_skip_names=(), dry=False):
    idx = index()
    order = sorted((n for n in idx if len(idx[n]) == 1 and n not in extra_skip_names), key=len, reverse=True)
    amb = sorted((n for n in idx if len(idx[n]) > 1), key=len, reverse=True)
    out = {}
    for i, p in enumerate(juan_paras(book, juan), 1):
        t = p
        for n in amb:   # 多义名先遮蔽，免得其中的短名被误认
            if len(n) >= 3 and n in t:
                t = t.replace(n, "□" * len(n))
        seen = set()
        for n in order:
            if n in t:
                bk, stem = next(iter(idx[n]))
                if len(n) == 2 and all(t[m.end():m.end() + 1] in ("侯", "君") for m in re.finditer(n, t)):
                    continue   # “成信侯”之类封号
                if len(n) == 2:
                    def _bad(m):
                        a, b = m.start(), m.end()
                        three = {t[a - 1:b] if a > 0 else "", t[a:b + 1]}
                        if any(x in idx for x in three if len(x) == 3):
                            return True   # 实为他人三字名之一部分（如“田广明”中的“田广”）
                        return a > 0 and t[a - 1] in "王侯君" and n[0] == "王"
                    if all(_bad(m) for m in re.finditer(n, t)):
                        continue
                if len(n) == 2 and n.endswith("帝") and all(m.start() > 0 and re.match(r"[一-鿿]", t[m.start() - 1]) for m in re.finditer(n, t)):
                    continue   # “南武帝”中的“武帝”
                t = t.replace(n, "□" * len(n))
                if stem in skip or stem in seen:
                    continue
                seen.add(stem)
                try:
                    loc = S(book, juan, i, n)
                except Exception:
                    continue
                out.setdefault((bk, stem), []).append(loc)
    if not dry:
        n = 0
        for (bk, stem), locs in out.items():
            n += add(stem, *locs, book=bk)
        return out, n
    return out, 0
