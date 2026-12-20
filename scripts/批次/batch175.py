"""汉书卷34 韩彭英卢吴传：韩信、彭越、黥布、卢绾诸段与史记相复，列互见；无新立传者。
吴芮传史记无，其正文早已取汉书本段（batch146 前）；卢他之补“传至曾孙，有罪，国除”。
异名：长沙靖王汉书作“差”，史记作“著”。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from lizhuan import S, P
from addhx import add
from bu import bu
from hxj import hx_juan
from fm import alias
from corpus import juan_paras

J = "34"
s = lambda pn, x, y=None: S("汉书", J, pn, x, y)
p = lambda pn: P("汉书", J, pn)
T = juan_paras("汉书", J)

n_bu = bu("卢他之", s(53, "孝景帝时，绾孙它人以东胡王降", "传至曾孙，有罪，国除。"))
alias("吴著（长沙靖王）", "吴差", yiwen="汉书吴芮传作“靖王差”")
alias("卢他之", "卢它人", yiwen="汉书卢绾传作“它人”，封“恶谷侯”")

rng = lambda a, b: list(range(a, b + 1))
MAIN = {"韩信": rng(2, 25) + [44, 51, 55], "彭越": rng(26, 32) + [42, 44, 45, 51, 55], "黥布": rng(33, 46) + [54, 55],
        "卢绾": rng(47, 53) + [55], "吴芮": [34, 46, 55], "陈豨": [23, 24, 25, 32, 48, 49, 50, 51]}
n_hx = sum(add(nm, *[p(i) for i in v]) for nm, v in MAIN.items())
SKIP = tuple(MAIN) + ("出于", "刘启", "刘盈", "称忠（新山侯）", "胜之（呼留若王）", "陈胜之（陈夫乞玄孙）", "邯郸", "陈仓", "王当", "王绾")
n_auto = hx_juan("汉书", J, skip=SKIP)[1]
liu = [i for i, t in enumerate(T, 1) if any(k in t for k in ("汉王", "高祖", "高帝"))]
MAN = {"刘邦": liu, "漂母": [2, 15, 19], "南昌亭长": [2, 19], "淮阴屠中少年": [2, 19], "夏侯婴": [3, 13, 44], "李左车": [8, 10, 11, 12],
       "薛公（楚故令尹）": [44, 45], "栾说": [24], "韩信舍人弟": [24], "钟离眛": [20], "卢绾妻": [52], "张胜（燕臣）": [50, 51],
       "周昌": [49], "吴回（长沙哀王）": [46], "黥布妻（番君女）": [34, 54], "楚使者（征兵九江）": [38], "卢他之": [53],
       "吴臣（长沙成王）": [54], "吴右（长沙共王）": [54], "吴著（长沙靖王）": [54], "吴浅": [54], "吴阳": [54]}
n_man = sum(add(nm, *[p(i) for i in v]) for nm, v in MAN.items())
print("补正文", n_bu, "条；传主互见", n_hx, "条；自动互见", n_auto, "条；手补", n_man, "条")
