#!/usr/bin/env python3
"""众评（读者投票）：
- 开放投票的人物：品评依据类型为“行事推断”或“无”，且品评不是“圣人”（史有明文者锁定）。
- docs/众评.tsv 由 .github/workflows/vote-sync.yml 每日从投票服务回写：编号、君子、普通、小人、恶贼、合计、定评。
- 定评门槛：合计至少 MIN_VOTES 票，且最多的一项过半；达到即直接生效（网站以定评为品评，史评并列显示）。
用法：zhongping.py 回写 <export.json>    把投票服务 /export 的结果写成 docs/众评.tsv
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TSV = ROOT / "docs" / "众评.tsv"
API_FILE = ROOT / "docs" / "投票接口.txt"
CHOICES = ["君子", "普通", "小人", "恶贼"]
MIN_VOTES = 20
HEAD = ["编号"] + CHOICES + ["合计", "定评"]


def is_open(meta):
    return meta.get("品评依据类型") in ("行事推断", "无") and meta.get("品评") not in ("圣人",)


def decide(counts):
    total = sum(counts.get(k, 0) for k in CHOICES)
    if total < MIN_VOTES:
        return ""
    top = max(CHOICES, key=lambda k: counts.get(k, 0))
    return top if counts.get(top, 0) * 2 > total else ""


def load():
    out = {}
    if TSV.exists():
        for ln in TSV.read_text(encoding="utf-8").splitlines()[1:]:
            c = ln.split("\t")
            if len(c) >= 7:
                out[c[0]] = {"counts": {k: int(v) for k, v in zip(CHOICES, c[1:5])}, "total": int(c[5]), "定评": c[6]}
    return out


def api_url():
    return API_FILE.read_text(encoding="utf-8").strip() if API_FILE.exists() else ""


def apply(people):
    """people: {pid: (path, meta, parts)}；对开放且已有定评者，以定评为品评，原品评记为史评。"""
    zp = load()
    for pid, (_, meta, _) in people.items():
        meta["_开放投票"] = is_open(meta)
        rec = zp.get(pid)
        if rec:
            meta["_众评"] = rec
        if meta["_开放投票"] and rec and rec["定评"]:
            meta["史评"], meta["史评依据类型"] = meta.get("品评"), meta.get("品评依据类型")
            meta["品评"], meta["品评依据类型"] = rec["定评"], "众评"


def writeback(export_path):
    data = json.loads(Path(export_path).read_text(encoding="utf-8"))
    rows = ["\t".join(HEAD)]
    for pid in sorted(data):
        c = {k: int(data[pid].get(k, 0)) for k in CHOICES}
        t = sum(c.values())
        if t:
            rows.append("\t".join([pid] + [str(c[k]) for k in CHOICES] + [str(t), decide(c)]))
    TSV.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"众评：{len(rows) - 1} 人有票，定评 {sum(1 for r in rows[1:] if r.split(chr(9))[-1])} 人")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "回写":
        writeback(sys.argv[2])
    else:
        print(__doc__)
