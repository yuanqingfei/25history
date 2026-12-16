"""汉书卷19下 百官公卿表：从各格抽出任免记录。
每格按句读切分；一条记录形如“[前官][姓名][字]为新官……”或“新官姓名……”；名字前的籍贯（郡县名）去掉；成帝以后多于名后附字。
返回 [{段, 栏, 年, 句, 前官, 名, 字, 新官, 事}]"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from corpus import juan_paras

T = ("相国 丞相 大司徒 太师 太傅 太保 少傅 大司马 太尉 御史大夫 大司空 大将军 车骑将军 卫将军 衞将军 前将军 后将军 左将军 右将军 票骑将军 骠骑将军 列将军 "
     "奉常 太常 宗伯 郎中令 光禄勋 光禄勲 卫尉 衞尉 中大夫令 太仆 大仆 廷尉 大理 典客 大行令 大行 大鸿胪 鸿胪 宗正 治粟内史 大农令 大司农 司农 少府 中少府 长信少府 "
     "中尉 执金吾 主爵都尉 主爵中尉 水衡都尉 右扶风 左内史 右内史 内史 京兆尹 左冯翊 詹事 大长秋 太子太傅 太子少傅 太子詹事 将作大匠 将作少府 典属国 "
     "光禄大夫 太中大夫 中大夫 谏大夫 侍中 中郎将 骑都尉 驸马都尉 奉车都尉 护军都尉 右辅都尉 左辅都尉 司隶校尉 护羌校尉 城门校尉 校尉 博士 尚书令 尚书 谒者 "
     "符玺御史 御史中丞 中丞 大傅 郎中 刺史 司直 强弩将军 度辽将军 长乐卫尉 长乐衞尉 建章衞尉 建章卫尉 光禄 仆射 五官中郎将 太子中庶子 中庶子 直指使者 搜粟都尉 典属国 京辅都尉 守京辅都尉 御史 诸吏 散骑 给事中 特进 右曹 左曹 中常侍 中书令 中谒者令 太守 相 令 守 都尉 将军 职志 军正 故 行 复").split()
T.sort(key=len, reverse=True)
TT = "|".join(map(re.escape, T))
PLACE = set("南郡 雒阳 洛阳 太山 云阳 琅邪 青州 高庙 护西城 沛 颍川 南阳 平陵 茂陵 陈留 汝南 东海 鲁 齐 河东 河南 河内 魏郡 东郡 琅邪 北海 平原 济南 泰山 山阳 梁 楚 赵 杜陵 长安 霸陵 阳陵 安陵 长陵 渭城 京兆 冯翊 扶风 弘农 太原 上党 代 涿 蜀 巴 广汉 犍为 汉中 天水 陇西 安定 北地 上郡 西河 九江 庐江 会稽 丹阳 豫章 江夏 南郡 长沙 零陵 桂阳 武陵 千乘 东平 淮阳 清河 信都 中山 常山 巨鹿 勃海 渤海 河间 广平 真定 涿郡 鴈门 雁门 定襄 云中 五原 朔方 金城 武威 张掖 酒泉 敦煌 临淮 下邳 彭城 沛郡 东莱 胶东 高密 城阳 甾川 菑川 淄川 广陵 泗水 定陶 济阴 济北 河平 内黄 鄗 新丰 郑 茌平".split())
SHI = re.compile(r"[迁免卒薨诛死自杀下狱论贬病为]")
END = re.compile(r"，|。|；")


def clauses(cell):
    return [c for c in re.split(r"(?<=[。；])", cell) if c.strip()]


def strip_head(s):
    """去前官、侯号、籍贯，返回 (前官, 余)"""
    pre = ""
    while True:
        if s.startswith(("夏侯", "公孙", "司马", "上官", "申屠", "淳于", "公上", "阳成", "东郭", "壶")):
            break
        m = re.match(r"^(?:(?!夏侯)[一-鿿]{1,4}?侯|[一-鿿]{1,3}?(?:太守|相|令|内史|中尉|都尉|守)|(?:" + TT + r"))", s)
        if m and m.group(0).endswith("夏侯"):
            m = re.match(r"^[一-鿿]{1,3}?(?:太守|相|令|内史|中尉|都尉|守)", s)
        if not m or m.end() >= len(s):
            break
        pre += m.group(0); s = s[m.end():]
    for n in (2, 1):
        if s[:n] in PLACE and len(s) - n >= 2:
            pre += "｜" + s[:n]; s = s[n:]
            break
    return pre, s


ZI = re.compile(r"(?:[子少中仲伯叔季长稚翁君幼巨孟元次公游初卿][一-鿿]|[一-鿿][君卿公孙叔孟伯])$")


def split_zi(nm, zi_era):
    if len(nm) >= 4 and (zi_era or ZI.search(nm)):
        return nm[:-2], nm[-2:]
    return nm, ""


def parse():
    P = juan_paras("汉书", "19下")
    recs = []
    zi_era = False
    for pn, line in enumerate(P, 1):
        if pn <= 9:
            continue
        c = line.split("｜")
        if len(c) < 2:
            if line.startswith("孝成"):
                zi_era = True
            continue
        for k, cell in enumerate(c[1:], 1):
            for cl in clauses(cell):
                body = re.sub(r"^[^，。]*?[月日]", lambda m: m.group(0) if re.search(r"[丙丁戊己庚辛壬癸甲乙]", m.group(0)) else m.group(0), cl)
                body = re.sub(r"^(?:[正一二三四五六七八九十闰]+月)?(?:[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])?[，]?", "", cl.strip())
                m = re.match(r"^([^，。为]{2,18}?)为([^，。]+)", body)
                if m:
                    pre, rest = strip_head(m.group(1))
                    to = m.group(2)
                else:
                    m2 = re.match(r"^((?:" + TT + r")+)([^，。为]{1,8})", body)
                    if not m2:
                        continue
                    pre2, rest = strip_head(m2.group(2))
                    pre, to = "", m2.group(1)
                    if pre2:
                        to += pre2
                rest = re.sub(r"(更|复|迁|免|卒|薨|赐金|病|以|有罪|坐|下狱|自杀|诛|死|守|行|二|三|四|五|六|七|八|九|十|一).*$", "", rest) if not m else rest
                if not rest or re.fullmatch(r"[年月日一二三四五六七八九十]+", rest):
                    continue
                rest = re.sub(r"(复|更|后[正一二三四五六七八九十闰]+月.*)$", "", rest).strip("；，。 ")
                if not rest:
                    continue
                nm, zi = split_zi(rest, zi_era)
                recs.append(dict(段=pn, 栏=k, 年=c[0], 句=cl.strip(), 前官=pre, 名=nm, 字=zi, 新官=to))
    return recs


if __name__ == "__main__":
    R = parse()
    for r in R:
        print(r["段"], r["栏"], r["年"], r["前官"], "【" + r["名"] + "】", r["字"], "→", r["新官"][:12], "|", r["句"][:40])
    print(len(R))
