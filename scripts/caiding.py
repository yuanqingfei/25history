#!/usr/bin/env python3
"""裁定记录：docs/裁定.tsv（与人物文件分开存放，重新生成人物文件不会丢失）。

用法：
  caiding.py 确认 编号… [--说明 文字]      用户确认当前品评（记下确认时的品评，品评以后若改动会重新列入待裁定）
  caiding.py 标记 编号 说明                 标为“待裁定”（史料互相冲突等，需用户拍板）
  caiding.py 撤销 编号…                     删除记录
  caiding.py 列表                           打印待裁定清单（与网站“待裁定”页同一规则）

网站页面 list/caiding.html 由 build_site.py 按以下规则生成：
  一、标记待裁定；二、行事推断；三、古今人表归属且品评为圣人/小人/恶贼；四、生卒存疑（附）；
  已确认且品评未变者不再列入一至三。
"""
import datetime, sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
TSV = ROOT / "docs" / "裁定.tsv"
HEAD = ["编号", "姓名", "处理", "品评", "说明", "日期"]


def load():
    rows = {}
    if TSV.exists():
        for ln in TSV.read_text(encoding="utf-8").splitlines()[1:]:
            if ln.strip() and not ln.startswith("#"):
                c = (ln.split("\t") + [""] * 6)[:6]
                rows[c[0]] = dict(zip(HEAD, c))
    return rows


def save(rows):
    out = ["\t".join(HEAD)] + ["\t".join(r[k] for k in HEAD) for _, r in sorted(rows.items())]
    TSV.write_text("\n".join(out) + "\n", encoding="utf-8")


def people():
    d = {}
    for p in sorted((ROOT / "人物").rglob("*.md")):
        if p.name.startswith("_"):
            continue
        m = yaml.safe_load(p.read_text(encoding="utf-8").split("---\n", 2)[1])
        d[m["id"]] = (p, m)
    return d


def classify(meta, rec):
    """→ 所属类别（"标记"/"推断"/"古今人表"/None），已确认且品评未变 → None"""
    if rec and rec["处理"] == "确认" and rec["品评"] == meta.get("品评"):
        return None
    if rec and rec["处理"] == "待裁定":
        return "标记"
    if meta.get("品评依据类型") == "行事推断":
        return "推断"
    if (meta.get("类传") or "").startswith("古今人表") and meta.get("品评") in ("圣人", "小人", "恶贼"):
        return "古今人表"
    return None


def main(a):
    rows, ps = load(), people()
    today = datetime.date.today().isoformat()
    if a[0] in ("确认", "标记"):
        note = ""
        if "--说明" in a:
            i = a.index("--说明"); note = a[i + 1]; a = a[:i] + a[i + 2:]
        ids = a[1:] if a[0] == "确认" else a[1:2]
        if a[0] == "标记":
            note = a[2]
        for i in ids:
            if i not in ps:
                sys.exit(f"无此编号或未立传：{i}")
            m = ps[i][1]
            rows[i] = dict(编号=i, 姓名=m["姓名"], 处理="确认" if a[0] == "确认" else "待裁定", 品评=m["品评"], 说明=note, 日期=today)
        save(rows)
    elif a[0] == "撤销":
        for i in a[1:]:
            rows.pop(i, None)
        save(rows)
    elif a[0] == "列表":
        for i, (p, m) in ps.items():
            c = classify(m, rows.get(i))
            if c:
                print(c, i, m["姓名"], m["品评"], m.get("品评依据类型"), sep="\t")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:] or ["列表"])
