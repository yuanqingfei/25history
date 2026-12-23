#!/usr/bin/env python3
"""统一补评记录：docs/品评.tsv（与人物文件分开存放，重跑批次不会丢失）。

每行：编号、姓名、品评、品评依据类型、类传、推断理由、依据（定位符，多条以“ ‖ ”分隔）。
只对“未评”者生效；古今人表换算与用户裁定优先（write_person 中先古今人表、再本表、最后裁定）。

用法：
  pingping.py 应用 [编号…]     把表中记录写进现有人物文件（只改未评者），之后跑 reanchor.py 展开依据
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TSV = ROOT / "docs" / "品评.tsv"
HEAD = ["编号", "姓名", "品评", "品评依据类型", "类传", "推断理由", "依据"]
SEP = " ‖ "
LEVELS = {"圣人", "君子", "普通", "小人", "恶贼"}
TYPES = {"类传归属", "史臣论赞", "史家叙评", "书中人物评语", "行事推断", "无"}


def load():
    rows = {}
    if TSV.exists():
        for ln in TSV.read_text(encoding="utf-8").splitlines()[1:]:
            if ln.strip() and not ln.startswith("#"):
                c = (ln.split("\t") + [""] * 7)[:7]
                r = dict(zip(HEAD, c))
                if r["品评"] not in LEVELS or r["品评依据类型"] not in TYPES:
                    raise ValueError(f"品评.tsv 不合法：{ln}")
                if r["品评依据类型"] == "行事推断" and not r["推断理由"]:
                    raise ValueError(f"行事推断缺推断理由：{ln}")
                if r["品评依据类型"] != "无" and not r["依据"]:
                    raise ValueError(f"缺依据：{ln}")
                rows[c[0]] = r
    return rows


def save(rows):
    out = ["\t".join(HEAD)] + ["\t".join(r[k] for k in HEAD) for _, r in sorted(rows.items())]
    TSV.write_text("\n".join(out) + "\n", encoding="utf-8")


def apply(meta, pingping, rec=None):
    """write_person 用：未评者按记录改写 meta，返回新的品评依据列表"""
    rec = rec if rec is not None else load().get(meta.get("id"))
    if not rec or meta.get("品评", "未评") != "未评":
        return pingping
    meta["品评"] = rec["品评"]
    meta["品评依据类型"] = rec["品评依据类型"]
    if rec["类传"]:
        meta["类传"] = rec["类传"]
    if rec["推断理由"]:
        meta["推断理由"] = rec["推断理由"]
    return list(pingping) + [x for x in rec["依据"].split(SEP) if x]


def head_lines(rec):
    out = []
    if rec["类传"]:
        out.append(f"类传: {rec['类传']}")
    out += [f"品评: {rec['品评']}", f"品评依据类型: {rec['品评依据类型']}"]
    if rec["推断理由"]:
        out.append(f"推断理由: {rec['推断理由']}")
    return "\n".join(out) + "\n"


def apply_file(path, rec):
    txt = path.read_text(encoding="utf-8")
    old = "品评: 未评\n品评依据类型: 无\n"
    if old not in txt.split("---\n", 2)[1]:
        return False
    a, head, body = txt.split("---\n", 2)
    head = head.replace(old, head_lines(rec), 1)
    locs = [x for x in rec["依据"].split(SEP) if x]
    if locs:
        sec = "## 品评依据\n\n" + "\n".join(f"- {x}" for x in locs) + "\n"
        if "\n## 互见\n" in body:
            body = body.replace("\n## 互见\n", "\n" + sec + "\n## 互见\n", 1)
        else:
            body = body.rstrip("\n") + "\n\n" + sec
    path.write_text(a + "---\n" + head + "---\n" + body, encoding="utf-8")
    return True


def main(argv):
    if not argv or argv[0] != "应用":
        print(__doc__)
        return
    import yaml
    rows = load()
    want = set(argv[1:]) or set(rows)
    n = 0
    for p in sorted((ROOT / "人物").rglob("*.md")):
        if p.name.startswith("_"):
            continue
        txt = p.read_text(encoding="utf-8")
        pid = yaml.safe_load(txt.split("---\n", 2)[1])["id"]
        if pid in want and pid in rows and apply_file(p, rows[pid]):
            n += 1
    print(f"写入 {n} 人")


if __name__ == "__main__":
    main(sys.argv[1:])
