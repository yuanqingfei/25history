"""史记卷22 汉兴以来将相名臣年表：逐年各栏（大事、相位、将位、御史大夫位）中所及已立传之汉人，补入互见。
只取全名或别称（二字以上、唯一、时代属汉者）；表中人多有本传，待本传卷。"""
import re, sys, glob, collections, yaml; sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from corpus import juan_paras, ROOT
from stubkit import L
from addhx import add
T = juan_paras("史记", "22")
SKIP = {"太子", "皇太子", "丞相", "太尉", "相国", "御史大夫", "大将军", "将军", "皇后", "太后", "皇帝", "上将军", "代王", "燕王", "赵王", "楚王", "齐王",
        "梁王", "淮南王", "吴王", "长沙王", "太上皇", "汉王", "沛公", "天子", "单于"}
A = collections.defaultdict(set)
for f in glob.glob(str(ROOT / "人物/史记/*.md")):
    s = open(f, encoding="utf-8").read()
    m = yaml.safe_load(s.split("---")[1]); fn = f.split("/")[-1][:-3]
    if "汉" not in str(m.get("时代", "")):
        continue
    for a in [m.get("姓名")] + list(m.get("别称") or []):
        a = str(a or "")
        if len(a) >= 2 and a not in SKIP and not a.endswith(("侯", "王", "将军")) and a not in ("孝景", "食其"):   # 封号、官号多指他人
            A[a].add(fn)
A = {a: next(iter(fs)) for a, fs in A.items() if len(fs) == 1}
n = 0
for pn, row in enumerate(T, 1):
    c = row.split("｜")
    if len(c) < 4 or not re.match(r"^\d+$", c[0]):
        continue
    for k in range(2, len(c)):
        v = c[k].strip()
        if not v or re.match(r"^[一二三四五六七八九十。]*$", v):
            continue
        for nm in sorted({f for a, f in A.items() if a in v}):
            m = re.search(r"（(.+?)(侯|王|君)?）$", nm)       # 以封国区别之同名者，格中须见其国
            if m and m.group(1) not in v and "妻" not in nm:
                continue
            n += add(nm, L("史记", "22", pn, v))
print("补互见", n, "条")
