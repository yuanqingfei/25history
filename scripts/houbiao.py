"""史记侯者年表（卷18、19、20、21）解析：逐国列出历代侯及其元年、在位年数、去位原因。

  parse(卷) → [{段, 国, 侯功, 侯第, 侯: [{称, 谥, 名, 栏, 元年文, 元年(公元前), 年数, 格, 事}]}]
"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from corpus import juan_paras

CN = {c: i for i, c in enumerate("〇一二三四五六七八九")}


def cnum(s):
    if not s:
        return None
    if s == "元":
        return 1
    n, cur = 0, 0
    for ch in s:
        if ch == "十":
            n += (cur or 1) * 10; cur = 0
        elif ch == "百":
            n += (cur or 1) * 100; cur = 0
        elif ch in CN:
            cur = CN[ch]
        else:
            return None
    return n + cur


# 各栏起年（公元前）与年号
REIGN = {"高祖": (206, {}), "孝惠": (194, {}), "高后": (187, {}),
         "孝文": (179, {"前": 179, "后": 163}), "孝景": (156, {"前": 156, "中": 149, "后": 143}),
         "孝武": (140, {"建元": 140, "元光": 134, "元朔": 128, "元狩": 122, "元鼎": 116, "元封": 110, "太初": 104, "天汉": 100, "太始": 96, "征和": 92, "后元": 88})}
WU = {"建元": 140, "元光": 134, "元朔": 128, "元狩": 122, "元鼎": 116, "元封": 110, "太初": 104, "天汉": 100, "太始": 96, "征和": 92, "后元": 88}
for _e, _y in WU.items():          # 建元以来侯者年表以年号为栏
    if _e not in ("建元",):
        REIGN[_e] = (_y, dict(WU))
YEAR = re.compile(r"^(建元|元光|元朔|元狩|元鼎|元封|太初|天汉|太始|征和|后元|前|中|后)?([元一二三四五六七八九十]+)年")


def year_of(col, txt):
    """栏名 + 纪年文字 → 公元前年；不能定则 None"""
    for r in ("高祖", "孝惠", "高后", "孝文", "孝景", "孝武"):
        if txt.startswith(r):
            txt = txt[len(r):]
    m = YEAR.match(txt)
    if not m:
        return None
    base, eras = REIGN[col]
    era, n = m.group(1), cnum(m.group(2))
    if n is None:
        return None
    if era:
        if era not in eras:
            return None
        return eras[era] - n + 1
    return base - n + 1


HOLD = re.compile(r"(?:^|[，。])((?:[^，。]*?年[^，。]*?)，)?((?:封[^，。]*?)|(?:[^，。]{0,3}侯[^，。]+?))(?:元年|嗣(?=[，。]))")


def parse(juan, cols=None):
    T = juan_paras("史记", juan)
    head = None
    out = []
    for pn, row in enumerate(T, 1):
        c = row.split("｜")
        if c[0].startswith("国名"):
            head = [h.rstrip("。") for h in c]
            continue
        if head is None or len(c) != len(head):
            continue
        rec = dict(段=pn, 国=c[0].strip("。").split("。")[0], 侯功=c[1], 侯第=c[-1], 侯=[], 格=c, 头=head)
        for k in range(2, len(c)):
            col = "孝武" if head[k].startswith("建元") else next((r for r in REIGN if head[k].startswith(r)), None)
            if not col:
                continue
            cell = re.sub(r"(侯[^，。]{1,3})。。([^，。]{1,2}元年)", r"\1\2", c[k])
            cell = re.sub(r"(年[^，。]{0,6}月[^，。]{0,4})。(侯)", r"\1，\2", cell)
            cell = re.sub(r"([元一二三四五六七八九十]年)([^，。年]{0,2}侯[^，。]{1,4}元年)", r"\1，\2", cell)
            cell = re.sub(r"侯。+", "侯", cell)
            cell = re.sub(r"(侯[^，。]{1,4})。(元年)", r"\1\2", cell)
            cell = re.sub(r"侯([^，。]{1,4})。+元年", r"侯\1元年", cell)
            cell = cell.replace("。。元年", "元年")
            cell = re.sub(r"年，(\S{1,3}月)", r"年\1", cell)
            ms = list(HOLD.finditer(cell))
            if not ms and not rec["侯"]:
                ms = list(re.finditer(r"(?:^|[，。])((?:[^，。]*?年[^，。]*?)，)()?([^，。]{2,4})元年", cell))
            for m in ms:
                date = (m.group(1) or "").rstrip("，")
                who = m.group(2) or m.group(3)
                y = year_of(col, date) if date else None
                rec["侯"].append(dict(称=who, 栏=col, 元年文=date, 元年=y, 格=c[k], 栏号=k))
        out.append(rec)
    return out


if __name__ == "__main__":
    for r in parse(sys.argv[1] if len(sys.argv) > 1 else "18"):
        print(r["段"], r["国"], " / ".join(f"{h['称']}[{h['栏']}:{h['元年文']}→{h['元年']}]" for h in r["侯"]))
