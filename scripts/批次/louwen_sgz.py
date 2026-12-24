"""2026-12-23 三国志底本核对：TLS 把两段正文误标为裴注而脱（卷45何宗、卷48施但），一段裴注（卷28王弼传注）误入正文，
修补见 scripts/jiaokan_jian.tsv。此脚本据补出的正文改相关人物、新立何双。一次性脚本，已运行，勿重跑。"""
import re, sys
sys.path.insert(0, "scripts/批次")
from sgzkit import W, WEIPING, built, load_ids, mark_built, spec, life, fam, bu, ROOT
from addhx import add
from caiding_sgz import P, rd, wr
R = "三国志/_邓张宗杨传人物表.tsv"

# 一、段号：卷28 评曰由79段移为66段；引裴注（66—78段）者删去
for d in ("人物", "docs"):
    for f in (ROOT / d).rglob("*"):
        if f.suffix not in (".md", ".tsv") or "对校" in f.parts: continue
        s = t = f.read_text(encoding="utf-8")
        if "三国志·28·" not in s: continue
        t = re.sub(r"^.*三国志·28·(6[6-9]|7[0-8])(-\d+)?(?!\d).*\n\n?", "", t, flags=re.M)
        t = re.sub(r"(?<!\d)三国志·28·79", "三国志·28·66", t).replace("三国志/028.md#p79", "三国志/028.md#p66")
        t = re.sub(r"\n## (互见|后世)\n\s*(?=\n## |\Z)", "\n", t)
        if t != s: f.write_text(t, encoding="utf-8"); print("改", f.relative_to(ROOT))

# 二、卷45第42段改用中华本字样
for n in ("李福", "马齐"):
    p = P("三国志", n); s = p.read_text(encoding="utf-8")
    p.write_text(s.replace("扬威将军，入", "杨威将军，入").replace("复为飞参军", "复为（(飞)）参军").replace("勋、齐皆以才干自显见，归信", "勋、齐皆以才干自显见；归信"), encoding="utf-8")

def sub_quote(n, old, new):
    p = P("三国志", n); s = p.read_text(encoding="utf-8")
    s, k = re.subn(old, lambda m: new, s); assert k, n
    p.write_text(s, encoding="utf-8")
def head(nm, **kw):
    p = P("三国志", nm); m, b = rd(p)
    for k, v in kw.items(): m[k] = {**(m.get("生卒") or {}), **v} if k == "生卒" else v
    wr(p, m, b)
q = lambda x, j, n: spec(x, j, [n])[0]

# 三、施但、孙谦等
ev = q("25:永安山贼施但~谦自杀", "48", "施但")
sub_quote("施但", r"> \[三国志·48·25｜.*\n", f"> {ev}\n")
sub_quote("施但", r"- 冬十月，永安山贼施但.*\n", f"- {ev}\n")
head("施但", 备注="永安山贼，聚众数千人，劫孙皓庶弟谦，取孙和陵上鼓吹曲盖，比至建业众万余人；丁固、诸葛靓逆战于牛屯，败走")
f = ROOT / "docs/品评.tsv"; s = f.read_text(encoding="utf-8")
s, k = re.subn(r"(\tSGZ048-056|SGZ048-056)(\t施但\t恶贼\t行事推断\t\t聚众为贼，劫掠作乱\t).*", lambda m: m[1] + m[2] + ev, s); assert k == 1
f.write_text(s, encoding="utf-8")
sub_quote("孙皓", r"> \[三国志·48·25｜.*\n", f"> {q('25', '48', '孙皓')}\n")
bu("孙谦（孙和子）", ev, book="三国志")
head("孙谦（孙和子）", 备注="孙和之子，孙皓庶弟，封永安侯；施但等劫之至建业，但败，获谦，自杀",
     生卒={"卒": life("266:宝鼎元年:冬十月施但等起，丁固、诸葛靓败之，获谦，自杀；在宝鼎元年，即266年:25:谦自杀", "48", ["谦"], [])})
for n in ("丁固", "诸葛靓"): bu(n, q("25:永安山贼施但~谦自杀", "48", n), after="三国志·48·24", book="三国志")
bu("滕牧", q("25:滕牧留镇武昌", "48", "滕牧"), after="三国志·48·23", book="三国志")
add("孙和", q("25:劫晧庶弟永安侯谦", "48", "孙和"), book="三国志")

# 四、何宗、何双
bu("何宗", q("29:何彦英名宗~为双柏长。早卒", "45", "何宗"), after="首", book="三国志")
head("何宗", 字="彦英", 备注="字彦英，蜀郡郫人；事任安，精究其术，与杜琼同师而名过之；刘璋时犍为太守；先主辟从事祭酒，援引图谶劝即尊号；大鸿胪；建兴中卒")
s = (ROOT / "人物" / R).read_text(encoding="utf-8")
if "\t何双\t" not in s:
    n = max(int(x) for x in re.findall(r"^SGZ045-(\d+)", s, re.M)) + 1
    (ROOT / "人物" / R).write_text(s.rstrip("\n") + f"\nSGZ045-{n:03d}\t何双\t双\t何宗之子，字汉偶；滑稽谈笑；双柏长，早卒\t待立传\t\n", encoding="utf-8")
load_ids(R)
W("何双", dict(身份="臣属", 字="汉偶", 备注="何宗之子，字汉偶；滑稽谈笑，有淳于髠、东方朔之风；双柏长，早卒", 检索词=["何双"], **WEIPING),
  main=spec("29:子双，字汉偶~早卒", "45", ["何双"]), 时代="三国蜀后主时", first="三国志")
mark_built(R, dict(built))
fam("何（蜀郡郫·何宗）", """@郡望=蜀郡郫|时代=东汉末—三国|备注=据三国志。与汉书何武同为蜀郡郫县人，史无世系可连，不并。
何宗|大鸿胪|代=1|据=29:何彦英名宗，蜀郡郫人
何双|何宗之子，双柏长|父=何宗|据=29:子双，字汉偶""", "45")
add("杜琼", q("29:与杜琼同师", "45", "杜琼"), book="三国志")
add("任安（广汉）", q("29:事广汉任安", "45", "任安"), book="后汉书")
add("刘备", q("29:劝先主即尊号", "45", "刘备"), book=("三国志" if P("三国志", "刘备").exists() else "后汉书"))
