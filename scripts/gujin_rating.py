"""按卷20人物表核定的对应关系换算品评。段号与原称共同定位，禁止按姓名猜配。"""
import csv
from functools import lru_cache
from pathlib import Path

from gujin import GRADES, table

ROOT = Path(__file__).resolve().parents[1]
ROSTER = ROOT / "人物/汉书/_古今人表人物表.tsv"


@lru_cache(None)
def records():
    grades = {(p, c): g for c, g, p in table()}
    out = {}
    used = set()
    with ROSTER.open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            pid = row["编号"]
            if pid in out:
                raise ValueError(f"重复编号 {pid}")
            entries = []
            for cell, note in zip(row["本卷称谓"].split("、"), row["备注"].split("、"), strict=True):
                pn = int(note[1:].split("段")[0])
                grade = grades[pn, cell]
                collective = (pn, cell) == (444, "齐大史三人") and row["正名"] in {
                    "齐太史", "齐太史之弟", "齐太史少弟"}
                if ((pn, cell) in used and not collective) or note != f"第{pn}段{grade}":
                    raise ValueError(f"请核对 {pid} {cell} {note}")
                used.add((pn, cell))
                entries.append((grade, pn, cell))
            out[pid] = sorted(entries, key=lambda r: GRADES.index(r[0]))
    return out


@lru_cache(None)
def ratings():
    lines = (ROOT / "scripts/leizhuan.tsv").read_text(encoding="utf-8").splitlines()
    return {l.split("\t")[0]: l.split("\t")[1] for l in lines if l and not l.startswith("#")}


def apply(meta, evidence, refs):
    entries = records().get(meta.get("id"))
    if not entries:
        return evidence, refs
    grade = entries[0][0]
    locs = [f"汉书·20·{p}｜{c}" for g, p, c in entries]
    evidence = list(evidence)
    refs = [r for r in refs if r not in locs]
    category = meta.get("类传") or ""
    # 旧传中的明确取舍、用户改判及本书类传优先。保留其余证据。
    if (meta["品评"] == "未评" and not category) or category.startswith("古今人表"):
        category = "古今人表" + grade
        meta["类传"] = category
        if "改判" not in (meta.get("备注") or ""):
            meta["品评"] = ratings()[category]
        meta["品评依据类型"] = "类传归属"
        meta.pop("推断理由", None)
        evidence = [locs[0]] + [l for l in evidence if l not in locs]
    if any(g != grade for g, p, c in entries[1:]):
        variants = "、".join(f"第{p}段“{c}”列{g}" for g, p, c in entries)
        note = f"《汉书·古今人表》{variants}，取较高的{grade}。"
        old = meta.get("异文") or ""
        if note not in old:
            meta["异文"] = (old.rstrip("。") + "。" if old else "") + note
    return evidence, refs + [l for l in locs if l not in evidence]
