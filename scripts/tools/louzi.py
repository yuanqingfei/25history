"""底本漏字检查：主底本与备选本逐字对齐，列出两类地方，写成 scripts/louzi.tsv 的格式：
  漏：备选本多出一至三字，而前后各四字全同（TLS 源文件系统性漏掉乂、叙、恒、傉、毐、冉、棋等字）；
  乱：主底本作乱码（假名、西里尔字母等）或 {GJ-xxxx} 占位，备选本在同一位置恰为一字，前后各三字全同。
漏字只取“该字在主底本中大半缺失”的（漏率 ≥ 0.2），零星多出的字可能是版本异文，另列入 /tmp/lz_未取_书名.tsv，不改。
用法：python3 scripts/tools/louzi.py 书名…        （对现有 sources/ 比对，追加到 scripts/louzi.tsv）"""
import sys, bisect, collections, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import duijiao as J, corpus, diff_match_patch as D
import os
K = 9; N1 = int(os.environ.get("N1", 4)); N2 = int(os.environ.get("N2", 3))      # 两侧须全同的字数
BAD = "\ufffd"
HAN = re.compile("[\u3007\u3400-\u4dbf\u4e00-\u9fff\ue000-\uf8ff\uf900-\ufaff\U00020000-\U0003ffff]")
TOK = re.compile(r"\{[A-Z]+-?[0-9A-F]+\}|[☶☷☳☵ぁ-ヿЀ-ӿ④⑤⑩⑶⒧●○@&~=|]|" + HAN.pattern)
VAR = str.maketrans("恆衞衛卫荅沉脩皁遊遶粮昬婬嘆敍敘", "恒卫卫卫答沈修皂游绕粮昏淫叹叙叙")
OUTV = str.maketrans("緫煑呉肈敍敘恆爕襃戸逹稾矦氊飡㝢宂幷鸖", "总煮吴肇叙叙恒燮褒户达稿侯毡餐宇冗并鹤")
OUTV[ord("寳")] = "宝"; # 备选本无标点可据、经人工读定当在标点之后者（书·卷·段·字）；以及不取者
HOU = set("后汉书40上92碝 后汉书40上120㧖 后汉书41·16稸 后汉书44·15寖 后汉书44·20寖 后汉书44·34迟迟 后汉书59·50鲧 后汉书60下116叙 后汉书72·38迟 后汉书73·24稸 后汉书74上16稸 后汉书78·6棋 后汉书78·69廐 后汉书86·59煮 三国志3·9叙 三国志9·7叙祁山 三国志9·7叙比报 三国志19·79叙 三国志21·4棋 三国志25·12叙 三国志36·12叙 三国志65·75叙头角 三国志65·75叙及固".replace("·", "").split())
BUQU = set("汉书27上51炁 三国志1012霬 三国志2516袖 三国志292灸".split())
RAD = set("鸀忄讠衤扌犭亻丷")
PUN = re.compile("[，。、：；？！「」『』“”‘’《》（）()﹖〈〉]")
FUNC = set("之也于以为者而一二三四五六七八九十不有其在人曰乃与皆亦及则矣乎所何将使")
ALWAYS = {"汉书": "蛇燎疆善慎驼孽祸迁草狭浸厄叙厩煮槁稿额蹴袖", "后汉书": "叙乂冗沱蛇貌孽床畎", "三国志": "叙乂棋厷蹋堑", "史记": "阨冉毐屠煮浸隙裙沸", "晋书": "𩦎乂叙恒傲棋那秣黁蹋峨"}

def nx(p):
    s, ix = [], []
    for m in TOK.finditer(p):
        t = m[0]
        s.append(J.T2S.get(t, t).translate(VAR) if HAN.match(t) else BAD); ix.append(m.span())
    return "".join(s), ix

def uniq(Z):
    d = {}
    for i in range(len(Z) - K + 1):
        g = Z[i:i + K]; d[g] = -1 if g in d else i
    return d

def run(book):
    X, own = [], []; PS = {}
    for j, _, ps in corpus.juan_list(book):
        for i, p in enumerate(ps, 1):
            PS[j, i] = p
            if "｜" in p or "▲" in p: continue
            s, ix = nx(p); X.append(s); own += [(j, i, a, b) for a, b in ix]
    X = "".join(X); raw = J.load_backup(book).replace("亻辱", "傉").replace("\ue404斐", "𩦎"); Y, Yi = [], []
    for i, c in enumerate(raw):
        if HAN.match(c): Y.append(J.T2S.get(c, c).translate(VAR)); Yi.append(i)
    Y = "".join(Y); u, v = uniq(X), uniq(Y)
    P = sorted((i, v[g]) for g, i in u.items() if i >= 0 and v.get(g, -1) >= 0 and BAD not in g)
    t, idx, pr = [], [], [-1] * len(P)
    for n, (i, j) in enumerate(P):
        p = bisect.bisect_left(t, j)
        if p == len(t): t.append(j); idx.append(n)
        else: t[p] = j; idx[p] = n
        pr[n] = idx[p - 1] if p else -1
    m = {}; n = idx[-1]
    while n >= 0:
        i, j = P[n]
        for a in range(K): m[i + a] = j + a
        n = pr[n]
    S = sorted(m.items()); dm = D.diff_match_patch(); dm.Diff_Timeout = 1
    lou, luan = [], []
    for (a, b), (c, d) in zip(S, S[1:]):
        if c - a == 1 and d - b == 1 or d <= b or c - a > 400 or d - b > 400: continue
        p, q = max(0, a - 7), max(0, b - 7)
        ops = dm.diff_main(X[p:c + 8], Y[q:d + 8], False); k = 0
        while k < len(ops):
            o, s = ops[k]
            if o == 0: p += len(s); q += len(s); k += 1; continue
            de = ins = ""
            while k < len(ops) and ops[k][0] != 0:
                if ops[k][0] < 0: de += ops[k][1]
                else: ins += ops[k][1]
                k += 1
            p2, q2 = p + len(de), q + len(ins)
            fl = lambda n: X[p - n:p] == Y[q - n:q] and X[p2:p2 + n] == Y[q2:q2 + n]
            w = "".join(J.T2S.get(z, z) for z in (raw[Yi[r]] for r in range(q, q2))).translate(OUTV)
            if not de and 0 < len(ins) <= 3 and fl(N1): lou.append((p, w, q, q2))
            elif de == BAD and len(ins) == 1 and fl(N2): luan.append((p, w))
            p, q = p2, q2
    C = collections.Counter(z for _, w, *_ in lou for z in w); XC = collections.Counter(X)
    ok = lambda z: z not in RAD and (z in ALWAYS[book] or z not in FUNC and not 0xe000 <= ord(z) < 0xf900 and C[z] / (C[z] + XC[z.translate(VAR)]) >= .2)
    rows, no, amb = [], [], []
    for p, w, q, q2 in lou:
        j, i, a, b = own[p - 1]; j2, i2, a2, b2 = own[p]
        g0 = bool(PUN.search(raw[Yi[q - 1] + 1:Yi[q]])); g1 = bool(PUN.search(raw[Yi[q2 - 1] + 1:Yi[q2]]))
        R = PS[j, i]; same = (j, i) == (j2, i2)
        if not all(map(ok, w)): no.append(f"{j}\t{i}\t{R[max(0,b-8):b]}\t{w}\t{PS[j2,i2][a2:a2+8]}"); continue
        gap = R[b:a2] if same else "¶"
        if gap and g0 == g1: amb.append(f"{j}·{i} {R[max(0,b-8):b]}〔{w}〕{PS[j2,i2][(b if same else 0):a2+8]} {'¶' if not same else ''}")
        if gap and g0 and not g1: j, i, b = j2, i2, a2
        key = f"{book}{j}{i}{w}"
        if key in BUQU: continue
        if same and g0 == g1 and gap:
            gm = re.search("[，、。][，、。]", gap)
            if gm: b += gm.start() + 1
            elif len(w) == 2 and w[0] == w[1] and len(gap) == 1:
                rows += [(j, i, b, b, w[0], "漏"), (j, i, a2, a2, w[0], "漏")]; continue
            elif key in HOU or key + PS[j, i][b - 2:b] in HOU: b = a2
        rows.append((j, i, b, b, w, "漏"))
    for p, w in luan:
        if 0xe000 <= ord(w) < 0xf900 or w in RAD or book == "三国志" and w == "防": continue   # 三国志备选本以“防”占缺字位
        j, i, a, b = own[p]
        if w == "匆" and PS[j, i][max(0, a - 1):a] == "石": w = "聪"      # 石聪，备选本从异体作怱
        rows.append((j, i, a, b, w, "乱"))
    # 两字之间若有标点，漏字在标点前或后从备选本的标点；不能定者置于前字之后，并列出供人工看
    out = []
    for j, i, a, b, w, kind in rows:
        R = PS[j, i]; la = lb = 4
        while True:
            l, r = R[max(0, a - la):a], R[b:b + lb]; old = l + R[a:b] + r
            if R.count(old) == 1 or la > 60: break
            la += 4; lb += 4
        out.append((j, i, a, f"{book}\t{j}\t{i}\t{kind}\t{l}\t{R[a:b]}\t{w}\t{r}"))
    Path(f"/tmp/lz_未取_{book}.tsv").write_text("\n".join(no))
    print(book, "取", len(out), collections.Counter(k for *_, k in rows), "未取", len(no))
    print("  位置待看:", *amb, sep="\n    ")
    print("  漏:", " ".join(f"{z}{n}" for z, n in collections.Counter(r[4] for r in rows if r[5] == "漏").most_common()))
    g = collections.defaultdict(collections.Counter)
    for j, i, a, b, w, kind in rows:
        if kind == "乱": g[PS[j, i][a:b]][w] += 1
    print("  乱:", " ".join(f"{k}→{'/'.join(f'{z}{n}' for z, n in c.items())}" for k, c in g.items()))
    return [o[3] for o in sorted(out, key=lambda o: (o[0], o[1], -o[2]))]

if __name__ == "__main__":
    f = Path(__file__).resolve().parents[1] / "louzi.tsv"
    if not f.exists(): f.write_text("轮\t书名\t卷\t段\t类\t前文\t原作\t补作\t后文\n")
    have = [l.split("\t")[:2] for l in f.read_text().splitlines()[1:]]
    for b in sys.argv[1:]:
        lun = max([int(a) for a, c in have if c == b], default=0) + 1      # 在已补的底本上再比一轮
        r = run(b)
        with f.open("a") as h: h.writelines(f"{lun}\t{x}\n" for x in r)
