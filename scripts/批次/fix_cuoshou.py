"""删误收引文（2027-01-02 阶段 0）：《百官公卿表》只书单名而年代相距数十年的同名人、长名连读、同名异人。

用法：python3 scripts/批次/fix_cuoshou.py    （可重复运行）
"""
import re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]

def paras(s): return s.split()

# 人物: 《汉书》卷19下中误挂的段号
BIAO = {
    "公孙弘": "168", "张武": "86 149 174", "苏建": "134", "赵尧": "182", "申屠嘉": "65", "王信": "131",
    "韦玄成": "174 180", "韦贤": "164-165", "张禹": "205", "壶充国": "143 149 164", "王平（廷尉）": "174",
    "赵广汉": "197", "田延年": "157", "许延寿": "168", "路博德": "115 117", "阳咸延": "154 167 178 180",
    "朱辅": "198", "延广": "156-157", "育（廷尉）": "25",
    "郭广意": "137-139 140-142 143-145 146-148 149-151 152-154 155-157 158-159",
    "公上不害": "134",
    "石建": "85",
    "审食其": "102-103",
    "灌婴": "48-49",
    "刘庆忌": "208",
    "王赏": "206",
    "赵护": "219",
    "公孙遗": "159",
    "樊福": "185",
}
NOTE = "《百官表》单名同名人"

# 人物: 含下列字样的“后世”“互见”行是长名连读或同名异人
LIAN = {
    "子贡": "贝子贡 子贡楚", "子夏": "次子夏都 戊子夏 以子夏舒 次子夏穆 其子夏国", "子产": "子子产 戊子产", "子思": "戊子思 庚子思",
    "仲由": "王仲由 仲由蒙", "管仲": "管仲吕", "李寿": "李寿朋 李寿春 李寿英", "李雄": "李雄州 小校李雄 李雄募兵", "刘聪": "刘聪信",
    "刘超": "刘超合", "姚兴": "姚兴降 姚兴战", "毛宝": "毛宝定", "张祚": "张祚注", "戴熙": "戴熙撰", "刘曜": "刘曜唐", "谯周": "昭周子",
    "老子": "老子幼",
    "京房": "两京房考",
    "石勒": "万石勒白金 石勒图胡",
    "王莽": "王莽达喇",
    "伯夷（孤竹）": "伯夷典礼",
    "郑玄": "郑玄瑕",
    "曹洪": "曹洪照",
}

# 人物: 称号被长称号套住（曹操名下的“世祖武皇帝”等）而误收的“后世”“互见”条目
HAO = {
    "曹操": "晋书·31·42 晋书·75·99 晋书·82·64 晋书·83·51 晋书·89·57 晋书·101·12 晋书·101·15 晋书·102·53 三国志·32·23",
    "司马懿": "晋书·48·217 晋书·101·15 晋书·108·51 晋书·110·9 晋书·125·43 晋书·130·62",
    "刘秀": "宋书·94·77 明史·50·6 清史稿·84·6",
    "刘庄": "魏书·9·2 北史·4·82",
}

# 人物: 这些段落里撞上本名的是别人或别的词（如罗汝才号“曹操”）
CHUOHAO = {"曹操": "明史·30·22 明史·268·10 明史·273·11 明史·273·14 明史·309·8 明史·309·10 明史·309·12 明史·309·13 明史·309·20 明史·309·30",
           # 2027-01 随机抽查：“告谢玄极宝殿”“右贤王猛”、北朝“元显×”撞名
           "谢玄": "明史·205·27 明史·205·30 明史·307·82", "王猛": "晋书·101·14",
           "司马元显": "魏书·10·56 魏书·14·34 魏书·53·11 魏书·67·6-7 魏书·72·138 魏书·80·26"}


def main():
    n = moved = 0
    for f in sorted((ROOT / "人物").rglob("*.md")):
        head, body = f.read_text(encoding="utf-8").split("---\n", 2)[1:]
        juans = set(paras(BIAO.get(f.stem, "")))
        words = paras(LIAN.get(f.stem, ""))
        hao = set(paras(HAO.get(f.stem, "")))
        chuo = set(paras(CHUOHAO.get(f.stem, "")))
        sec, out = "正文", []
        for l in body.split("\n"):
            if l.startswith("## "):
                sec = l[3:].strip()
            m = re.search(r"\[汉书·19下·([0-9-]+)[｜\]]", l)
            h_ = re.search(r"\[([^｜\]]+)[｜\]]", l)
            if sec != "品评依据" and (m and m[1] in juans or sec in ("后世", "互见") and h_ and (h_[1] in hao and f.stem not in l or h_[1] in chuo)
                                    or sec in ("后世", "互见") and "](" in l and any(w in l for w in words)):
                n += 1
                continue
            out.append(l)
        if f.stem == "班彪":      # 《宋书》一条是追述其生平，应入“互见”
            hit = [l for l in out if "嚣问扶风人班彪曰" in l]
            h = next((i for i, l in enumerate(out) if l.startswith("## 后世")), None)
            j = next((i for i, l in enumerate(out) if l.startswith("## 互见")), None)
            if hit and h is not None and j is not None and out.index(hit[0]) < j:
                k = out.index(hit[0]); out.pop(k)
                j = out.index("## 互见"); end = len(out)
                while not out[end - 1].strip():
                    end -= 1
                out[end:end] = [hit[0]]; moved += 1
        clean = []
        for i, l in enumerate(out):
            if l.startswith(("### ", "## 后世", "## 互见")):
                rest = next((x for x in out[i + 1:] if x.strip()), "## ")
                if rest.startswith("## ") or l.startswith("### ") and rest.startswith("#"):
                    continue
            if l.strip() or not clean or clean[-1].strip():
                clean.append(l)
        new = "---\n" + head + "---\n" + "\n".join(clean).rstrip("\n") + "\n"
        if new != f.read_text(encoding="utf-8"):
            f.write_text(new, encoding="utf-8", newline="\n")
    print("删误收", n, "条；改归类", moved, "条")


main()
