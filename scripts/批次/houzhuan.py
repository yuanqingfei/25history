"""侯者年表立传通用流程（卷19 惠景间、卷20 建元以来、卷21 王子侯，由各 batch 传入配置）。

做法同卷18（batch22 / hz18）：
  · 逐国解析历代侯；首封之侯有本传者登记“待立传”，已立传者补互见，其余首封与嗣侯在此立传；
  · 正文为侯功及在位各栏表格，另可传入史记他卷所载事（EXTRA）；
  · 卒年：表中明言“薨”之年，或嗣侯元年之前一年（前侯有谥、非因罪绝而复封者）；
  · 品评：谋反、杀人（含谋杀、杀亲、伤人致死）、略人妻、祝诅、禽兽行（含与姊妹奸）者恶贼；奸、受赇、谩诈、盗、私铸、枉法、伤人、篡死罪、交通淮南等小人（行事推断）；
    不敬、酎金、出界、过律等职事过失仍作普通。

配置键：
  juan, prefix(编号前缀), roster(人物表文件), 时代(函数 元年→时代),
  FOUNDER{段:首封全名}, SURN{段:姓}, EXIST{(段,全名):文件名}, DEFER{(段,全名):备注}, DIS{(段,全名)} 须加“（国侯）”,
  FIX{(段,全名):(全名,文件名)}, SHI{(段,全名):谥}, EXTRA/HUXIAN{(段,全名):[定位]}, YI{(段,全名):异文}, NAMEALT{(段,全名):[别称]},
  SKIP{段} 不处理之行, other_rosters 需同步“已立传”的人物表
"""
import os, re, sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/批次")
from corpus import juan_paras, ROOT
from lizhuan import mark_built
from stubkit import W, L, ID, load_ids, built, dz
from houbiao import parse, year_of
from addhx import add

COMP = ("夏侯", "公孙", "公上", "单父", "昭涉", "司马", "申屠", "阳成")
BARE = re.compile(r"^[元一二三四五六七八九十百。]*$")
EVT = ("坐", "罪", "薨", "反", "国除", "绝", "免", "夺", "诛", "受", "自杀", "死", "谩", "弃市")
NT = str.maketrans({"矦": "侯", "亖": "四", "髙": "高", "竒": "奇"})


def nm_of(who):
    w = who.replace("复封；", "").replace("复封", "")
    return re.sub(r"^.*(侯|子|孙|弟|大夫)", "", w) or w


def shi_of(who):
    m = re.search(r"([^\s子孙弟封复；今年一二三四五六七八九十侯]{1,2})侯[^侯]*$", who)
    return m.group(1) if m else ""


def people(cfg):
    out = []
    for r in parse(cfg["juan"]):
        pn, hs = r["段"], r["侯"]
        if pn in cfg.get("SKIP", ()) or not hs:
            continue
        ps = []
        for i, h in enumerate(hs):
            p = dict(称=h["称"], 名=nm_of(h["称"]), 谥=shi_of(h["称"]), 元年=h["元年"], 元年文=h["元年文"], 栏=h["栏"], 格号=h["栏号"], full=None)
            if i == 0:
                p["full"] = cfg["FOUNDER"].get(pn, h["称"].split("侯", 1)[1] if "侯" in h["称"] else h["称"])
                p["谥"] = h["称"].split("侯", 1)[0] if "侯" in h["称"] else ""
            ps.append(p)
        for idx, d in cfg.get("INSERT", {}).get(pn, []):
            ps.insert(idx, dict(d))
        # 表中只见于纪事句、无“元年”之嗣侯（如“侯千秋坐酎金”），补为一人
        known = {q["名"] for q in ps} | {q["full"] for q in ps if q["full"]} | {(q["full"] or "")[1:] for q in ps}
        lastk = max(q["格号"] for q in ps)
        for k in range(lastk, len(r["格"])):
            for m in re.finditer(r"(?:^|[，。])[^，。]{0,2}侯([^\s，。；、坐为有薨反谋行死夺篡嗣]{1,3}?)(?=坐|有罪|薨|谋反|反|为|行赇|死|夺|篡)", r["格"][k]):
                x = m.group(1)
                if x and x not in known and not any(x.endswith(y) or y.endswith(x) or x.startswith(y) or y.startswith(x) for y in known if y):
                    known.add(x)
                    ps.append(dict(称="侯" + x, 名=x, 谥="", 元年=None, 元年文="", 栏="", 格号=k, full=None, 补=True))
        f0 = ps[0]["full"]
        sur = cfg["SURN"].get(pn) if pn in cfg["SURN"] else next((c for c in COMP if f0.startswith(c)), f0[0] if len(f0) >= 2 else "")
        for p in ps[1:]:
            n = p["名"]
            p["full"] = n if (sur and n.startswith(sur) and len(n) > len(sur)) else sur + n
        seen, uniq = {}, []
        for p in ps:
            if p["full"] in seen:
                seen[p["full"]].setdefault("复", []).append(p); continue
            seen[p["full"]] = p; uniq.append(p)
        out.append(dict(段=pn, 国=r["国"], 人=uniq, 格=r["格"], 头=[h.rstrip("。") for h in r["头"]]))
    # 定案
    import collections
    cnt = collections.Counter()
    for r in out:
        for p in r["人"]:
            k = (r["段"], p["full"])
            if k in cfg.get("FIX", {}):
                p["full"], p["文件0"] = cfg["FIX"][k]; k = (r["段"], p["full"])
            if k in cfg.get("SHI", {}):
                p["谥"] = cfg["SHI"][k]
            if k in cfg.get("EXIST", {}):
                p["处理"], p["文件"] = "已有", cfg["EXIST"][k]
            elif k in cfg.get("DEFER", {}):
                p["处理"], p["文件"], p["备注"] = "待", p.get("文件0") or p["full"], cfg["DEFER"][k]
                if len(p["full"]) < 2 or r["段"] in cfg.get("SUFFIX_ROWS", ()):
                    p["文件"] = f"{p['full']}（{r['国']}侯）"
            else:
                p["处理"], p["文件"] = "新", p.get("文件0") or p["full"]
                if k in cfg.get("DIS", ()):
                    p["文件"] = f"{p['full']}（{r['国']}侯）"
                cnt[p["文件"]] += 1
    import glob
    taken = set()   # 他表已登记之名（多为待立传），新立者避之
    for rf in glob.glob(str(ROOT / "人物" / "史记" / "_*.tsv")):
        if rf.endswith(cfg["roster"].split("/")[-1]):
            continue
        for ln in open(rf, encoding="utf-8").read().splitlines()[1:]:
            cc = ln.split("\t")
            if len(cc) > 1 and not ln.startswith("#"):
                taken.add(cc[1])
    for r in out:
        for p in r["人"]:
            f0 = ROOT / "人物" / "史记" / f"{p['文件']}.md"
            mine = f0.exists() and f"id: {cfg['prefix']}-" in f0.read_text(encoding="utf-8")[:300]
            if p["处理"] == "新" and "（" not in p["文件"] and (r["段"] in cfg.get("SUFFIX_ROWS", ()) or cnt[p["文件"]] > 1 or (f0.exists() and not mine) or len(p["full"]) < 2 or p["文件"] in taken):
                p["文件"] = f"{p['full']}（{r['国']}侯）"
    return out


def run(cfg):
    juan = cfg["juan"]
    T = juan_paras("史记", juan)
    head = next(x.split("｜") for x in T if x.startswith("国名"))
    COLS = [h.rstrip("。") for h in head]
    out = people(cfg)
    load_ids(*cfg.get("other_rosters", ()))
    # 人物表
    rows = []
    old = {}   # 已有人物表之编号沿用，新人接续编号，免得重跑时编号移动
    rp = ROOT / "人物" / cfg["roster"]
    if rp.exists():
        for ln in rp.read_text(encoding="utf-8").splitlines()[1:]:
            cc = ln.split("\t")
            if len(cc) > 1 and cc[0].startswith(cfg["prefix"]):
                old[cc[1]] = cc[0]
    k = max([int(v.split("-")[1]) for v in old.values()] or [0])
    for r in out:
        for p in r["人"]:
            if p["处理"] == "已有":
                continue
            if p["文件"] in old:
                p["id"] = old[p["文件"]]
            elif ID.get(p["文件"]) and not re.match(r"SJ0(18|19|20|21)-", ID[p["文件"]]):   # 他侯表之同名者非一人
                p["id"] = ID[p["文件"]]
            else:
                k += 1
                p["id"] = f"{cfg['prefix']}-{k:03d}"
            note = p.get("备注") or ("首封" if p is r["人"][0] else "嗣侯")
            rows.append((p["id"], p["文件"], f"{r['国']}{p['谥']}侯", note))
    with open(ROOT / "人物" / cfg["roster"], "w", encoding="utf-8") as f:
        f.write("编号\t正名\t本卷称谓\t备注\t状态\t文件\n")
        seen = set()
        for i, n, c, b in rows:
            if n not in seen:
                seen.add(n); f.write(f"{i}\t{n}\t{c}\t{b}\t待立传\t\n")
    load_ids(cfg["roster"], *cfg.get("other_rosters", ()))

    def cell(pn, k):
        return L("史记", juan, pn, T[pn - 1].split("｜")[k])

    def events(p, pn, c0, c1, last):
        res = []
        g = p["full"][2:] if p["full"][:2] in COMP else p["full"][1:] if len(p["full"]) > 1 else p["full"]
        keys = ({p["full"], p["名"]} if len(p["名"]) > 1 else {p["full"]}) | {x + y for x in {g, p["名"]} for y in ("坐", "反", "有罪", "薨", "受", "为")} | {"侯" + x for x in {g, p["名"]}}
        for k in range(c0, c1 + 1):
            for s in re.split(r"(?<=。)", T[pn - 1].split("｜")[k]):
                if s.strip("。") and (any(t in s for t in keys) or (last and k == c1 and not res and "国除" in s)) and any(e in s for e in EVT):
                    res.append((k, s))
        return res

    def judge(evs):
        for k, s in evs:
            if re.search(r"谋反|坐反|反，国除|禽兽|杀人|贼杀|谋杀|坐杀|略人|祝诅|咒诅|伤人二旬内死|姊妹奸|与姊奸|与女弟奸", s):
                return "恶贼", s, k
        for k, s in evs:
            if re.search(r"奸|受赇|行赇|谩|诈|受淮南王财物|盗|伤人|与淮南王女陵通|争财|枉法|不偿人责|铸白金|买塞外禁物|请求吏|不法|擅繇|听谒|不以实|篡死罪|遗淮南书", s):
                return "小人", s, k
        return None

    def colname(k):
        h = COLS[k] if k < len(COLS) else ""
        return "孝武" if h.startswith("建元") else next((x for x in ("高祖", "孝惠", "高后", "孝文", "孝景", "孝武", "元光", "元朔", "元狩", "元鼎", "元封", "太初") if h.startswith(x)), h)

    n_new = n_hx = 0
    for r in out:
        pn, guo, ppl = r["段"], r["国"], r["人"]
        COLS[:] = r["头"]          # 各段表头不同（如惠景间表分孝惠、孝文、孝景三段）
        c = T[pn - 1].split("｜")
        last_col = len(c) - 1 if not COLS[-1].startswith("侯第") else len(c) - 2
        fam_sf = "臣属"
        for i, p in enumerate(ppl):
            first = i == 0
            c0 = max(p["格号"], 2)
            nxt = ppl[i + 1] if i + 1 < len(ppl) else None
            c1 = nxt["格号"] if nxt else last_col
            span = [k for k in range(c0, c1 + 1) if c[k].strip() and not BARE.match(c[k])]
            locs = ([cell(pn, 1)] if first and c[1].strip() else []) + [cell(pn, k) for k in span]
            if p["处理"] == "已有":
                n_hx += add(p["文件"], *locs); continue
            if p["处理"] == "待":
                continue
            evs = events(p, pn, c0, c1, nxt is None)
            if not p["谥"]:
                p["谥"] = next((q["谥"] for q in p.get("复", []) if q["谥"]), "")
            die = None
            for k, s in evs:
                m = re.match(r"([^，]*?年)[^，]*，[^，]*?薨", s)
                if "薨" in s and m:
                    y = year_of(colname(k), m.group(1))
                    if y:
                        die = dz(y, m.group(1), f"表中{colname(k)}栏“{s.rstrip('。')}”", cell(pn, k))
            if not die and nxt and nxt["元年"] and p["谥"] and not any(re.search(r"罪|免|绝|夺|反", s) for _, s in evs) \
                    and not nxt["称"].startswith(("封", "复封")):
                die = dz(nxt["元年"] + 1, f"{nxt['栏']}{nxt['元年文'] or ''}嗣侯元年之前一年",
                         f"表中{nxt['栏']}栏“{nxt['元年文']}，{nxt['称']}元年”，嗣侯元年为前{nxt['元年']}年，则{p['full']}卒于前一年", cell(pn, nxt["格号"]))
            key = (pn, p["full"])
            if key in cfg.get("DIE", {}):
                die = cfg["DIE"][key]
            pj = judge(evs)
            if cfg.get("身份", {}).get(key):
                fam_sf_override = cfg["身份"][key]
            else:
                fam_sf_override = None
            meta = dict(别称=sorted({f"{guo}侯", f"{guo}{p['谥']}侯"} | set(cfg.get("NAMEALT", {}).get(key, []))), 身份="臣属", 品评="普通", 品评依据类型="无")
            if p["文件"] != p["full"]:
                meta["姓名"] = p["full"]
            if first and COLS[-1].startswith("侯第") and c[-1].strip().rstrip("。"):
                pos = c[-1].strip().rstrip("。")
            if first:
                meta["身份"] = cfg.get("身份", {}).get(key) or ("宗室" if re.search(r"王子|孝惠子|长公主", c[1]) else "四夷" if re.search(r"匈奴|东胡|归义", c[1])
                                                           else "将领" if re.search(r"将|击|都尉|骑|卒|执盾", c[1]) else "臣属")
                fam_sf = meta["身份"]
                meta["备注"] = (f"{c[1].rstrip('。')}；" if c[1].strip() else "") + f"封{guo}侯" + (f"，谥{p['谥']}" if p["谥"] else "")
            else:
                if fam_sf in ("宗室", "四夷"):
                    meta["身份"] = fam_sf
                rel = re.match(r"^(?:复)?封(.+?)(子|孙|曾孙|弟)", p["称"])
                meta["备注"] = (f"{rel.group(1)}之{rel.group(2)}，" if rel else "") + f"继{ppl[i - 1]['full']}为{guo}侯" + (f"，谥{p['谥']}" if p["谥"] and p["谥"] != "今" else "")
            if first and COLS[-1].startswith("侯第") and c[-1].strip().rstrip("。"):
                meta["备注"] += f"；位次第{pos}"
            if fam_sf_override:
                meta["身份"] = fam_sf_override
            if p.get("补"):
                meta["备注"] += "（表中无其元年，据纪事句补）"
            if evs:
                meta["备注"] += "；" + evs[-1][1].rstrip("。")
            if die:
                meta["生卒"] = {"生": None, "卒": die}
            if key in cfg.get("YI", {}):
                meta["异文"] = cfg["YI"][key]
            meta["检索词"] = [p["full"]] if len(p["full"]) >= 2 else [f"{guo}侯"]
            pp = []
            if pj:
                meta.update(品评=pj[0], 品评依据类型="行事推断", 推断理由=pj[1].rstrip("。"))
                pp = [cell(pn, pj[2])]
            main = locs[:2] + cfg.get("EXTRA", {}).get(key, []) + locs[2:]
            W(p["文件"], meta, main=main, pingping=pp, huxian=cfg.get("HUXIAN", {}).get(key, []),
              时代=cfg["时代"](p["元年"] or 190, first), scan_note="侯者年表中人，他书多仅见汉书诸侯表")
            n_new += 1
    mark_built(cfg["roster"], built)
    for rf in cfg.get("other_rosters", ()):
        mark_built(rf, built)
    return n_new, n_hx, out
