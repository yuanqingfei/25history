"""汉书卷58 公孙弘卜式儿宽传：生平与史记平津侯列传、平准书、儒林列传相复，列互见；
汉书独有补正文：公孙弘元光对策、上疏、封平津侯诏、终于丞相及元始中褒赐子孙诏；卜式输财助边后诸事；儿宽事张汤、治左内史、议封禅、定太初历。
公孙弘子“度”即史记侯表平津侯公孙庆。无新立传者。"""
import sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from zhihs import P, S, part
from addhx import add
from bu import bu
from hxj import hx_juan
from fm import alias
from corpus import ROOT

J = "58"
p = lambda i: P("汉书", J, i)
rng = lambda a, b: list(range(a, b + 1))
n = 0
for i in rng(4, 26):
    n += bu("公孙弘", p(i), after="史记·112·2", head="元光对策" if i == 4 else "")
n += bu("公孙弘", p(27), after="史记·112·2") + bu("公孙弘", p(28), after="史记·112·2")
n += bu("公孙弘", p(34), after="史记·112·5")
for i in (37, 39):
    n += bu("公孙弘", p(i), after="史记·112·10")
alias("公孙庆", "公孙度", yiwen="汉书公孙弘传作“度”")
n += bu("公孙庆", p(38))
for i in (44, 45):
    n += bu("卜式", p(i), after="史记·30·51")
for i in rng(47, 52):
    n += bu("儿宽", p(i), after="史记·121·16")
H = {"公孙弘": [2, 3, 29, 30, 31, 32, 33, 35, 36, 53], "卜式": [40, 41, 42, 43, 53], "儿宽": [46, 53], "汲黯": [30, 33], "主父偃": [35], "薛泽": [34],
     "张汤": [47], "司马相如": [49], "司马迁": [51], "褚大": [52], "吕嘉": [44], "石庆": [37, 45], "公孙贺": [37], "李蔡": [37], "庄青翟": [37], "赵周": [37], "孔安国": [46], "欧阳生": [46]}
nh = 0
for nm, v in H.items():
    book = "史记" if (ROOT / f"人物/史记/{nm}.md").exists() else "汉书"
    if not (ROOT / f"人物/{book}/{nm}.md").exists():
        print("无此人", nm); continue
    nh += add(nm, *[p(i) for i in v], book=book)
na = hx_juan("汉书", J, skip=tuple(H) + ("公孙庆", "邯郸", "卫桓公", "子之", "王当", "鄂邑长公主", "出于", "赵充国（昌武侯）", "张敞（富平侯）", "王襃（郑通里男子）", "广汉（常乐侯）", "延年（臧马侯）", "梁相", "高成"))[1]
from houhs import daibu
for nm in ("金日磾", "霍光", "严助", "朱买臣", "洛下闳", "萧望之", "梁丘贺", "夏侯胜", "韦玄成", "严彭祖", "尹更始", "王褒", "张安世", "赵充国", "魏相", "邴吉",
           "于定国", "杜延年", "黄霸", "王成", "龚遂", "郑弘", "召信臣", "韩延寿", "尹翁归", "赵广汉", "严延年", "张敞"):
    daibu(nm, [p(53)])
print("补正文", n, "条；互见", nh, "条；自动互见", na, "条")
