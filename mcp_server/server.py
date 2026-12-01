#!/usr/bin/env python3
"""二十五史人物传 MCP 服务器（只读）。

数据来自网站导出的静态 JSON 接口（api/），默认读线上网站；设环境变量 ERSHIWU_API 可改为本地目录或其他网址：
  ERSHIWU_API=/path/to/25history/_site/api  python3 server.py

运行：
  python3 server.py                 # stdio（供 Claude Desktop 等本地客户端）
  python3 server.py --http 8000     # Streamable HTTP（远程部署用）
需要：pip install mcp   （兼容 mcp 1.x 与 2.x）
"""
import functools
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

try:                                    # mcp 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:                     # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server

API = os.environ.get("ERSHIWU_API", "https://yuanqingfei.github.io/25history/api/")

INSTRUCTIONS = """二十五史人物传：为二十四史及清史稿中的人物立传，正文只收史书原文，每段原文附定位符“书·卷·段”（如“史记·6·81”）。
使用要求：
1. 回答史事时以本服务返回的原文为据，引用原文须照录并注明定位符；不要把转述写成引文，也不要编造出处。
2. “品评”是本项目对人物的五等分类（圣人、君子、普通、小人、恶贼），依据类型见“品评依据类型”；“行事推断”为本项目的推断，转述时应说明。
3. 同一事件史书记载不一时，正文取最详一处，其余在“互见”，异说在 meta.异文；回答时如有异说应一并说明。
4. 本库按卷陆续立传，查不到的人物可能尚未立传（search_people 设 include_unbuilt=true 可看人物表），不代表史书无载。
5. 数据以 CC BY-SA 4.0 发布，展示时注明出处“二十五史人物传”。"""

mcp = _Server(name="二十五史人物传", instructions=INSTRUCTIONS)


# ───────────── 数据读取 ─────────────
@functools.lru_cache(maxsize=2048)
def _get(rel):
    if API.startswith(("http://", "https://")):
        u = API.rstrip("/") + "/" + urllib.parse.quote(rel)
        try:
            with urllib.request.urlopen(u, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            raise
    p = Path(API) / rel
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _index():
    d = _get("people.json")
    cols = {c: i for i, c in enumerate(d["cols"])}
    return d, cols


def _t2s():
    try:
        import opencc
        return opencc.OpenCC("t2s").convert
    except Exception:
        return lambda s: s


T2S = _t2s()


def _row(r, c):
    sz = f"{r[c['生']] or '？'}—{r[c['卒']] or '？'}" if (r[c["生"]] or r[c["卒"]]) else ""
    out = {"id": r[c["id"]], "名": r[c["名"]], "别称": r[c["别称"]], "时代": r[c["时代"]], "身份": r[c["身份"]], "品评": r[c["品评"]],
           "品评依据类型": r[c["依据"]], "首见": f"{r[c['书']]}·卷{r[c['卷']]}", "生卒": sz, "已立传": bool(r[c["立传"]])}
    if not r[c["立传"]] and r[c["备注"]]:
        out["备注"] = r[c["备注"]]
    return {k: v for k, v in out.items() if v not in ("", None)}


def _resolve(person):
    """编号或姓名 → (编号, None) 或 (None, 候选列表)"""
    d, c = _index()
    person = T2S(person.strip())
    rows = d["rows"]
    if any(r[c["id"]] == person for r in rows):
        return person, None
    for test in (lambda r: r[c["名"]] == person,
                 lambda r: person in (r[c["别称"]] or "").split("、"),
                 lambda r: person in r[c["名"]] or person in (r[c["别称"]] or "")):
        hit = [r for r in rows if test(r)]
        built = [r for r in hit if r[c["立传"]]]
        if len(built) == 1:
            return built[0][c["id"]], None
        if hit:
            return None, [_row(r, c) for r in hit[:20]]
    return None, []


# ───────────── 工具 ─────────────
@mcp.tool()
def search_people(query: str = "", book: str = "", juan: str = "", pingping: str = "", shenfen: str = "", shidai: str = "",
                  include_unbuilt: bool = False, limit: int = 30) -> dict:
    """查找人物。query 匹配姓名、别称或编号（可部分匹配，繁简皆可）；其余为筛选条件：
    book 书名（如“史记”），juan 首见卷号（如“7”），pingping 品评（圣人/君子/普通/小人/恶贼，可用逗号并列），
    shenfen 身份（帝王/国王/后妃/宗室/臣属/将领/士民/妇女/四夷/方外/其他，可并列），shidai 时代（部分匹配，如“战国”“楚汉”）。
    include_unbuilt=true 时包含人物表中尚未立传者。按出场先后排序，返回至多 limit 条。"""
    d, c = _index()
    q = T2S(query.strip()).lower()
    pps = {x for x in T2S(pingping).replace("，", ",").split(",") if x}
    sfs = {x for x in T2S(shenfen).replace("，", ",").split(",") if x}
    out = []
    for r in d["rows"]:
        if not include_unbuilt and not r[c["立传"]]:
            continue
        if q and q not in f"{r[c['id']]} {r[c['名']]} {r[c['别称']]}".lower():
            continue
        if book and r[c["书"]] != T2S(book):
            continue
        if juan and r[c["卷"]] != str(juan).lstrip("卷"):
            continue
        if pps and r[c["品评"]] not in pps:
            continue
        if sfs and r[c["身份"]] not in sfs:
            continue
        if shidai and T2S(shidai) not in (r[c["时代"]] or ""):
            continue
        out.append(r)
    out.sort(key=lambda r: (d["books"].index(r[c["书"]]) if r[c["书"]] in d["books"] else 99, int(r[c["卷"]] or 0), r[c["id"]]))
    return {"total": len(out), "results": [_row(r, c) for r in out[:max(1, min(limit, 200))]]}


@mcp.tool()
def get_biography(person: str, sections: str = "正文,品评依据", start: int = 0, max_items: int = 40) -> dict:
    """取某人的传。person 为编号（如 SJ006-063）或姓名、别称（如“赵高”“亚父”）；同名多人时返回候选。
    sections 可选：正文、后世、品评依据、互见、全史扫描（逗号分隔）。每条原文附 cite（定位符）与 url（原文页）。
    正文较长时分页：从 start 条起取 max_items 条，返回 next_start 以便续取。"""
    pid, cands = _resolve(person)
    if not pid:
        return {"error": "未找到此人" if cands == [] else "有多人符合，请用编号再查", "candidates": cands or []}
    d = _get(f"p/{pid}.json")
    if d is None:
        return {"error": f"{pid} 尚未立传", "candidates": [x for x in (search_people(pid, include_unbuilt=True)["results"])]}
    m = d["meta"]
    keep = ("id", "姓名", "别称", "籍贯", "时代", "身份", "品评", "品评依据类型", "推断理由", "类传", "生卒", "备注", "消歧", "异文", "出现卷")
    res = {"id": pid, "url": d["url"], "meta": {k: m[k] for k in keep if m.get(k)}, "家族": d["家族"]}
    if d.get("裁定"):
        res["裁定"] = d["裁定"]
    for sec in [x.strip() for x in T2S(sections).replace("，", ",").split(",") if x.strip()]:
        if sec == "全史扫描":
            res[sec] = d.get(sec, "")
            continue
        items = d.get(sec, [])
        if sec == "正文":
            part = items[start:start + max(1, max_items)]
            res[sec] = part
            res["正文条数"] = len(items)
            if start + len(part) < len(items):
                res["next_start"] = start + len(part)
        else:
            res[sec] = items
    return res


@mcp.tool()
def get_passage(book: str, juan: str, start: int, end: int = 0) -> dict:
    """取原文：book 书名（如“史记”），juan 卷号（如“6”“21下”），start—end 段号（end 省略则只取一段，至多 30 段）。
    段号与定位符一致，如“史记·6·81”即 book=史记, juan=6, start=81。"""
    import re
    m = re.match(r"(\d+)(.*)", str(juan).lstrip("卷"))
    if not m:
        return {"error": "卷号格式应如 6、21下"}
    d = _get(f"y/{T2S(book)}/{int(m[1]):03d}{m[2]}.json")
    if d is None:
        idx = _get("index.json") or {}
        return {"error": "本站尚未收录此卷原文（只收录已立传人物涉及的卷）", "已收原文卷": idx.get("endpoints", {}).get("已收原文卷", [])[:400]}
    end = end or start
    end = min(end, start + 29, len(d["paras"]))
    return {"book": d["book"], "juan": d["juan"], "title": d["title"], "url": d["url"],
            "paras": [{"cite": f"{d['book']}·{d['juan']}·{k}", "text": d["paras"][k - 1]} for k in range(max(1, start), end + 1)],
            "段数": len(d["paras"])}


@mcp.tool()
def get_family(name: str) -> dict:
    """取家族世系。name 为家族名（如“秦（嬴姓）”“黄帝世系（有熊）”）或家族中某人的姓名、编号。
    返回成员（世代、父母、其他关系，关系一栏为对方相对于此人的称谓）；“？”或“说”字样表示存疑。"""
    idx = _get("index.json") or {}
    fams = idx.get("endpoints", {}).get("家族列表", [])
    target = [f for f in fams if f == name] or [f for f in fams if T2S(name) in f]
    if not target:
        pid, cands = _resolve(name)
        if pid:
            target = (_get(f"p/{pid}.json") or {}).get("家族", [])
        if not target:
            return {"error": "未找到家族", "家族列表": fams}
    d, c = _index()
    nm = {r[c["id"]]: r[c["名"]] for r in d["rows"]}
    out = []
    for f in target:
        fd = _get(f"f/{f}.json")
        if not fd:
            continue
        mem = []
        for x in fd["meta"].get("成员") or []:
            e = {"id": x["id"], "姓名": x.get("姓名") or nm.get(x["id"], ""), "世代": x.get("世代"), "关系": x.get("关系")}
            for k in ("父", "母"):
                if x.get(k):
                    e[k] = nm.get(x[k], x[k])
            if x.get("其他关系"):
                e["其他关系"] = [f'{o["关系"]}：{nm.get(o["对象"], o["对象"])}' for o in x["其他关系"]]
            mem.append(e)
        out.append({"家族": f, "url": fd["url"], "备注": fd["meta"].get("备注", ""), "成员": mem})
    return {"families": out}


@mcp.tool()
def about() -> dict:
    """本数据库的说明：品评、定位符、生卒等字段的含义，授权，收录规模与家族列表。"""
    idx = _get("index.json") or {}
    return {k: idx.get(k) for k in ("name", "site", "repo", "generated", "license", "guide", "counts")} | {
        "家族列表": idx.get("endpoints", {}).get("家族列表", [])}


if __name__ == "__main__":
    if "--http" in sys.argv:
        port = int(sys.argv[sys.argv.index("--http") + 1]) if len(sys.argv) > sys.argv.index("--http") + 1 else 8000
        try:
            mcp.run("streamable-http", host="0.0.0.0", port=port)
        except TypeError:
            mcp.settings.host, mcp.settings.port = "0.0.0.0", port
            mcp.run("streamable-http")
    else:
        mcp.run()
