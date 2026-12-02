#!/usr/bin/env python3
"""裁定记录：docs/裁定.tsv（与人物文件分开存放，重新生成人物文件不会丢失）。

用法：
  caiding.py 确认 编号… [--说明 文字]      用户确认当前品评（记下确认时的品评，品评以后若改动会重新列入待裁定）
  caiding.py 改判 编号 品评 [--说明 文字]   用户改判：记入 docs/裁定.tsv 并改人物文件；重新生成人物文件时
                                            lizhuan.write_person 亦据此表改判（apply_ruling），不会被冲掉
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


def apply_ruling(meta, rec):
    """用户改判：品评改为记录所定，备注注明“改判”（原品评、依据保留在备注中）。已改过者不重复。"""
    if not rec or rec["处理"] != "改判" or meta.get("品评") == rec["品评"]:
        return meta
    old = meta.get("品评")
    note = f"改判：用户裁定（{rec['日期']}），原定{old}（{meta.get('品评依据类型', '')}）" + (f"；{rec['说明']}" if rec["说明"] else "")
    meta["品评"] = rec["品评"]
    meta["备注"] = (meta.get("备注") + "。" if meta.get("备注") else "") + note
    return meta


def classify(meta, rec):
    """→ 所属类别（"标记"/"推断"/"古今人表"/None），已确认或改判且品评相符 → None"""
    if rec and rec["处理"] in ("确认", "改判") and rec["品评"] == meta.get("品评"):
        return None
    if rec and rec["处理"] == "待裁定":
        return "标记"
    if meta.get("品评依据类型") == "行事推断":
        return "推断"
    if (meta.get("类传") or "").startswith("古今人表") and meta.get("品评") in ("圣人", "小人", "恶贼"):
        return "古今人表"
    return None


def set_file(path, rec):
    """把改判写进已有人物文件的头部（只改“品评”“备注”两行）"""
    txt = path.read_text(encoding="utf-8")
    _, head, rest = txt.split("---\n", 2)
    m = yaml.safe_load(head)
    old = dict(m)
    apply_ruling(m, rec)
    if m == old:
        return False
    lines = head.splitlines()
    for k in ("品评", "备注"):
        val = yaml.safe_dump({k: m[k]}, allow_unicode=True, width=10 ** 6).strip()
        idx = next((n for n, l in enumerate(lines) if l.startswith(k + ":")), None)
        if idx is None:
            lines.append(val)
        else:
            lines[idx] = val
    path.write_text("---\n" + "\n".join(lines) + "\n---\n" + rest, encoding="utf-8")
    return True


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
    elif a[0] == "改判":
        note = ""
        if "--说明" in a:
            i = a.index("--说明"); note = a[i + 1]; a = a[:i] + a[i + 2:]
        i, pp = a[1], a[2]
        assert pp in ("圣人", "君子", "普通", "小人", "恶贼"), pp
        if i not in ps:
            sys.exit(f"无此编号或未立传：{i}")
        path, m = ps[i]
        rows[i] = dict(编号=i, 姓名=m["姓名"], 处理="改判", 品评=pp, 说明=note, 日期=today)
        save(rows)
        set_file(path, rows[i])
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
