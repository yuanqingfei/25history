"""晋书卷1—10（帝纪）批次共用：他段（各工作区）已编人物一律沿用其正名编号，只作 DEFER 与待补互见，不重立。
go(卷, 篇名, NEW, AMB=本卷歧名之正解“正名 正名@段,段 …”, NOD=同名误中, DEF=“正名=宋书卷1 …”新编号之待立传者, DA=额外待补, …)
他段人物表汇总为临时文件 人物/晋书/_外区临时人物表.tsv（不入库，见 外区()）。"""
import sys, re, glob, collections
from pathlib import Path
sys.path.insert(0, "scripts/批次")
import jskit
from jskit import run, unhx, auto, rosters, juan_paras, BOOK, find_book
from jsd import MIS
from batch378 import daibu
import batch378
batch378.spec = jskit.spec
TMP = Path("人物/晋书/_外区临时人物表.tsv")

# 诸王在帝纪多以“封号＋名”出现：正名后缀=检索词
PR = {}
for x in """伷=东莞王伷,琅邪王伷 孚=安平王孚,安平献王孚,叔祖父孚 望=义阳王望,大司马望,从伯父望 炽=豫章王炽 邺=秦王邺,奉秦王 睿=琅邪王睿 岳=琅邪王岳,弟岳为吴王 丕=琅邪王丕 奕=东海王奕,琅邪王奕 昱=会稽王昱,琅邪王昱,皇子昱
德文=琅邪王德文,皇子德文 威=义阳王威,章武王威,河间王威 随=谯王随 楙=东平王楙,竟陵王楙 辅=太原王辅,渤海王辅 晃=下邳王晃 晃（新蔡王）=新蔡王晃 瓌=太原王瓌 珪=高阳王珪 衡=常山王衡 景（沛顺王）=子文 权=彭城王权 纮=彭城王纮,高密王纮
俊=高密王俊 泰=陇西王泰 腾=东嬴公腾,东燕王腾,新蔡王腾,将军腾 模=南阳王模,平昌公模 保=南阳王保,晋王保 绥=范阳王绥 虓=范阳王虓,将军虓 遂=济南王遂 逊=谯王逊 承（南宫王）=南宫王承,亭侯承 睦=中山王睦,丹水侯睦 陵=任城王陵,北海王陵
斌=西河王斌,陈王斌 干=平原王干 觐=琅邪王觐,琅邪恭王觐 澹=武陵王澹,弟澹 繇=东安公繇,东安王繇 漼=淮陵王漼,尚书漼 骏=扶风王骏,汝阴王骏 畅=扶风王畅 歆=新野公歆,新野王歆 肜=梁王肜 攸=齐王攸,弟攸 蕤=东莱王蕤,子蕤 赞=广汉王赞 寔=北海王寔,侯寔
遹=广陵王遹,太子遹,庶人遹 臧=皇孙臧,濮阳王臧,太孙臧 尚（愍怀太子子）=襄阳王尚,尚为襄阳王 亮=汝南王亮,扶风王亮 羕=西阳王羕,西阳公羕,弋阳王羕 宗=南顿王宗 熙=汝阳王熙 祐=汝南王祐 玮=楚王玮,始平王玮 伦=赵王伦,琅邪王伦 冏=齐王冏 颖=成都王颖 颙=河间王颙,太原王颙 越=东海王越,司空越
轨=毗陵王轨 柬=秦王柬,南阳王柬,汝南王柬,秦献王柬 景度=皇子景度,城阳王景度 宪=城阳王宪,皇子宪 祗=东海王祗,皇子祗 裕=始平王裕,皇子裕 允=淮南王允,濮阳王允 该=新都王该 遐=清河王遐 晏=吴王晏,宾徒王晏,吴孝王晏 裒=宣城公裒,琅邪王裒 冲=东海王冲 晞=武陵王晞,皇子晞
𩼔=晞子𩼔,梁王𩼔 遵=新宁王遵,武陵王遵,子遵 焕=琅邪王焕,侯焕 道子=道子 元显=元显 统（汝南王）=汝南王统 覃=清河王覃,太子覃,子覃 崇（新蔡王）=新蔡王崇,弟崇为新蔡 隆=安平王隆,侯隆,安平穆王隆 奇=义阳王奇 混=章武王混 休（章武王）=章武王休 珍=章武王珍 范之=章武王范之,子范之 秀=章武王秀
弘（中丘王）= 韡=下邳王韡 缉（高阳王）=高阳王缉,子缉 敦（常山王）=安平王敦,弟敦 植=彭城王植 释=彭城王释 雄=彭城王雄 玄=彭城王玄 弘之=彭城王弘之 纯之=高密王纯之 弼（新蔡王）=新蔡王弼,子弼 邈=新蔡王邈,弼弟邈 耽=中山王耽,济南王耽 邃=安平王邃 钦（河间王）=河间王钦,乐成王钦
蕴（淮陵王）=淮陵王蕴,宗室蕴 翘=梁王翘,世子翘 遵之=汝南王遵之 范（襄阳王）=襄阳王范,子范 硕=子硕 彦璋=彦璋 迪=汉王迪,子迪 祥=南平王祥 端=豫章王端 季度=季度 球之=球之 修之=会稽王修之,子修之 恢之（高密王）=高密王恢之 法莲=法莲 乂=长沙王 郁（秦王）=秦王郁 悝（梁王）=梁王悝
承=谯王承 无忌=谯王无忌 恬=谯王恬 尚之=谯王尚之 恢之=司马恢之 珍之=梁王珍之 龢=梁王龢 宝=武陵王孙宝 延祚=延祚 永祚=永祚 兆=皇弟兆 义（毗陵王）=毗陵王仪,子仪 恢（渤海殇王）=皇子恢 惠= 冰=子冰 英=英为济阳 超（齐王）=超为淮南 固=子国为汉 绍（乐平县王）=子绍,乐平王绍 泓=太原王泓 毗=世子毗 融（乐成县王）=子融 铨=豫章王诠,太子诠 忠=赵王 楙=东平王楙,竟陵王楙 略=高密王简 羲=汝南王羲 昙之=河间王昙之 聃=皇子聃 曜=昌明 国镇=国镇 滋=沛王滋 演=演为代 殷=常山王殷 质=九门侯质 洪（司马望子）=河间王洪,河间平王洪 珣之=珣之 炤=子炤""".split():
    a, _, b = x.partition("=")
    if b: PR["司马" + a] = b.split(",")


def 已入库(k):
    import subprocess
    return subprocess.run(["git", "cat-file", "-e", f"HEAD:人物/晋书/{k}.md"], capture_output=True).returncode == 0


def 外区():
    """其他工作区（只读）晋书人物表之并集，写成临时人物表，供编号沿用"""
    import subprocess      # 本工作区已入库之人物文件；未入库者（本批草立）仍以他段为准
    have = {Path(x).stem for x in subprocess.run(["git", "-c", "core.quotepath=false", "ls-tree", "-r", "--name-only", "HEAD", "人物"], capture_output=True, text=True).stdout.split("\n") if x.endswith(".md")}
    have |= {l.split("\t")[1] for l in open("人物/晋书/_传主预编人物表.tsv", encoding="utf-8").read().splitlines()[1:]}
    seen, out = {}, []
    for w in "macbe":
        for f in sorted(glob.glob(f"../{w}/人物/晋书/_*人物表.tsv")):
            if "临时" in f: continue
            for l in open(f, encoding="utf-8").read().splitlines()[1:]:
                r = (l.split("\t") + [""] * 6)[:6]
                if not r[1] or r[1] in seen or r[1] in have: continue
                seen[r[1]] = 1; out.append([r[0], r[1], r[2], r[3], "待立传", ""])
    TMP.write_text("编号\t正名\t本卷称谓\t备注\t状态\t文件\n" + "\n".join("\t".join(r) for r in out) + "\n", encoding="utf-8")


def daibu2(J, nm, names, segs=None):
    p = Path("docs/待补互见.tsv"); L = p.read_text(encoding="utf-8").splitlines(); have = set(L); n = 0
    for l in (auto(str(J), names) if names else []):
        if segs and l.split("｜")[0].split("·")[2] not in segs: continue
        if f"{nm}\t{l}" not in have: L.append(f"{nm}\t{l}"); have.add(f"{nm}\t{l}"); n += 1
    p.write_text("\n".join(L) + "\n", encoding="utf-8")
    return n


def 净(J, keep):
    """清去本卷旧次运行误登之待补（今不在待补名单者）"""
    import subprocess
    旧 = set(subprocess.run(["git", "show", "ac2390bc6:docs/待补互见.tsv"], capture_output=True, text=True).stdout.splitlines())
    p = Path("docs/待补互见.tsv"); L = p.read_text(encoding="utf-8").splitlines()
    p.write_text("\n".join(l for l in L if not (f"\t晋书·{J}·" in l and l.split("\t")[0] not in keep and l not in 旧)) + "\n", encoding="utf-8")


def go(J, title, NEW, AMB="", NOD="", DEF="", BU="", FAM=None, era="西晋", HX="", SKIP=(), UN=(), ALIAS=(), LIFE=None, ALL="", AL="", DA="", DB=""):
    J = str(J); 外区(); ext = {l.split("\t")[1] for l in TMP.read_text(encoding="utf-8").splitlines()[1:]}; ls = []
    for l in NEW.strip().splitlines():
        k = l.split("|")[0].strip(); a = next((x[2:] for x in l.split("|") if x.startswith("称=")), "")
        if k in ext and not (Path(f"人物/晋书/{k}.md").exists() and 已入库(k)): Path(f"人物/晋书/{k}.md").unlink(missing_ok=True); print("他段已立，沿用：", k); AMB += " " + (k if "（" in k else ""); continue
        if re.sub(r"（.*", "", k) in {re.sub(r"（.*", "", e) for e in ext}: print("留意同名：", k, [e for e in ext if re.sub(r"（.*", "", e) == re.sub(r"（.*", "", k)])
        ls.append(l)
    NEW = "\n".join(ls); t = "\n".join(juan_paras(BOOK, J))
    newn = [l.split("|")[0].strip() for l in NEW.strip().splitlines() if l.strip()]
    nod = set(NOD.split()); reg = rosters(); base = lambda k: re.sub(r"（.*", "", k)
    G = collections.defaultdict(list)
    for k, r in reg.items():
        if r[0][:2] in ("JS", "SG"): G[base(k)].append(k)
    amb = dict((x.partition("@")[0], x.partition("@")[2]) for x in AMB.split()); miss = [x for x in amb if x not in reg]
    assert not miss, ("歧名未登记", miss)
    built = lambda k: bool(reg[k][5]) and bool(find_book(k))
    skip, da, hx, unk = [], {}, [], []
    t2 = t
    for a in sorted({a for v in PR.values() for a in v}, key=len, reverse=True): t2 = t2.replace(a, "□")
    nb = {base(x) for x in newn}
    skip += [k for k in reg if len(base(k)) > 1 and base(k) in t and base(k) not in t2 and k not in newn]
    for b, ks in G.items():
        if len(b) < 2 or b not in t: continue
        if b not in t2 or (b in nb and not any(k in amb for k in ks)):      # 只见于“封号王名”，或本卷另立同名者
            skip += [k for k in ks if k not in newn and not any(x in t for x in PR.get(k, []))]; continue
        right = [k for k in ks if k in amb]
        if len(ks) > 1:
            cand = [k for k in ks if k not in newn]
            if not right and not (set(cand) & nod) and not set(ks) & set(newn): unk.append(b + str(cand))
            skip += [k for k in cand if k not in right]
            for k in right:
                if k in newn: continue
                seg = amb[k].split(",") if amb[k] else None
                if built(k):
                    if seg: skip.append(k); hx += [f"{k}|{s}:{b}" for s in seg]
                else: da[k] = ([b], seg)
        elif ks[0] not in newn and ks[0] not in nod:
            if not built(ks[0]) and ks[0] not in PR: da[ks[0]] = ([b], amb.get(ks[0]).split(",") if amb.get(ks[0]) else None)
        elif ks[0] in nod: skip.append(ks[0])
    for k, al in PR.items():
        if k in reg and k not in newn and any(a in t for a in al) and k not in nod:
            if built(k): hx += [f"{k}|{p}:{a}" for a in al for p, x in enumerate(juan_paras(BOOK, J), 1) if a in x]
            else: da[k] = (al, None)
    for x in AL.split():      # 异称：正名=称,称
        k, _, v = x.partition("=")
        assert k in reg, k
        if built(k): hx += [f"{k}|{p}:{a}" for a in v.split(",") for p, s in enumerate(juan_paras(BOOK, J), 1) if a in s]
        else: da[k] = ((da[k][0] if k in da else []) + v.split(","), None)
    das = [l.strip() for l in DA.strip().splitlines() if l.strip()]
    for l in das:
        k = l.split("|")[0]; assert k in reg and not built(k), ("DA", k); da.setdefault(k, ([], None))
    if unk: print("歧名未定（皆未收）：", " ".join(unk))
    de = [f"{k}={re.search(r'卷(\d+)', reg[k][3]).group(1) if re.search(r'^本传在晋书卷(\d+)', reg[k][3]) else int(reg[k][0][2:5])}" for k in da if k in reg]
    de = [x for x in de]
    run(J, title, NEW, " ".join(de) + " " + DEF, BU, FAM=FAM, era=era, HX="\n".join(sorted(set(hx))) + "\n" + HX, SKIP=tuple(SKIP) + MIS + ("周勃（山阴贼）", "王度（东阿县丞）", "周宣", "顾相", "宋钧（济南）", "礼仪", "唐虞", "周成", "王邑（河东太守）", "周坚（周抚）") + tuple(skip), ALIAS=ALIAS, LIFE=LIFE)
    n = sum(daibu2(J, k, *v) for k, v in da.items())
    for x in DB.split():      # 主传在他段未完之卷：只登待补，不编号
        k, _, v = x.partition('=')
        n += daibu2(J, k, v.split(',') if v else [base(k)])
    if das: daibu(J, "\n".join(das))
    for x in DEF.split():
        k = x.split("=")[0]; n += daibu2(J, k, [base(k)]) if base(k) in t else 0
    print("待补", len(da), "人", n, "条：", " ".join(da))
    from addhx import add
    for it in ALL.split():
        nm, _, ks = it.partition("="); ks = ks.split(",") if ks else [base(nm)]
        s = open(f"人物/晋书/{nm}.md", encoding="utf-8").read(); H = []
        for k in range(1, 131):
            if k != int(J): H += [l for l in auto(str(k), ks) if f"[{l.split('｜')[0]}｜" not in s]
        add(nm, *H, book=BOOK)
    if UN: unhx(J, *[u for u in UN if find_book(u)])
    TMP.unlink()
    净(J, set(da) | {x.split('=')[0] for x in (DEF + ' ' + DB).split()} | set(newn))
