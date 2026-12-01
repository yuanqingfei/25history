"""史记卷16 秦楚之际月表：按栏位主人及格中所及之人，补入已立传者互见。
栏主未立传者（陈涉、武臣、赵歇、诸田、魏咎、魏豹、韩成、英布、张耳、陈余、韩信、彭越、卢绾等）待其世家、列传立传时引入"""
import re, sys, glob, collections, yaml; sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from corpus import juan_paras, ROOT
from stubkit import L
from addhx import add
T = juan_paras("史记", "16")
BARE = re.compile(r"^[元一二三四五六七八九十端后正年月。]*$")
# 栏位主人：栏号 → [(起段, 止段, 文件名)]
HOLD = {1: [(7, 32, "秦二世"), (34, 37, "子婴")], 2: [(13, 17, "景驹"), (18, 37, "楚怀王（心）")], 3: [(9, 21, "项梁"), (22, 37, "项籍")],
        6: [(9, 37, "刘邦")], 7: [(9, 37, "韩广")]}
HOLD2 = {1: [(40, 49, "楚怀王（心）")], 2: [(40, 88, "项籍")], 3: [(40, 98, "吴芮")], 4: [(40, 71, "共敖"), (72, 89, "驩（临江王）")],
         8: [(40, 44, "田都")], 9: [(40, 46, "田安")], 11: [(40, 98, "刘邦")], 12: [(40, 58, "章邯")], 13: [(40, 48, "司马欣")], 14: [(40, 48, "董翳")],
         15: [(40, 97, "臧荼")], 16: [(40, 48, "韩广")], 18: [(40, 54, "司马卬")], 19: [(47, 49, "郑昌")], 20: [(40, 50, "申阳"), (89, 95, "吴芮")]}
for k, v in HOLD2.items():
    HOLD.setdefault(k, []).extend(v)
# 格中人名 → 文件（取已立传者姓名、别称；泛称及误配者除外）
SKIP = {"楚王", "燕王", "上将军", "代王", "太子", "景王", "文王", "成王", "临江王"}
A = collections.defaultdict(set)
for f in glob.glob(str(ROOT / "人物/史记/*.md")):
    s = open(f, encoding="utf-8").read()
    m = yaml.safe_load(s.split("---")[1]); fn = f.split("/")[-1][:-3]
    for a in [m.get("姓名")] + list(m.get("别称") or []):
        if a and len(str(a)) >= 2 and str(a) not in SKIP:
            A[str(a)].add(fn)
A = {a: next(iter(fs)) for a, fs in A.items() if len(fs) == 1}
n = 0
for pn, row in enumerate(T, 1):
    c = row.split("｜")
    if len(c) < 3 or c[0] == "公元前":
        continue
    for k, v in enumerate(c):
        if k == 0 or BARE.match(v):
            continue
        who = {nm for s, e, nm in HOLD.get(k, []) if s <= pn <= e} | {f for a, f in A.items() if a in v}
        for nm in sorted(who):
            n += add(nm, L("史记", "16", pn, v))
print("补互见", n, "条")
