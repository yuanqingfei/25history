"""合并：史记孝景本纪“楚元王子蓺”（刘蓺，SJ011-011）即宛朐侯刘埶（SJ019-076），用户裁定并入刘埶（2026-12-20）。"""
import re, sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from lizhuan import S
from addhx import add
from bu import bu
from fm import alias, setfield
from corpus import ROOT

f = ROOT / "人物/史记/刘蓺.md"
if f.exists():
    f.unlink()
r = ROOT / "人物/史记/_孝景本纪人物表.tsv"
t = r.read_text(encoding="utf-8")
r.write_text(t.replace("SJ011-011\t刘蓺\t楚元王子蓺\t与七国谋反者\t已立传\t人物/史记/刘蓺.md",
                       "SJ019-076\t刘埶\t楚元王子蓺\t与七国谋反者；即宛朐侯刘埶（原编号SJ011-011并入）\t已立传\t人物/史记/刘埶.md"), encoding="utf-8")
alias("刘埶", "刘蓺", 检索=False, yiwen="史记孝景本纪、汉书景帝纪作“蓺”")
alias("刘埶", "楚元王子蓺", 检索=True)
setfield("刘埶", "消歧", "孝景本纪之“楚元王子蓺”即此人（原另立“刘蓺”，已并入）。其结局三说不一：孝景本纪云景帝三年“赦……楚元王子蓺等与谋反者”，汉书景帝纪云“除其籍”，汉书王子侯表云“反，诛”", after="校对状态")
bu("刘埶", "史记·11·5｜赦亡军及楚元王子蓺等与谋反者。", after="史记·19·80")
add("刘埶", S("汉书", "5", 21, "楚元王子蓺等与濞等为逆"))
src = (ROOT / "scripts/批次/fam_more.py").read_text(encoding="utf-8")
exec(src.split("# ———— 燕 ————")[0] + "# ———— 楚（刘氏） ————\n" + src.split("# ———— 楚（刘氏） ————\n")[1].split("\n# ————")[0])
