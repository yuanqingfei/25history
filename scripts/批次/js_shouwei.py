"""晋书收尾（2026-12-28）：docs/晋书合并待决.txt 逐组核对后，合并确属一人者，改正误挂的互见。一次性脚本。"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[1]))
from refs import resolve
from bodyline import parse_line
from reanchor import HX_ITEM, item_loc
from louzi_ren import fp, gid, merge, rename, tsv
J = "晋书"


PAI = []


def drop_ref(b, name, loc, key=""):
    """从 name 的文件与 docs 各表中剔除误挂的引文（定位 loc，含文字 key），出现卷随之更正，并登记到 docs/互见排除.tsv。"""
    i = gid(b, name); p = fp(b, name); t = p.read_text("utf-8")
    def full(l):   # 引文或已缩略，展开成原文再比对
        m = HX_ITEM.match(l) if l.startswith("- ") else None
        r = item_loc(m) if m else parse_line(l)[0]
        return resolve(r)[0]
    hit = lambda l: l.startswith(("- ", "> ")) and re.search(re.escape(loc) + r"[｜\]]", l) and key in full(l)
    gone = [l for l in t.split("\n") if hit(l)]
    assert gone, (name, loc)
    print(name, *gone, sep="\n   ")
    t = re.sub(r"\n{3,}", "\n\n", "\n".join(l for l in t.split("\n") if not hit(l)))
    t = re.sub(r"\n## (互见|后世)\n+(?=\n## |\Z)", "\n", t).rstrip("\n") + "\n"
    book, juan, _ = loc.split("·")
    if f"{book}·{juan}·" not in t:
        t = re.sub(rf"^(  {book}: \[)(.*)\]", lambda m: m[1] + ", ".join(x for x in m[2].split(", ") if x != f"'{juan}'") + "]", t, count=1, flags=re.M)
        t = re.sub(rf"^  {book}: \[\]\n", "", t, flags=re.M)
    p.write_text(t, "utf-8")
    tsv(lambda l, q: None if q.name != "互见排除.tsv" and l.split("\t")[0] in (i, name) and loc + "｜" in l and key in l else l)
    PAI.append(f"{name}\t{loc}\t同名异人或泛引" + (f"（{key}）" if key else ""))


if __name__ == "__main__":
    # 同记桓玄挟安帝至江陵、王康产与太守王腾之奉帝一事
    merge(J, "王腾之（南郡太守）", "王腾之"); rename(J, "王腾之", "王腾之", 消歧="")
    # 同记永和三年与隗文反于蜀一事；卷83“势将邓定、隗文”亦此人，原误挂于惠帝时秦州流人邓定
    merge(J, "邓定（蜀人）", "邓定（成汉镇东将军）")
    # 石乔二子超、熙，卷4“超遣弟熙奉帝之邺”即此人
    merge(J, "石熙（石超弟）", "石熙（石乔子）")
    rename(J, "石熙（石乔子）", "石熙（石乔子）", 消歧="", 备注="石乔之子，石超之弟；奉惠帝之邺；与兄超俱从成都王颖，超死，走免；永嘉中为太傅越参军")
    drop_ref(J, "邓定（秦州流人）", "晋书·83·20", "邓定、隗文")
    # “王腾之”误中“王腾”
    drop_ref(J, "王腾（前秦）", "魏书·96·46", "王腾之")
    # 两字名误中三字名（检查法：引文中只见以其名开头的更长人名）
    for b, n, locs, key in [
        (J, "张重（巴獠）", ["8·18", "8·25", "8·28", "8·30", "8·75", "8·78", "8·81"], "张重华"),
        (J, "李广（李寿子）", ["122·6"], "李广利"),
        (J, "王彬", ["8·82", "77·90", "116·12"], "王彬之"),
        (J, "姚兴", ["118·44"], "姚兴都"),
        (J, "杨秋（武都太守）", ["86·65"], "杨秋胡"),
        (J, "苻飞", ["114·19"], "苻飞龙"),
    ]:
        for l in locs:
            drop_ref(b, n, f"晋书·{l}", key)
    drop_ref(J, "姚益", "晋书·119·11")          # 引文缩略，实为姚益男
    rename(J, "苻飞", "苻飞", 备注="苻生前将军，新兴王，“万人之敌”；距刘度；固谏强平")
    for n, l, key in [("田广", "史记·20·117", "田广明"), ("田广", "汉书·7·30", "田广明"),
                      ("赵武", "史记·15·84", "赵武公"), ("赵武", "史记·15·158", "赵武灵王"), ("赵武", "史记·80·2", "赵武灵王"),
                      ("赵武", "史记·110·5", "赵武灵王"), ("陈平", "史记·14·69-70", "陈平公"),
                      ("申公", "史记·31·6", "申公巫臣"), ("申公", "史记·39·103", "申公巫")]:
        drop_ref("史记", n, l, key if n != "陈平" else "")
    P = Path(__file__).resolve().parents[2] / "docs/互见排除.tsv"
    P.write_text(P.read_text("utf-8").rstrip("\n") + "\n" + "\n".join(PAI) + "\n", "utf-8")
    p = fp(J, "邓定（成汉镇东将军）"); t = p.read_text("utf-8").rstrip("\n")
    if "晋书·83·20" not in t:
        p.write_text(t + "\n\n## 互见\n\n- 晋书·83·20｜李势既降，势将邓定、隗文以其属反，众各万余。\n", "utf-8")
    rename(J, "邓定（成汉镇东将军）", "邓定（成汉镇东将军）", 出现卷="\n  晋书: ['98', '8', '58', '83']")
