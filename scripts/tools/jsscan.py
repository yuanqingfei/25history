"""晋书人物全史扫描复核。
  list 前缀…   列出未复核者的候选命中：宋书、魏书全列；其余各书只列语境含晋及十六国人事字样者（余者视为同名异人、字面误中），每条附缺省去向（互/后）
  ok 决定文件  缺省全收候选；决定文件只写例外，每行“编号 -1,3”（剔除）、“编号 互1,3”／“编号 后2”（改去向）、“编号 无”（全不收）／“编号 =0,2”（只收）／“编号 去魏书,北史”／“编号 留晋书,宋书”；“前缀”行 “* SGZ001” 指明本次范围
命中缓存于 /tmp/jsscan/。"""
import sys, re, json
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / "scripts"))
import scanreview as sr
from scan import scan
C = Path("/tmp/jsscan_" + R.name); C.mkdir(exist_ok=True)
TOK = re.compile(r"晋|典午|永嘉|太康|泰始|元康|太安|太兴|咸和|咸康|永和|升平|太和中|太元|隆安|义熙|元熙|渡江|过江|江左|江东|中兴|中朝|东渡|淝水|肥水|司马[懿师昭炎]|宣王|景王|文王|王[导敦谢羲献猛坦戎衍祥]|谢[安玄石万]|桓[温玄冲]|刘[琨裕渊曜聪牢]|元海|祖逖|陶[侃潜]|庾[亮冰翼]|郗[鉴超]|温峤|周[𫖮处]|陆[机云]|羊祜|杜预|张华|贾充|石[勒虎季崇]|苻[坚健生]|慕容|姚[苌兴]|吕光|秃发|沮渠|赫连|乞伏|李[雄特寿势]|苏峻|孙恩|卢循|八王|五胡|竹林|七贤|兰亭|中正|干宝|臧荣绪|昔|古[之人]|撰|卷")
ALL = re.compile(r"昔|古|若|譬|如|犹|比|之[言事志]|撰|卷|庙|祠|墓|冢|赠|封其|后[也裔]|孙[也]|子孙|世孙")
BIG = re.compile(r"庙|祠|祀|追封|追谥|谥|冢|墓|配享|赠|陵|宅|故城|撰|[一二三四五六七八九十]卷")


def people(prefixes):
    for f in sorted((R / "人物/晋书").glob("*.md")) + sorted(x for x in (R / "人物/后汉书").glob("*.md") if False):
        t = f.read_text(encoding="utf-8")
        i = re.search(r"^id: (\S+)", t, re.M).group(1)
        if any(i.startswith(p) for p in prefixes) or (Path("/tmp/jsextra").exists() and i in Path("/tmp/jsextra").read_text().split()):
            yield i, f, t


def cand(hits, als):
    out = []
    for k, (b, j, pn, _t, x) in enumerate(hits):
        if b in ("宋书", "魏书") or TOK.search(x) or (len(hits) <= 4 and b not in ("明史", "清史稿", "元史", "金史", "辽史")):
            p = min([x.find(a) for a in als if a in x] or [0])
            out.append((k, "互" if b in ("宋书", "魏书") and not ALL.search(x) else "后", b, j, pn, x[max(0, p - 14):p + 24]))
    if len(out) > 40:
        out = [c for c in out if BIG.search(hits[c[0]][4]) or (c[1] == "互" and c[2] in ("宋书", "魏书"))][:60]
    return out


def main():
    if sys.argv[1] == "list":
        for i, f, t in people(sys.argv[2:]):
            m = sr._meta(t); sc = m.get("全史扫描") or {}
            if sc.get("复核") is not False: continue
            hits = [list(h) for h in scan(f)[1]]
            cs = cand(hits, sr._als(m))
            (C / f"{i}.json").write_text(json.dumps([m["姓名"], sr._als(m), hits, [c[:2] for c in cs]], ensure_ascii=False))
            if cs:
                print(f"#{i} {f.stem} {len(hits)}")
                show = cs if len(cs) <= 7 or "-a" in sys.argv else cs[:3] + [c for c in cs[3:] if c[2] not in ("宋书", "魏书")][:4]
                for c in show: print(f"{c[0]}{c[1]}{c[2]}{c[3]}|{c[5]}")
                if len(show) < len(cs): print(f"…共{len(cs)}")
    else:
        ex, scope = {}, []
        for ln in Path(sys.argv[2]).read_text(encoding="utf-8").splitlines():
            if ln.startswith("*"): scope += ln.split()[1:]
            elif ln.strip():
                a, *r = ln.split(); ex.setdefault(a, []).extend(r)
        rows, n = {}, 0
        for i, f, t in people(scope):
            q = C / f"{i}.json"
            if not q.exists(): continue
            nm, als, hits, cs = json.loads(q.read_text()); d = {k: v for k, v in cs}
            for r in ex.get(i, []):
                if r == "无": d = {}
                elif r[0] == "=": d = {k: v for k, v in d.items() if k in {int(x) for x in r[1:].split(",")}} | {int(x): "后" for x in r[1:].split(",") if int(x) not in d}
                elif r.startswith("去"): d = {k: v for k, v in d.items() if hits[k][0] not in r[1:].split(",")}
                elif r.startswith("留"): d = {k: v for k, v in d.items() if hits[k][0] in r[1:].split(",")}
                elif r[0] == "-": [d.pop(int(x), None) for x in r[1:].split(",")]
                else: d.update({int(x): r[0] for x in r[1:].split(",")})
            out = []
            for k in sorted(d):
                b, j, pn, _t, x = hits[k]
                if len(x) > 120:
                    kk = min([x.find(a) for a in als if a in x] or [0]); x = x[max(0, kk - 40):kk + 50]
                out.append([i, nm, "互见" if d[k] == "互" else "后世", f"{b}·{j}·{pn}｜{x}", ""])
            out.append([i, nm, "排除", "", "先按时代语境筛出候选，再逐条看过；" + ("其余" if out else "") + "皆同名异人、字面误中或泛泛引用"])
            rows[i] = out; n += len(out) - 1
        L = [l for l in sr.TSV.read_text(encoding="utf-8").splitlines() if l.split("\t")[0] not in rows]
        for o in rows.values(): L += ["\t".join(str(c).replace("\t", " ") for c in r) for r in o]
        sr.TSV.write_text("\n".join(L) + "\n", encoding="utf-8"); sr.load.cache_clear()
        print("复核", len(rows), "人，收", n, "条"); sr.main()


main()
