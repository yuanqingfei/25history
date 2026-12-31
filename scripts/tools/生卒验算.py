"""机械验算人物文件里的生卒：年号换算、享年推算、依据是否写到本人和生死；并找出可补的生卒。

用法（仓库根目录）：
    python3 scripts/tools/生卒验算.py            列出可疑者
    python3 scripts/tools/生卒验算.py --可补      列出引文写明卒年或享年、而生卒空缺者

只作筛查：承上文省略主语、年月者会被列出，不等于有错。
"""
import glob
import re
import sys

import yaml

sys.path.insert(0, 'scripts')
from bodyline import parse_line
from refs import resolve

# 年号：元年公元年、年数上限（同名者列多个）
ERA = {}
for ln in """建元 -140 6;343 2;479 4;365 21|元光 -134 6|元朔 -128 6|元狩 -122 6|元鼎 -116 6|元封 -110 6|太初 -104 4;386 9;388 13|天汉 -100 4|太始 -96 4;355 9|征和 -92 4|后元 -88 2;-143 3;-163 7|始元 -86 7|元凤 -80 6|元平 -74 1
本始 -73 4|地节 -69 4|元康 -65 5;291 9|神爵 -61 4|五凤 -57 4;254 3|甘露 -53 4;256 5;359 6;265 2|黄龙 -49 1;229 3|初元 -48 5|永光 -43 5|建昭 -38 5|竟宁 -33 1|建始 -32 4;407 1;301 1|河平 -28 4|阳朔 -24 4|鸿嘉 -20 4|永始 -16 4;403 2|元延 -12 4|绥和 -8 2|建平 -6 4;330 4;386 2;400 6|元寿 -2 2|元始 1 5|居摄 6 3|初始 8 1|始建国 9 5|天凤 14 6|地皇 20 4|更始 23 3;409 4;385 8|建武 25 32;317 2;304 1;335 14;494 5;386 1|建武中元 56 2|中元 -149 6;56 2|永平 58 18;291 1;508 5|建初 76 9;386 8;405 13|元和 84 4|章和 87 2|永元 89 17|元兴 105 1;402 3;264 2|延平 106 1|永初 107 7;420 3|元初 114 7|永宁 120 2;301 2;350 1|建光 121 2|延光 122 4|永建 126 7|阳嘉 132 4|永和 136 6;345 12;416 2;433 8|汉安 142 3|建康 144 1|永嘉 145 1;307 7|本初 146 1|建和 147 3;400 3|和平 150 1;354 2|元嘉 151 3;424 30|永兴 153 2;304 3;350 8|永寿 155 4;357 3|延熹 158 10|永康 167 1;396 3|建宁 168 5|熹平 172 7|光和 178 7;304 5|中平 184 6|光熹 189 1|昭宁 189 1|永汉 189 1|初平 190 4|兴平 194 2|建安 196 25|延康 220 1
黄初 220 7|太和 227 7;366 6;328 3;477 23;344 3|青龙 233 5;350 1|景初 237 3|正始 240 10;504 5;407 3|嘉平 249 6;311 5;408 7|正元 254 3|景元 260 5|咸熙 264 2|章武 221 3|建兴 223 15;252 2;313 5;304 3;386 11|延熙 238 20;334 1|景耀 258 6|炎兴 263 1|黄武 222 8|嘉禾 232 7|赤乌 238 14|太元 251 2;376 21|神凤 252 1|太平 256 3;409 22|永安 258 7;304 1;401 12|宝鼎 266 4|建衡 269 3|凤皇 272 3|凤凰 272 3|天册 275 2|天玺 276 1;399 3|天纪 277 4
泰始 265 10;465 7|太始 265 10|咸宁 275 6;399 3|太康 280 10|太熙 290 1|永熙 290 1|永康 300 2|太安 302 2;385 5|永安 304 1|光熙 306 1|大兴 318 4|太兴 318 4|永昌 322 2|太宁 323 4;349 1|咸和 326 9|咸康 335 8|隆和 362 2|兴宁 363 3|升平 357 20|咸安 371 2|宁康 373 3|隆安 397 5|义熙 405 14|元熙 419 2;304 5|晏平 306 5|玉衡 311 24|玉恒 335 4|汉兴 338 6|嘉宁 346 2|永凤 308 1|河瑞 309 2|麟嘉 316 3;389 8|汉昌 318 1|光初 318 12|皇始 351 5;396 3|寿光 355 3|元玺 352 6|光寿 357 4|建熙 360 11|燕元 384 3|燕兴 384 1|建明 386 1|建义 385 4|白雀 384 3|皇初 394 6|弘始 399 18|承康 396 1|飞龙 396 1|咸宁 399 3|神鼎 401 3|弘昌 402 3|嘉兴 417 4|玄始 412 17|龙升 407 7|凤翔 413 6|昌武 418 2|真兴 419 7|承光 425 4|长乐 399 3|光始 401 6|永弘 428 4|龙飞 396 4|登国 386 11|天兴 398 7|泰常 416 8|天赐 404 6""".replace('\n', '|').split('|'):
    k, v = ln.split(' ', 1)
    ERA.setdefault(k, []).extend(tuple(map(int, x.split())) for x in v.split(';'))
NUM = {c: i for i, c in enumerate('零一二三四五六七八九')}


def num(s):
    s = s.replace('元', '一').replace('廿', '二十').replace('卅', '三十')
    if '百' in s:
        a, b = s.split('百')
        return (NUM.get(a, 1)) * 100 + (num(b.lstrip('零')) if b else 0)
    if '十' in s:
        a, b = s.split('十', 1)
        return (NUM[a] if a else 1) * 10 + (NUM[b] if b else 0)
    return NUM[s]


N = '[元一二三四五六七八九十]{1,4}'
DATE = re.compile('(' + '|'.join(sorted(ERA, key=len, reverse=True)) + ')(' + N + ')年')
AGE = re.compile('(?:年|春秋)([一二三四五六七八九十百]{2,5})(?=[，。；、,]|$|而)')
DIE = '卒薨崩死亡杀诛斩害没殁殂缢戮刑终殒弑族鸩溺屠绝暴毙病葬赠谥溘陨枭坑夷伏败自尽'


def ads(text):
    out = []
    for e, n in DATE.findall(text):
        k = num(n)
        out.append((e + n + '年', {a + k - 1 for a, m in ERA[e] if k <= m + 1}))
    # “某年立，N年薨”：卒年＝立年＋N−1（公元无零年）
    r = re.search('年立，(' + N + ')年薨$', text)
    if r and len(out) == 1:
        d = num(r[1]) - 1
        out = [(text, {y + d + (1 if y < 0 <= y + d else 0) for y in out[0][1]})]
    return out


def ad(s):
    """公元栏的年份（可为区间），去掉月日。"""
    s = str(s)
    out = []
    for q, y in re.findall(r'(前?)(\d{1,3})年', s):
        out.append(-int(y) if q else int(y))
    return out


def load():
    for f in sorted(glob.glob('人物/*/[!_]*.md')):
        head, body = open(f, encoding='utf-8').read().split('---\n', 2)[1:]
        yield f, yaml.load(head, getattr(yaml, 'CSafeLoader', yaml.SafeLoader)), body


def txt(e):
    try:
        return resolve(e)[0]
    except Exception:
        return ''


def main(bu):
    n = 0
    for f, m, body in load():
        s = m.get('生卒') or {}
        nm = m['姓名'].split('（')[0]
        z, b = s.get('卒'), s.get('生')
        bad = []
        if not bu:
            for k, x in (('生', b), ('卒', z)):
                if not x:
                    continue
                n += 1
                Y = ad(x['公元'])
                if not Y:
                    bad.append(f'{k}：公元栏无年份 {x["公元"]}')
                    continue
                if k == '卒':
                    ok = [e for e in ads(str(x['原文纪年'])) if e[1]]
                    if len(ok) == 1 and not any(abs(y - a) == 0 for a in ok[0][1] for y in range(min(Y), max(Y) + 1)):
                        bad.append(f'卒：{x["原文纪年"]} 应为 {sorted(ok[0][1])}，作 {x["公元"]}')
                E = [txt(e) for e in x.get('依据') or []]
                T = ''.join(E)
                for e in ads(T):
                    if k == '卒' and len(ads(T)) == 1 and e[1] and '？' not in str(x['公元']) and not any(min(Y) - 1 <= a <= max(Y) + 1 for a in e[1]):
                        bad.append(f'卒：依据作 {e[0]}={sorted(e[1])}，作 {x["公元"]}')
                if k == '卒' and not any(c in T for c in DIE) and not re.search(r'立|嗣|即位|元年', T):
                    bad.append('卒：依据无死亡字样｜' + T[:60])
            if b and z:
                A = AGE.findall(''.join(txt(e) for e in (z.get('依据') or []) + (b.get('依据') or [])))
                Yb, Yz = ad(b['公元']), ad(z['公元'])
                A = [num(a) for a in A]
                if A and Yb and Yz:
                    w = {Yz[0] - a + 1 + (0 if (Yz[0] - a + 1) > 0 or Yz[0] < 0 else -1) for a in A}
                    if not any(abs(Yb[0] - q) <= 0 for q in w):
                        bad.append(f'享年 {A}：卒 {z["公元"]} 应生 {sorted(w)}，作 {b["公元"]}')
        else:
            T = [(r[0], txt(r[0])) for r in map(parse_line, body.split('\n## 互见')[0].splitlines()) if r]
            for loc, t in T:
                for sen in re.findall(r'[^。！？]*[。！？]?', t):
                    if not z and re.search(r'(?:年|月|春|夏|秋|冬|，)[^，]{0,6}(?:卒|薨|崩|殂)', sen) and DATE.search(sen):
                        bad.append(f'卒可补：{loc.split("｜")[0]} {sen[:70]}')
                    if not b and re.search(r'(?:卒|薨|崩|殂|时|没|终|遇害)[^。]{0,8}年[一二三四五六七八九十]{2,4}(?=[，。；]|$)', sen):
                        bad.append(f'生可补：{loc.split("｜")[0]} {sen[-60:]}｜卒 {z and z["公元"]}')
        for x in bad:
            print(m['id'], m['姓名'], '|', x)
    print('查', n, file=sys.stderr)


main('--可补' in sys.argv)
