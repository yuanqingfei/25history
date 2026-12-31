"""合并重号：人物表中 old 编号行改为 new 编号、正名、已立传、文件，备注写“即X（原编号…并入）”；可选删除旧文件。"""
import csv
from corpus import ROOT


def file_of(pid):
    for f in (ROOT / "人物").glob("*/_*人物表.tsv"):
        for r in csv.DictReader(open(f, encoding="utf-8"), delimiter="\t"):
            if r["编号"] == pid and r.get("文件"):
                return r["文件"]


def merge(MERGE, delete=()):
    """MERGE: {旧编号: (新编号, 新正名, 附注)}"""
    files = {v[0]: file_of(v[0]) for v in MERGE.values()}
    for f in (ROOT / "人物").glob("*/_*人物表.tsv"):
        L = f.read_text(encoding="utf-8").splitlines(); ch = False
        for k, ln in enumerate(L):
            c = ln.split("\t")
            if len(c) >= 6 and c[0] in MERGE:
                nid, nm, extra = MERGE[c[0]]
                c[3] = f"即{nm}（原编号{c[0]}并入{('；' + extra) if extra else ''}）"
                c[0], c[1], c[4], c[5] = nid, nm, "已立传", files[nid]
                L[k] = "\t".join(c); ch = True
        if ch:
            f.write_text("\n".join(L) + "\n", encoding="utf-8")
    jiu = ROOT / "docs" / "旧编号.tsv"      # 登记旧编号，网站据此跳转；原先并入 old 的一并改指 new
    J = [ln.split("\t") for ln in jiu.read_text(encoding="utf-8").splitlines()]
    for r in J[1:]:
        if r[2] in MERGE:
            r[2] = MERGE[r[2]][0]
    J += [["人物", old, v[0], f"并入{v[1]}"] for old, v in MERGE.items() if old not in {r[1] for r in J}]
    jiu.write_text("\n".join("\t".join(r) for r in J) + "\n", encoding="utf-8")
    for d in delete:
        p = ROOT / d
        if p.exists():
            p.unlink()


def daibu_of(*names):
    p = ROOT / "docs" / "待补互见.tsv"
    return [ln.split("\t")[1] for ln in p.read_text(encoding="utf-8").splitlines()[1:] if ln.split("\t")[0] in names]


def set_built(pid, name, file):
    """把人物表中编号为 pid 的各行改为正名 name、已立传、文件 file。"""
    for f in (ROOT / "人物").glob("*/_*人物表.tsv"):
        L = f.read_text(encoding="utf-8").splitlines(); ch = False
        for k, ln in enumerate(L):
            c = ln.split("\t")
            if len(c) >= 6 and c[0] == pid:
                c[1], c[4], c[5] = name, "已立传", file
                L[k] = "\t".join(c); ch = True
        if ch:
            f.write_text("\n".join(L) + "\n", encoding="utf-8")
