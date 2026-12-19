"""汉书卷20《古今人表》。只处理人物表中已核实的旧传，保留正文和后世。"""
import csv
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gujin_rating import ROOT, ROSTER, apply
from lizhuan import ORDER, _D
from reanchor import split_section, section_line
from infobox import families, info_block, insert_block


def update(row, fams):
    path = ROOT / row["文件"]
    original = path.read_text(encoding="utf-8")
    _, head, body = original.split("---\n", 2)
    meta = yaml.safe_load(head)
    # 旧表的正名可与文件名不同，如西伯昌的文件为文王（周）。
    if meta["id"] != row["编号"]:
        raise ValueError(path)
    body, evidence = split_section(body, "品评依据")
    body, refs = split_section(body, "互见")
    before = meta["品评"]
    evidence, refs = apply(meta, evidence, refs)
    volumes = meta["出现卷"].setdefault("汉书", [])
    if "20" not in volumes:
        volumes.append("20")
    body = insert_block(body, info_block(path, meta, fams))
    head = {k: meta[k] for k in ORDER if k in meta} | meta
    data = yaml.dump(head, Dumper=_D, allow_unicode=True, sort_keys=False, width=1000)
    text = "---\n" + data + "---\n" + body.rstrip() + "\n"
    for name, locs in [("品评依据", evidence), ("互见", refs)]:
        if locs:
            text += f"\n## {name}\n\n" + "\n".join(section_line(path, name, l) for l in locs) + "\n"
    if text != original:
        path.write_text(text, encoding="utf-8")
    return before != meta["品评"]


if __name__ == "__main__":
    with ROSTER.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    fams = families()
    print("核对", len(rows), "人，更新品评", sum(update(r, fams) for r in rows), "人")
