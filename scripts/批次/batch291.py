"""后汉书卷40下 班固传下：班固事迹（两都赋后半、典引、宾戏、从窦宪、死狱中）补入其本传，种兢新立。"""
import sys
sys.path.insert(0, "scripts/批次")
from hhskit import run, P
from bu import bu
J = "40下"
NEW = [("种兢", "洛阳令种兢", "洛阳令，班固奴醉骂之，畏窦宪不敢发，及窦氏宾客逮考，捕固死狱中", [96], ["种兢"], "东汉和帝时", "臣属", None, {})]
run(J, 40, "班固传下", NEW=NEW, Hh={"窦宪": [95, 96]}, base=101)
for pn in range(1, 100):
    if pn == 1: continue
    bu("班固", P("后汉书", J, pn), head="班固传下" if pn == 2 else "", book="后汉书")
