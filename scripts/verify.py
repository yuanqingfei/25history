"""校验 人物/ 与 家族/ 下的全部文件。规则见 docs/编写规范.md。
- 正文只允许标题行、空行和“> 定位符”行；每个定位符必须能在底本中展开。
- YAML 头中的 品评依据、互见、家族成员依据 等列表里的定位符同样必须能展开。
- 枚举字段取值合法；类传归属 与 品评 的对应关系见 scripts/leizhuan.tsv。
用法: python3 scripts/verify.py [文件或目录 ...]
"""
import re, sys
from functools import lru_cache
from pathlib import Path
import yaml
sys.path.insert(0, str(Path(__file__).parent))
from corpus import ROOT
from refs import resolve, RefError, REF
from bodyline import parse_line, format_line, citation_map, is_shared
from infobox import _Loader
CM = citation_map()

REQUIRED = ["id", "姓名", "身份", "品评", "品评依据类型", "出现卷", "校对状态"]
身份 = {"帝王", "国王", "后妃", "宗室", "臣属", "将领", "士民", "妇女", "四夷", "方外", "其他"}
品评 = {"圣人", "君子", "普通", "小人", "恶贼", "未评"}
依据类型 = ["类传归属", "史臣论赞", "史家叙评", "书中人物评语", "行事推断", "无"]
LEIZHUAN = {}
for ln in (ROOT / "scripts" / "leizhuan.tsv").read_text(encoding="utf-8").splitlines():
    if ln and not ln.startswith("#"):
        k, v = ln.split("\t")[:2]
        LEIZHUAN[k] = v


KNOWN_IDS = {}
for t in (ROOT / "人物").rglob("_*人物表.tsv"):
    for ln in t.read_text(encoding="utf-8").splitlines()[1:]:
        if ln.startswith("#") or "\t" not in ln:
            continue
        c = ln.split("\t")
        KNOWN_IDS[c[0]] = c[1]


def refs_in(obj):
    """递归取出 YAML 中所有像定位符的字符串。"""
    if isinstance(obj, str):
        if REF.match(obj.strip()):
            yield obj
    elif isinstance(obj, list):
        for x in obj:
            yield from refs_in(x)
    elif isinstance(obj, dict):
        for x in obj.values():
            yield from refs_in(x)


def check(ref, where, errs):
    try:
        resolve(ref)
    except RefError as e:
        errs.append(f"{where}: {e}")


def check_body_line(path, s, where, errs):
    """引文行必须是规范写法（独用段落写原文，共享段落写定位符），且链接正确。"""
    loc, url, form = parse_line(s)
    check(loc, where, errs)
    try:
        expect = format_line(path, loc, CM)
    except RefError:
        return
    if s.strip() != expect:
        kind = "共享引文应写定位符" if is_shared(loc, CM, path) else "独用引文应直接写原文"
        errs.append(f"{where}: 写法不规范（{kind}；运行 scripts/reanchor.py 自动修正）")
    elif not (path.resolve().parent / url.split("#")[0]).exists():
        errs.append(f"{where}: 链接目标不存在（运行 scripts/build_yuanwen.py 生成 原文/）")


def check_huxian_line(path, s, where, errs, name="互见"):
    from reanchor import HX_ITEM, section_line, item_loc
    m = HX_ITEM.match(s)
    if not m:
        errs.append(f"{where}: {name}只能是“- 引文”列表项"); return
    loc = item_loc(m)
    check(loc, where, errs)
    try:
        expect = section_line(path, name, loc)
        if s != expect:
            errs.append(f"{where}: 写法不规范（运行 scripts/reanchor.py 自动修正）")
        elif not (path.resolve().parent / expect.split("](")[-1].split("#")[0]).exists():
            errs.append(f"{where}: 链接目标不存在（运行 scripts/build_yuanwen.py 生成 原文/）")
    except RefError:
        pass


def verify_person(path, meta, body, errs):
    for k in REQUIRED:
        if k not in meta:
            errs.append(f"{path}: 缺少字段 {k}")
    if meta.get("身份") not in 身份:
        errs.append(f"{path}: 身份取值不合法 {meta.get('身份')}")
    if meta.get("品评") not in 品评:
        errs.append(f"{path}: 品评取值不合法 {meta.get('品评')}")
    t = meta.get("品评依据类型")
    if t not in 依据类型:
        errs.append(f"{path}: 品评依据类型不合法 {t}")
    for k in ("生", "卒"):
        d = (meta.get("生卒") or {}).get(k) or {}
        m = re.search(r"前(\d+)年", str(d.get("公元", "")))
        if m and int(m[1]) > 841:
            errs.append(f"{path}: {k}年早于共和元年（前841年），按规定应留空，在附记中注明“共和以前，年代不可确考”")
    def _yr(d):
        m = re.search(r"(前)?(\d+)年", str((d or {}).get("公元", "")))
        return (-int(m[2]) if m[1] else int(m[2])) if m else None
    _s, _z = _yr((meta.get("生卒") or {}).get("生")), _yr((meta.get("生卒") or {}).get("卒"))
    if _s is not None and _z is not None and not (0 <= _z - _s - (1 if _s < 0 < _z else 0) <= 110):
        errs.append(f"{path}: 生年 {_s} 与卒年 {_z} 不合（卒早于生或寿逾百一十；公元后年份须写作“5年”而非“前5年”）")
    if meta.get("品评") == "圣人" and t in ("行事推断", "无"):
        errs.append(f"{path}: 品评为“圣人”必须有史书明文依据，依据类型不能是“{t}”")
    if t == "无" and meta.get("品评") not in ("普通", "未评"):
        errs.append(f"{path}: 依据类型为“无”时品评只能是普通或未评")
    from reanchor import split_section
    if t != "无" and not split_section(body, "品评依据")[1]:
        errs.append(f"{path}: 缺少品评依据（正文末尾“## 品评依据”一节）")
    lz = meta.get("类传")
    if lz:
        if lz not in LEIZHUAN:
            errs.append(f"{path}: 类传 {lz} 不在 scripts/leizhuan.tsv 中")
        elif t != "类传归属":
            errs.append(f"{path}: 有类传时品评依据类型应为“类传归属”")
        elif meta.get("品评") != LEIZHUAN[lz] and "改判" not in (meta.get("备注") or ""):
            errs.append(f"{path}: 类传 {lz} 默认品评为 {LEIZHUAN[lz]}，若改判须在备注中写“改判”及理由")
    if t == "行事推断" and not meta.get("推断理由"):
        errs.append(f"{path}: 品评依据类型为“行事推断”时必须填写“推断理由”")
    n = 0
    in_hx = False
    for no, line in enumerate(body.splitlines(), 1):
        s = line.strip()
        if s.startswith("#"):
            in_hx = next((n for n in ("互见", "品评依据") if s.startswith(f"## {n}")), False)
            continue
        if not s:
            continue
        if in_hx:
            check_huxian_line(path, s, f"{path} {in_hx}第{no}行", errs, in_hx)
            continue
        if not s.startswith(">"):
            errs.append(f"{path} 正文第{no}行: 不是引文行（正文只能放原文）")
            continue
        n += 1
        check_body_line(path, s, f"{path} 正文第{no}行", errs)
    if n == 0:
        errs.append(f"{path}: 正文没有引文")


@lru_cache(maxsize=None)
def _shared_tables():
    """各文件共用的对照表，整次校验只建一次（校验不改文件，无须逐个文件重读全部人物、家族）：
    {编号: [(家族文件, meta)]}、{编号: 人物文件}、{编号: 姓名}"""
    from infobox import families, person_files, roster
    by_id = {}
    for fp, fm in families():
        for i in dict.fromkeys(m.get("id") for m in fm.get("成员") or []):
            by_id.setdefault(i, []).append((fp, fm))
    return by_id, person_files(), roster()


def verify_file(path):
    errs = []
    raw = path.read_text(encoding="utf-8")
    if not raw.startswith("---\n"):
        return [f"{path}: 缺少 YAML 头"]
    _, head, body = raw.split("---\n", 2)
    meta = yaml.load(head, Loader=_Loader)
    for r in refs_in(meta):
        check(r, f"{path} YAML", errs)
    from infobox import BLOCK, info_block, family_block
    fams_of, pf, names = _shared_tables()
    blk = BLOCK.search(body)
    expect = info_block(path, meta, fams_of.get(meta.get("id"), [])) if "人物" in path.parts else family_block(path, meta, pf, names)
    if not blk or blk.group(0).rstrip("\n") != expect.rstrip("\n"):
        errs.append(f"{path}: 自动生成区块（信息栏/世系图）缺失或过期，运行 scripts/reanchor.py")
    body = BLOCK.sub("", body)
    if "人物" in path.parts:
        verify_person(path, meta, body, errs)
        import build_site as _bs
        if not _bs.period(meta.get("时代") or ""):
            errs.append(f"{path}: 时代“{meta.get('时代')}”归不进固定的时期表（build_site.PERIODS），请改写或在 PERIOD_ALIAS 登记")
    if "家族" in path.parts:
        import build_site as _bs
        if _bs.fam_era(meta.get("时代") or "")[0] != "先秦" and path.stem not in _bs.FAM_CAT:
            errs.append(f"{path}: 秦汉以后的家族须在 docs/家族分类.tsv 登记类别（{'、'.join(_bs.FAM_CAT_ORDER)}）")
        if path.stem in _bs.FAM_CAT and (_bs.FAM_CAT[path.stem] not in _bs.FAM_CAT_ORDER or _bs.FAM_SHIQI.get(path.stem) not in [g for g, _ in _bs.FAM_ERAS if g != "其他"]):
            errs.append(f"{path}: docs/家族分类.tsv 的类别或时期不在固定表中（时期：{'、'.join(g for g, _ in _bs.FAM_ERAS if g != '其他')}）")
        for mem in meta.get("成员") or []:
            if mem.get("id") not in KNOWN_IDS:
                errs.append(f"{path}: 成员 {mem.get('姓名')} 的编号 {mem.get('id')} 不在任何人物表中")
            elif KNOWN_IDS[mem["id"]] != mem.get("姓名"):
                errs.append(f"{path}: 编号 {mem['id']} 在人物表中是 {KNOWN_IDS[mem['id']]}，不是 {mem.get('姓名')}")
    for no, line in enumerate(body.splitlines(), 1):
        s = line.strip()
        if "家族" in path.parts and s and not s.startswith(("#", ">", "<!--", "- ")):
            errs.append(f"{path} 正文第{no}行: 不是定位符行")
        elif "家族" in path.parts and s.startswith(">"):
            check_body_line(path, s, f"{path} 正文第{no}行", errs)
    return errs


def duijiao_flags():
    """{(书, 卷, 段): [对校差异]}，来自 docs/对校/<书>.md 明细"""
    out = {}
    for f in (ROOT / "docs" / "对校").glob("*.md"):
        if f.stem == "README":
            continue
        for ln in f.read_text(encoding="utf-8").splitlines():
            c = [x.strip() for x in ln.split("|")]
            if len(c) >= 6 and c[3] in ("主缺", "主多") and c[2].isdigit():
                out.setdefault((f.stem, c[1], int(c[2])), []).append(f"{c[3]}：{c[4][:30]}")
    return out


def duijiao_warnings(files):
    flags = duijiao_flags()
    warns = []
    for f in files:
        body = f.read_text(encoding="utf-8").split("---\n", 2)[2]
        for line in body.splitlines():
            r = parse_line(line)
            if not r:
                continue
            try:
                _, m = resolve(r[0])
            except RefError:
                continue
            pn = m["para"]
            lo, hi = pn if isinstance(pn, tuple) else (pn, pn)
            for k in range(lo, hi + 1):
                for x in flags.get((m["name"], m["juan"], k), []):
                    warns.append(f"{f.name}: 引文 {m['name']}·{m['juan']}·{k} 所在段对校有差异（{x}），请核对 docs/对校/{m['name']}.md")
    return warns


def main(args):
    targets = [Path(a) for a in args] or [ROOT / "人物", ROOT / "家族"]
    files = []
    for t in targets:
        if t.is_dir():
            files += sorted(p for p in t.rglob("*.md") if not p.name.startswith(("_", "README")))
        elif t.exists():
            files.append(t)
    errs = [e for f in files for e in verify_file(f)]
    warns = duijiao_warnings(files)
    for w in warns:
        print("警告 " + w)
    import re as _re
    paras = {m.group(1) for w in warns if (m := _re.search(r"引文 (\S+?) 所在段", w))}
    print("\n".join(errs + [f"校验 {len(files)} 个文件，错误 {len(errs)} 处，对校警告 {len(warns)} 条（涉及原文 {len(paras)} 段）"]))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
