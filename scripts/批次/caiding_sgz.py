"""2026-12-23 用户裁定（三国志）：
一、同一人合并：王陵（王允兄子）→王凌，钟峻→钟骏，刘子奇→刘陶，舒仲膺→舒仲应，刘熙（交州）→刘熙（经师），王含（蜀）→王含（蜀监军），龚德绪→龚禄。
二、季汉辅臣赞六人：主底本卷45第42段脱注文一段，据备选底本补入（scripts/jiaokan_jian.tsv），马盛衡、马承伯、李孙德、李伟南、王义彊改用本名，另立龚衡。
一次性脚本，已运行，勿重跑。"""
import re, sys, os, glob
sys.path.insert(0, "scripts/批次")
import yaml
from sgzkit import W, WEIPING, built, load_ids, mark_built, spec, life, fam, bu, find_book, ROOT
from lizhuan import _D
from mergeid import merge
from addhx import add
from fm import alias

P = lambda b, n: ROOT / "人物" / b / f"{n}.md"
def rd(p):
    _, h, b = p.read_text(encoding="utf-8").split("---\n", 2); return yaml.safe_load(h), b
def wr(p, m, b):
    p.write_text("---\n" + yaml.dump(m, Dumper=_D, allow_unicode=True, sort_keys=False, width=1000) + "---\n" + b, encoding="utf-8")

# (留存书, 留存文件, 并入书, 并入文件, 头部改动)
MG = [
 ("三国志", "王凌", "后汉书", "王陵（王允兄子）", dict(别称=["王陵"], 异文="后汉书·66·33作“兄子晨、陵”，三国志作“凌”，同记王允被害、与兄晨脱归乡里事，合为一人。", 消歧=None)),
 ("三国志", "钟骏", "三国志", "钟峻", dict(别称=["钟峻"], 异文="卷13作“子骏嗣”，卷28诏书作“峻、辿兄弟特原”，同为钟毓之子，合为一人。", 备注="钟毓子，嗣；钟会兄子，会所养，会败当诛，以祖父繇、父毓之功特原")),
 ("后汉书", "刘陶", "三国志", "刘子奇", {}),
 ("后汉书", "舒仲应", "三国志", "舒仲膺", dict(别称=["舒仲膺"], 异文="后汉书作“仲应”，三国志作“仲膺”，合为一人。", 备注="舒伯膺之弟，兄弟争死，海内义之；袁术沛相，散米十万斛给饥民。裴松之注引博物志：仲膺名邵，为伯膺亲友报怨，袁术时为阜陵长（史外材料）")),
 ("三国志", "刘熙（经师）", "三国志", "刘熙（交州）", dict(备注="避地交州之经师，善郑氏学；许慈师事之，程秉与之考论大义，薛综从之学；所作释名为韦曜所论")),
 ("三国志", "王含（蜀监军）", "三国志", "王含（蜀）", {}),
 ("三国志", "龚禄", "三国志", "龚德绪", dict(字="德绪", 备注="字德绪，巴西安汉人；郡从事牙门将，越嶲太守，随诸葛亮南征，为蛮夷所害，年三十一；与张嶷友善")),
]
def merges():
    M = {}
    for kb, kn, db, dn, ch in MG:
        pk, pd = P(kb, kn), P(db, dn)
        mk, bk = rd(pk); md, bd = rd(pd)
        for b, js in (md.get("出现卷") or {}).items():
            c = mk["出现卷"].setdefault(b, []); c += [j for j in js if j not in c]
        mk["检索词"] += [w for w in md["检索词"] if w not in mk["检索词"]]
        for k, v in ch.items():
            if v is None: mk.pop(k, None)
            elif k == "别称": mk[k] = (mk.get(k) or []) + [x for x in v if x not in (mk.get(k) or [])]
            else: mk[k] = v
        ex = []
        for ln in bd.split("\n"):
            if ln.startswith(("> ", "- ")) and ln[2:].strip() and ln[2:] not in bk and "- " + ln[2:] not in ex: ex.append("- " + ln[2:])
        if ex:
            if "\n## 互见\n" in bk:
                a, c = bk.split("\n## 互见\n", 1); bk = a + "\n## 互见\n\n" + "\n".join(ex) + "\n" + c.lstrip("\n")
            else: bk = bk.rstrip("\n") + "\n\n## 互见\n\n" + "\n".join(ex) + "\n"
        wr(pk, mk, bk); pd.unlink()
        M[md["id"]] = (mk["id"], kn, "")
        for t in ("扫描复核", "品评", "补正文"):     # 被并编号的复核、品评行：排除、未评价者删，余改号
            f = ROOT / f"docs/{t}.tsv"; L = f.read_text(encoding="utf-8").split("\n"); o = []
            for l in L:
                c = l.split("\t")
                if c[0] == md["id"]:
                    if t == "品评" or (len(c) > 2 and c[2] == "排除"): continue
                    c[0] = mk["id"]; l = "\t".join(c)
                o.append(l)
            f.write_text("\n".join(o), encoding="utf-8")
        for f in glob.glob("家族/*.md"):
            s = open(f, encoding="utf-8").read()
            if md["id"] not in s: continue
            _, h, b = s.split("---\n", 2); y = yaml.safe_load(h); ids = {m["id"] for m in y["成员"]}
            o = []
            for m in y["成员"]:
                if m["id"] == md["id"]:
                    if mk["id"] in ids: continue
                    m["id"], m["姓名"] = mk["id"], kn
                for k in ("父", "母"):
                    if m.get(k) == md["id"]: m[k] = mk["id"]
                rel = []
                for r in m.get("其他关系") or []:
                    if r["对象"] == md["id"]: r["对象"] = mk["id"]
                    if r["对象"] != m["id"] and r not in rel: rel.append(r)
                if m.get("其他关系"): m["其他关系"] = rel
                o.append(m)
            y["成员"] = o
            open(f, "w", encoding="utf-8").write("---\n" + yaml.dump(y, allow_unicode=True, sort_keys=False, width=1000) + "---\n" + b)
            print("  家族", f, len(ids), "→", len(o))
        print(kn, "←", dn, "并入", len(ex))
    merge(M)

R = "三国志/_邓张宗杨传人物表.tsv"
PPL = """马盛衡|马勋|盛衡|巴西阆中人；刘璋州书佐；先主辟左将军属，转州别驾从事，卒；以才干自显，归信于州党|42:盛衡名勋~别驾从事，卒;42:勋、齐皆以才干自显见~姚伷;42:国山休风|三国蜀先主时
马承伯|马齐|承伯|巴西阆中人；太守张飞功曹，飞贡之先主，为尚书郎；丞相掾，广汉太守，复为参军；诸葛亮卒，为尚书；以才干自显|42:盛衡名勋;42:齐为太守张飞功曹~亮卒，为尚书;42:勋、齐皆以才干自显见~姚伷;42:国山休风|三国蜀先主后主时
李孙德|李福|孙德|梓潼涪人；先主书佐，西充国长、成都令；巴西太守，江州督，扬威将军；尚书仆射，平阳亭侯；延熙初以前监军领大将军司马，卒|42:孙德名福~领司马，卒;42:国山休风|三国蜀先主后主时
李伟南|李朝|伟南|广汉郪人，李邵之兄；郡功曹，举孝廉，临邛令，别驾从事；随先主东征吴，卒于永安|42:伟南名朝~卒于永安;42:国山休风|三国蜀先主时
王义彊|王士|义彊|广汉郪人，王甫从兄；从先主入蜀，举孝廉，符节长，牙门将，宕渠太守，徙犍为；转益州太守，将南行，为蛮夷所害|42:义彊名士~为蛮夷所害;42:国山休风|三国蜀先主后主时
|龚衡||巴西安汉人，龚禄之弟；景耀中为领军|42:弟衡，景耀中为领军|三国蜀后主时"""
def people():
    f = ROOT / "人物" / R; s = f.read_text(encoding="utf-8")
    for l in PPL.splitlines():
        old, nm, zi, note, sp, era = l.split("|")
        if old:
            r = re.search(rf"^(\S+)\t{old}\t.*$", s, re.M)
            s = s.replace(r[0], f"{r[1]}\t{nm}\t{old}\t{note}\t待立传\t"); P("三国志", old).unlink()
        else:
            n = max(int(x) for x in re.findall(r"^SGZ045-(\d+)", s, re.M)) + 1
            s = s.rstrip("\n") + f"\nSGZ045-{n:03d}\t{nm}\t衡\t{note}\t待立传\t\n"
    f.write_text(s, encoding="utf-8")
    load_ids(R)
    for l in PPL.splitlines():
        old, nm, zi, note, sp, era = l.split("|")
        look = [nm, old, zi] if old else [nm, "弟衡"]
        main = spec(sp, "45", look)
        meta = dict(身份="臣属", 备注=note, 检索词=[nm] + ([old] if old else []), **WEIPING)
        if zi: meta["字"] = zi
        if nm == "李朝": meta["生卒"] = {"生": None, "卒": life("222:章武二年::42:章武二年卒于永安", "45", look, main)}
        if nm == "王士": meta["生卒"] = {"生": None, "卒": life("225:建兴三年:义彊于诸葛亮南征时转益州太守，将行遇害；亮南征在建兴三年，即225年:42:会丞相亮南征", "45", look, main)}
        W(nm, meta, main=main, 时代=era, first="三国志")
    mark_built(R, {k: v for k, v in built.items()})
    def head(nm, **kw):
        p = P("三国志", nm); m, b = rd(p)
        for k, v in kw.items():
            m[k] = {**(m.get("生卒") or {}), **v} if k == "生卒" else v
        wr(p, m, b)
    L = spec("42:德绪名禄~弟衡，景耀中为领军", "45", ["龚禄"])
    bu("龚禄", L[0], after="首", book="三国志")
    head("龚禄", 生卒={"生": life("195:（据年岁推）:建兴三年（225年）死，时年三十一，上推生于195年:42:时年三十一", "45", ["龚禄"], []),
                     "卒": life("225:建兴三年::42:建兴三年，为越嶲太守", "45", ["龚禄"], [])})
    y = spec("42:伷字子绪~在作赞之后", "45", ["姚伷"])
    bu("姚伷", y[0], after="首", book="三国志")
    head("姚伷", 字="子绪", 备注="字子绪，巴西阆中人；功曹书佐，广汉太守；诸葛亮北驻汉中，辟为掾，荐进文武之士，亮称之；参军，尚书仆射；延熙五年卒；与张嶷友善",
         生卒={"卒": life("242:延熙五年::42:延熙五年卒", "45", ["姚伷"], [])})
    add("王甫（蜀）", *spec("42:义彊名士，广汉郪人", "45", ["王甫"]), book="三国志")
    add("李邵", *spec("42:伟南名朝，永南兄", "45", ["李邵"]), book="三国志")
    add("张飞", *spec("42:齐为太守张飞功曹", "45", ["张飞"]), book=find_book("张飞"))
    add("诸葛亮", *spec("42:丞相亮北驻汉中~以属其望", "45", ["诸葛亮"]), book="三国志")
    add("蒋琬", *spec("42:大将军蒋琬出征汉中", "45", ["蒋琬"]), book="三国志")

if __name__ == "__main__":
    globals()[sys.argv[1]]()
