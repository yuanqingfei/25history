#!/usr/bin/env python3
"""导出机器可读的数据接口（静态 JSON），供 AI 与程序直接读取。

由 build_site.py 在生成网站时调用，输出到 _site/api/：
  api/index.json              说明：版本、授权、各接口、计数、字段含义
  api/people.json             人物索引（与 list/people.json 同，列名见 cols）
  api/p/<编号>.json            人物：元数据、正文（分节标题与原文引文）、后世、品评依据、互见、全史扫描、家族
  api/y/<书>/<卷>.json         原文：本站收录的各卷原文分段（段号从 1 起，与定位符一致）
  api/f/<家族>.json            家族：成员、世代、关系
  llms.txt                     写给 AI 的用法说明（放在网站根目录）
引文统一为 {"text": 原文, "cite": "史记·6·81", "url": 网站原文链接}，分节标题为 {"h": 标题}。
"""
import datetime
import json
import shutil

SITE_URL = "https://yuanqingfei.github.io/25history/"
LICENSE = ("原文底本：TLS（Thesaurus Linguae Sericae）中华书局点校本数字化文本、维基文库，均为 CC BY-SA 4.0；"
           "本数据（人物分类、定位、编排）亦以 CC BY-SA 4.0 发布（项目代码另用 MIT），转用请注明出处“二十五史人物传 https://github.com/yuanqingfei/25history”。")
GUIDE = {
    "品评": "本项目对人物的五等分类：圣人、君子、普通、小人、恶贼（“未评”表示暂未品评，留待补评）。依次取 类传归属（含汉书古今人表九等）→ 史臣论赞 → 史家叙评 → 书中人物评语 → 行事推断；"
          "“品评依据类型”说明取自哪一层，“行事推断”为本项目推断，非史书原评。",
    "定位符": "“书·卷·段”，段号指本站底本分段（从 1 起），如“史记·6·81”= 史记卷6第81段；“6·81-82”为跨段。",
    "正文": "只收史书原文，按时间先后编排；同一事件多处记载者，正文取最详一处，其余入“互见”。",
    "生卒": "公元年据各史年表推算，“？”表示存疑；共和元年（前841年）以前不推公元。",
    "时代": "人物所处时代的大致称谓，用于筛选。",
}


def _q(q, depth_url):
    if "h" in q:
        return {"h": q["h"]}
    ps = f"{q['lo']}-{q['hi']}" if q["hi"] > q["lo"] else f"{q['lo']}"
    return {"text": q["text"], "cite": f"{q['book']}·{q['juan']}·{ps}", "url": depth_url(q)}


def build(out, people, fams, juans, people_index, caiding, yurl, juan_title, juan_file, juan_paras_of):
    api = out / "api"
    if api.exists():
        shutil.rmtree(api)
    (api / "p").mkdir(parents=True)
    (api / "f").mkdir()
    url = lambda q: SITE_URL + yurl(q, 0)
    fam_of = {}
    for fp, m, _ in fams:
        for x in m.get("成员") or []:
            fam_of.setdefault(x["id"], []).append(fp.stem)

    def dump(path, obj):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    for pid, (path, meta, parts) in people.items():
        raw = path.read_text(encoding="utf-8")
        scan = raw.split("## 全史扫描", 1)[1].split("\n## ", 1)[0].strip() if "## 全史扫描" in raw else ""
        rec = caiding.get(pid)
        dump(api / "p" / f"{pid}.json", {
            "id": pid, "url": f"{SITE_URL}p/{pid}.html",
            "meta": {k: v for k, v in meta.items() if not k.startswith("_")},
            "众评": {"开放": bool(meta.get("_开放投票")), **({k: meta["_众评"][k] for k in ("counts", "total", "定评")} if meta.get("_众评") else {})},
            "正文": [_q(q, url) for q in parts.get("main", [])],
            "后世": [_q(q, url) for q in parts.get("后世", [])],
            "品评依据": [_q(q, url) for q in parts.get("品评依据", [])],
            "互见": [_q(q, url) for q in parts.get("互见", [])],
            "全史扫描": meta.get("全史扫描") or scan,
            "家族": fam_of.get(pid, []),
            "裁定": ({"处理": rec["处理"], "说明": rec["说明"], "日期": rec["日期"]} if rec and rec["品评"] == meta.get("品评") else None),
        })
    for fp, m, _ in fams:
        dump(api / "f" / f"{fp.stem}.json", {"name": fp.stem, "url": f"{SITE_URL}f/{fp.stem}.html", "meta": m})
    n_y = 0
    for book, juan in sorted(juans):
        paras = juan_paras_of(book, juan)
        if paras is None:
            continue
        dump(api / "y" / book / f"{juan_file(juan)}.json", {"book": book, "juan": juan, "title": juan_title(book, juan),
                                                            "url": f"{SITE_URL}y/{book}/{juan_file(juan)}.html", "paras": paras})
        n_y += 1
    dump(api / "people.json", people_index)
    dump(api / "index.json", {
        "name": "二十五史人物传", "site": SITE_URL, "repo": "https://github.com/yuanqingfei/25history",
        "generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "license": LICENSE, "guide": GUIDE,
        "counts": {"人物": len(people), "家族": len(fams), "原文卷": n_y, "人物表（含未立传）": len(people_index["rows"])},
        "endpoints": {"人物索引": "api/people.json", "人物": "api/p/{编号}.json", "原文": "api/y/{书}/{卷三位数}.json（如 api/y/史记/006.json）",
                      "家族": "api/f/{家族名}.json", "已合并或改号者": "旧编号、旧家族名的 json 只有 moved_to 与 url，指明新去处", "家族列表": [fp.stem for fp, _, _ in fams],
                      "已收原文卷": sorted(f"{b}·{j}" for b, j in juans)},
    })
    (out / "llms.txt").write_text(LLMS.format(site=SITE_URL, n=len(people), nf=len(fams), ny=n_y,
                                              nb=len({b for b, _ in juans}), pb="、".join(sorted({v[0].parent.name for v in people.values()})), lic=LICENSE), encoding="utf-8")
    return n_y


LLMS = """# 二十五史人物传

> 为二十五史中的每个人物立传。正文只收史书原文，按时间编排，每段引文都附定位符（书·卷·段），可逐字核对。适合需要“原文出处”的查询；一般生平概述请查百科。

站点：{site}
仓库：https://github.com/yuanqingfei/25history
已立传人物 {n} 人（目前来自{pb}，其余诸史陆续进行），家族 {nf} 个；收录原文 {ny} 卷，涉及 {nb} 部史书（他书的互见、后世记载）。全部为简体中文。

## 怎样取数据（静态 JSON，直接 GET，无需密钥）

1. 找人：GET {site}api/people.json
   返回 {{"cols": [...], "rows": [[...], ...]}}；按 cols 对应列名。用“名”“别称”匹配人名，得“id”（编号，如 SJ006-070）。
   同名者正名带括注区分（如“刘武（梁孝王）”“刘武（孝惠子）”），请结合“时代”“备注”判断是谁。
2. 取传：GET {site}api/p/{{编号}}.json
   meta：别称、身份、生卒、时代、备注、消歧、异文等；
   正文：[{{"text": 原文, "cite": "史记·6·81", "url": 网页}}]，{{"h": 标题}} 为分节小标题；
   互见：他卷他书对同一事的记载；后世：后世史书的评论与追述；家族：所属家族名。
3. 取原文：GET {site}api/y/{{书}}/{{卷三位数}}.json（如 api/y/史记/006.json、api/y/汉书/015上.json）
   paras 为该卷分段，第 1 段即 paras[0]，与定位符段号一致。
4. 家族：GET {site}api/f/{{家族名}}.json（家族名列表见 api/index.json 的 endpoints.家族列表）。
5. 总说明：GET {site}api/index.json（字段含义、计数、已收原文卷）。

## 定位符

“书·卷·段”，如“史记·6·81”= 史记卷6第81段；“汉书·15上·3-4”为跨段。段号是本站底本（TLS 中华书局点校本数字化文本、维基文库）的分段，不是中华书局纸本页码。

## 使用约定

- 引用原文时请附定位符，并说明出自“二十五史人物传”。
- 生卒的公元年为据年表推算，“？”表示存疑；共和元年（前841年）以前不推公元。
- “品评”（圣人/君子/普通/小人/恶贼/未评）是本项目的分类，不是史书原话；“品评依据类型”说明来源，“行事推断”为本项目推断。
- 授权：{lic}
"""
