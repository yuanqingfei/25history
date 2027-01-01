"""生成静态网站到 _site/（GitHub Pages 发布；搜索索引由 Pagefind 另行生成）。

页面与网址（人物网址只用永久编号，永不改变）：
  index.html                首页：搜索、统计、浏览入口
  p/<编号>.html             人物传
  f/<家族>.html             家族（世系图）
  y/<书>/<卷>.html          原文（每段带锚点 #pN，列出引用此段的人物）
  list/index.html           人物（按书卷、品评、身份、时代筛选；数据 list/people.json）
  list/*.html               家族、待裁定
  about.html                说明

用法: python3 scripts/build_site.py   （需要 sources/ 中有被引用到的书，见 scripts/needed_books.py）
"""
import html, json, re, shutil, sys, collections
from pathlib import Path
import yaml
sys.path.insert(0, str(Path(__file__).parent))
from corpus import ROOT, SOURCES, juan_list, load_books
from refs import resolve
from bodyline import parse_line
from reanchor import split_section, HX_ITEM, item_loc
from infobox import BLOCK, roster
import opencc
import guanxi
import tongming
import shijian

OUT = ROOT / "_site"
BOOKS = load_books()
ORDER = [l.split("\t")[0] for l in (ROOT / "scripts" / "dibens.tsv").read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")]
S2T = opencc.OpenCC("s2t")
E = html.escape
SITE = "二十五史人物传"


# ───────────── 读取数据 ─────────────
def read_doc(p: Path):
    _, head, body = p.read_text(encoding="utf-8").split("---\n", 2)
    return yaml.safe_load(head), BLOCK.sub("", body)


def loc_info(loc):
    """定位符 → dict(text, book, juan, lo, hi)"""
    text, m = resolve(loc)
    pn = m["para"]
    lo, hi = pn if isinstance(pn, tuple) else (pn, pn)
    return {"text": text, "book": m["name"], "juan": m["juan"], "lo": lo, "hi": hi}


def parse_body(body):
    """→ {"main": [引文], "后世": [...], "品评依据": [...], "互见": [...]}"""
    out = collections.defaultdict(list)
    sec = "main"
    for line in body.splitlines():
        s = line.strip()
        if s.startswith("## "):
            sec = s[3:].strip(); continue
        if s.startswith("### "):
            out[sec].append({"h": s[4:].strip()}); continue
        if s.startswith("#") or not s:
            continue
        r = parse_line(s)
        if r:
            out[sec].append(loc_info(r[0])); continue
        m = HX_ITEM.match(s)
        if m:
            out[sec].append(loc_info(item_loc(m)))
    return out


def juan_file(juan):
    m = re.match(r"(\d+)(.*)", juan)
    return f"{int(m[1]):03d}{m[2]}"


def yurl(q, depth):
    """原文链接"""
    return f"{'../' * depth}y/{q['book']}/{juan_file(q['juan'])}.html#p{q['lo']}"


def cite_label(q):
    ps = f"{q['lo']}-{q['hi']}" if q["hi"] > q["lo"] else f"{q['lo']}"
    return f"{q['book']}·{q['juan']}·{ps}"


def juan_title(book, juan, _c={}):
    if book not in _c:
        _c[book] = {j: t for j, t, _ in juan_list(book)}
    return _c[book].get(juan, "")


# ───────────── 页面框架 ─────────────
CSS = """
:root{--ink:#222;--muted:#777;--line:#e5e0d6;--bg:#fbf8f2;--accent:#8b2c1a;--card:#fff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.85 "Noto Serif SC","Source Han Serif SC","Songti SC",serif}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
header.top{border-bottom:1px solid var(--line);background:#fff}
header.top .in{max-width:960px;margin:auto;padding:10px 20px;display:flex;gap:20px;align-items:center;flex-wrap:wrap}
header.top .brand{font-weight:700;font-size:20px;color:var(--ink)}header.top nav a{margin-right:14px;font-size:15px}
main{max-width:960px;margin:auto;padding:24px 20px 60px}
h1{font-size:32px;margin:.2em 0}h3{font-size:18px;margin:1.4em 0 .5em;color:var(--accent)}h2{font-size:21px;margin:1.8em 0 .6em;padding-bottom:4px;border-bottom:1px solid var(--line)}
.sub{color:var(--muted);font-size:15px}
table.info{border-collapse:collapse;margin:12px 0 18px;background:var(--card);font-size:15px}
table.info th,table.info td{border:1px solid var(--line);padding:6px 12px;text-align:left;vertical-align:top}
table.info th{background:#f3eee4;font-weight:600;white-space:nowrap}
blockquote{margin:0 0 14px;padding:10px 16px;background:var(--card);border-left:3px solid var(--accent)}
.src{font-size:13px;color:var(--muted);white-space:nowrap}.src a{color:var(--muted)}
ul.plain{padding-left:1.2em}ul.plain li{margin:4px 0}
details{margin:6px 0;font-size:14px;color:#555}summary{cursor:pointer}
.note{font-size:14px;color:#555;background:#f3eee4;padding:8px 12px;border-radius:4px;margin:6px 0}
.tag{display:inline-block;padding:0 8px;border-radius:10px;font-size:13px;background:#efe6d8;margin-right:4px}
.vbars{display:grid;grid-template-columns:auto 1fr auto;gap:6px 10px;align-items:center;max-width:520px}.vbtn{border:1px solid #ccb;cursor:pointer;font:inherit;font-size:14px}.vbtn.on{outline:2px solid #8a5a2b}.vbar{background:#f1ece4;height:10px;border-radius:5px;overflow:hidden}.vbar i{display:block;height:100%;background:#b08a5a}.vn{font-size:13px;color:#666;min-width:2em;text-align:right}
.tag.圣人{background:#f5e6a8}.tag.君子{background:#dfeedd}.tag.小人{background:#f6e2c9}.tag.恶贼{background:#f3d0cb}.tag.未评{background:#eeeeee;color:#777}
.para{margin:0 0 14px;padding:8px 12px;background:var(--card);border:1px solid transparent}
.para:target{border-color:var(--accent);background:#fff8e8}
.pn{font-size:13px;color:var(--muted);margin-right:6px}.pg{font-size:12px;color:#aaa;margin-right:6px}
.cites{font-size:14px;margin-top:4px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px}
.tabs{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 14px;border-bottom:1px solid var(--line)}.tab{background:none;border:1px solid var(--line);border-bottom:none;border-radius:6px 6px 0 0;padding:6px 14px;font:inherit;cursor:pointer;color:inherit}.tab.on{background:var(--card);font-weight:600}.pane h2{display:none}h3.xing{margin:18px 0 8px;font-size:16px}
.card{background:var(--card);border:1px solid var(--line);padding:10px 14px;border-radius:6px}
.big{font-size:28px;font-weight:700;color:var(--accent)}
table.list{border-collapse:collapse;width:100%;font-size:15px;background:var(--card)}
table.list td,table.list th{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left}
#search{margin:18px 0 26px}
.mermaid{background:#fff;padding:12px;border:1px solid var(--line)}
.clan-layout{display:grid;grid-template-columns:minmax(0,1fr) 250px;gap:16px;align-items:start}
.clan-layout h2{margin-top:0}
.clan-chart{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:6px;padding:16px}
.clan-chart:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.clan-tree,.clan-tree ul{display:flex;justify-content:center;list-style:none;margin:0;padding:16px 0 0;position:relative}
.clan-tree{min-width:max-content;padding-top:0}
.clan-tree li{position:relative;flex:0 0 auto;text-align:center;padding:16px 4px 0;min-width:80px}
.clan-tree>li{padding-top:0}
.clan-tree ul::before,.clan-tree li::before,.clan-tree li::after{content:"";position:absolute;border-color:#9f907d;border-style:solid;border-width:0}
.clan-tree ul::before{top:0;left:50%;height:16px;border-left-width:1px}
.clan-tree li::before,.clan-tree li::after{top:0;width:50%;height:16px;border-top-width:1px}
.clan-tree li::before{right:50%}
.clan-tree li::after{left:50%;border-left-width:1px}
.clan-tree li:first-child::before,.clan-tree li:last-child::after{border-top-width:0}
.clan-tree>li::before,.clan-tree>li::after{content:none}
.clan-node{display:inline-block;min-width:70px;padding:4px 6px;border:1px solid #b9a992;border-radius:4px;background:#fffdf7;color:var(--ink);line-height:1.35}
.clan-node small{display:block;font-size:12px;color:#695845}
.clan-node.emperor{background:#fff0c1;border-color:#b67b32}
.clan-side{border:1px solid var(--line);border-radius:6px;background:var(--card);padding:14px}
.clan-side h2{font-size:18px}.clan-side p{margin:8px 0}
.clan-side blockquote{padding:4px 8px;border-color:var(--line);margin-bottom:9px;font-size:15px}
.clan-side .src{display:block;white-space:normal}
@media(max-width:940px){.clan-layout{grid-template-columns:minmax(0,1fr)}}
@media(max-width:660px){
  .clan-tree,.clan-tree ul{display:block;min-width:0;padding:0}
  .clan-tree li{min-width:0;text-align:left;padding:6px 0 0 22px}
  .clan-tree>li{padding:0}
  .clan-tree ul::before{content:none}
  .clan-tree li::before{left:8px;top:0;width:0;height:100%;border-width:0 0 0 1px}
  .clan-tree li:last-child::before{height:27px}
  .clan-tree li::after,.clan-tree li:last-child::after{left:8px;top:27px;width:14px;height:0;border-width:1px 0 0}
}
.tw{overflow-x:auto;margin:0 0 16px}table.biao{border-collapse:collapse;font-size:14px;line-height:1.6;background:#fff}
table.biao td{border:1px solid var(--line);padding:4px 6px;vertical-align:top;min-width:3em}
table.biao tr:target td{background:#fff3d6}table.biao td.pn{color:#aaa;font-size:12px;min-width:2em}
.cd{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:10px 14px;margin:0 0 10px}
.cd .why{font-size:14px;color:#555;margin:4px 0}.cd .q{font-size:14px;color:#444;border-left:2px solid var(--line);padding-left:8px;margin:4px 0}
.cd select{font-size:14px;margin-left:8px}.cd.done{border-color:var(--accent);background:#fff8e8}
#cdbar{position:sticky;bottom:0;background:#fff;border-top:2px solid var(--accent);padding:8px 12px;margin-top:20px}
#cdbar textarea{width:100%;height:5.5em;font-size:14px}
#pf{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:10px 14px;margin:10px 0 6px}
#pf .row{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;margin:4px 0;font-size:15px}
#pf input[type=search]{width:100%;font-size:16px;padding:6px 10px;border:1px solid var(--line);border-radius:4px}
#pf select{font-size:14px;max-width:16em}#pf .lab{color:var(--muted);min-width:2.5em}
.chip{display:inline-block;border:1px solid var(--line);border-radius:12px;padding:0 9px;font-size:14px;cursor:pointer;background:#fff;user-select:none;margin:2px 0}
.chip i{font-style:normal;color:var(--muted);font-size:12px;margin-left:3px}.chip.on{background:var(--accent);color:#fff;border-color:var(--accent)}.chip.on i{color:#f3d9d0}
.chip.zero{opacity:.4}
table.pl td{vertical-align:top;padding:4px 8px;line-height:1.5}table.pl{font-size:15px}table.pl td.nm small{color:var(--muted);display:block;font-size:13px;line-height:1.4}
table.pl tr.gh td{background:#f3eee4;font-weight:600;font-size:15px}table.pl tr.wl td{color:#999}
#more{font-size:15px;padding:4px 16px}
table.pl td:not(.nm){white-space:nowrap}
@media(max-width:640px){table.pl th:nth-child(2),table.pl td:nth-child(2),table.pl th:nth-child(5),table.pl td:nth-child(5),table.pl th:nth-child(6),table.pl td:nth-child(6){display:none}}
.tl{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:8px 14px;margin:0 0 18px;color:var(--ink)}
.tl summary{font-size:16px;font-weight:600;color:var(--accent)}.tl ol{list-style:none;margin:8px 0 4px;padding:0}
.tl li{display:grid;grid-template-columns:7.5em minmax(0,1fr);overflow-wrap:anywhere;gap:14px;border-left:2px solid var(--line);margin-left:5px;padding:2px 0 10px 16px;position:relative}
.tl li::before{content:"";position:absolute;left:-6px;top:10px;width:10px;height:10px;border-radius:50%;background:var(--accent)}
.tl-y{font-size:16px;font-weight:600;line-height:1.7}.tl-y small{display:block;font-weight:400;font-size:13px;color:var(--muted);line-height:1.5}
.tl-e p{margin:0 0 4px;font-size:15.5px;line-height:1.7}.tl .src{white-space:normal}
.tl li.tl-sep{display:block;color:var(--muted);font-size:14px}.tl li.tl-sep::before{background:var(--line)}.tl-sep~li::before{background:#c9bba6}
@media(max-width:640px){.src{white-space:normal}.tl li{grid-template-columns:minmax(0,1fr);gap:0}.tl-y small{display:inline;margin-left:8px}}
footer{color:var(--muted);font-size:13px;text-align:center;padding:30px}
"""


def page(title, body, depth=0, search=True, extra_head="", index=True):
    r = "../" * depth
    nav = (f'<a href="{r}index.html">搜索</a><a href="{r}list/index.html">人物</a>'
           f'<a href="{r}list/families.html">家族</a><a href="{r}list/tongming.html">同名</a><a href="{r}list/guanxi.html">关系</a><a href="{r}list/caiding.html">待裁定</a><a href="{r}about.html">说明</a>')
    body_attr = "" if index else " data-pagefind-ignore=\"all\""
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)} · {SITE}</title><link rel="stylesheet" href="{r}style.css">{extra_head}</head>
<body{body_attr}><header class="top"><div class="in"><a class="brand" href="{r}index.html">{SITE}</a><nav>{nav}</nav></div></header>
<main>{body}</main>
<footer>正文皆为史书原文。底本：TLS 中华书局点校本、维基文库（CC BY-SA 4.0）·
<a href="https://github.com/yuanqingfei/25history">GitHub 仓库</a></footer></body></html>"""


def quote_html(q, depth):
    if "h" in q:
        return f'<h3>{E(q["h"])}</h3>'
    return (f'<blockquote>{E(q["text"])} <span class="src">〔<a href="{yurl(q, depth)}">'
            f'{E(cite_label(q))} {E(juan_title(q["book"], q["juan"]))}</a>〕</span></blockquote>')


def date_cell(d):
    if not d:
        return ""
    s = E(d.get("公元") or "")
    extra = []
    if d.get("原文纪年"):
        extra.append(f"原文纪年：{E(d['原文纪年'])}")
    if d.get("推算"):
        extra.append(E(d["推算"]))
    if extra:
        s += f'<details><summary>推算</summary>{"<br>".join(extra)}</details>'
    return s


# ───────────── 人物页 ─────────────
def all_names(meta):
    """姓名、别称、字、姓＋字（诸葛孔明），供搜索与查人"""
    n = tongming.base(meta["姓名"])
    zi = [z for z in str(meta.get("字") or "").split("、") if z]
    xing = n[:2] if n[:2] in FUXING and len(n) > 2 else n[:1]
    L = [meta["姓名"], *(str(x) for x in meta.get("别称") or []), *zi, *(xing + z for z in zi if not meta.get("无名") and not n.endswith("氏"))]
    return list(dict.fromkeys(L))


def tongming_groups(people):
    def order(pid):
        meta = people[pid][1]
        p = period(meta.get("时代", ""))
        y = year_of((meta.get("生卒") or {}).get("卒"))
        if y is None:
            y = tongming.near(p, meta.get("时代", ""))
        return (PERIODS.index(p) if p in PERIODS else 99, y, pid)
    return tongming.groups(people, order)


FUXING = set("司马 诸葛 夏侯 公孙 上官 欧阳 慕容 皇甫 长孙 宇文 令狐 东方 淳于 公羊 鲜于 闾丘 太史 申屠 公冶 乞伏 秃发 沮渠 赫连 段干 东郭 南宫 胡母 胡毋 侯史 呼延 申徒 毋丘 毌丘 夏后 乐正 王孙 漆雕 公西 主父 壶丘 北宫 左丘 "
              "钟离 叔孙 仲孙 季孙 孟孙 羊舌 梁丘 虞丘 公沙 公乘 綦毋 澹台 颛孙 巫马".split())
TL = []      # 有时间轴者的年份数


def build_people(people, fam_of, depth=1):
    same = {i: ids for ids in tongming_groups(people).values() for i in ids}
    for pid, (path, meta, parts) in people.items():
        sz = meta.get("生卒") or {}
        fams = "、".join(f'<a href="../f/{E(fn)}.html">{E(fn)}</a>' for fn in fam_of.get(pid, [])) or "—"
        alias = meta.get("别称") or []
        names = all_names(meta)
        first = path.parent.name
        rows = [("编号", E(pid)), *([("字", E(meta["字"]))] if meta.get("字") else []), ("别称", E("、".join(alias)) or "—"), ("时代", E(meta.get("时代", ""))),
                ("籍贯", E(meta.get("籍贯", "") or "")), ("生", date_cell(sz.get("生"))), ("卒", date_cell(sz.get("卒"))),
                ("身份", E(meta.get("身份", ""))),
                ("品评", f'<span class="tag {E(meta.get("品评", ""))}">{E(meta.get("品评", ""))}</span>'
                        + (f'<span class="sub">众评定评（{meta["_众评"]["total"]} 票）；史评：{E(meta.get("史评", ""))}（{E(meta.get("史评依据类型", ""))}）</span>'
                           if meta.get("品评依据类型") == "众评" else
                           f'<span class="sub">依据：{E(meta.get("品评依据类型", ""))}' + ("" if meta.get("_开放投票") else "；史有明文，锁定不投票") + '</span>')),
                ("家族", fams + f' <a class=sub href="../list/guanxi.html#{E(pid)}">查与他人的关系</a>'), ("首见", E(first))]
        if meta.get("类传"):
            rows.insert(8, ("类传", E(meta["类传"])))
        info = "<table class=info>" + "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows) + "</table>"
        b = [f'<h1 data-pagefind-meta="title">{E(meta["姓名"])}</h1>',
             f'<p hidden data-pagefind-weight="10">{E(" ".join(names))} '
             f'{E(S2T.convert(" ".join(names)))}</p>',
             f'<span hidden data-pagefind-filter="品评">{E(meta.get("品评", ""))}</span>'
             f'<span hidden data-pagefind-filter="身份">{E(meta.get("身份", ""))}</span>'
             f'<span hidden data-pagefind-filter="首见">{E(first)}</span>'
             f'<span hidden data-pagefind-filter="类型">人物</span>',
             tongming.person_note(pid, people, same[pid]) if pid in same else "",
             info, "<h2>传</h2>"] + [quote_html(q, depth) for q in parts.get("main", [])]
        ev = shijian.events(meta, parts, period)
        if len(ev) >= 3:
            TL.append(len(ev))
            b.insert(b.index("<h2>传</h2>"), shijian.block(ev, lambda q: f'<span class="src">〔<a href="{yurl(q, depth)}">{E(cite_label(q))}</a>〕</span>'))
        if parts.get("后世"):
            b += ["<h2>后世</h2>"] + [quote_html(q, depth) for q in parts["后世"]]
        if parts.get("品评依据"):
            b += ["<h2>品评依据</h2>"] + [quote_html(q, depth) for q in parts["品评依据"]]
        rec = CAIDING.get(pid)
        if rec and rec["处理"] == "待裁定" and rec["品评"] == meta.get("品评"):
            b.append(f'<div class="note">待裁定：{E(rec["说明"])}（<a href="../list/caiding.html">待裁定页</a>）</div>')
        if meta.get("推断理由"):
            b.append(f'<div class="note">推断理由：{E(meta["推断理由"])}</div>')
        if meta.get("_开放投票"):
            b.append(f'<h2>众评</h2><div id="vote" data-pagefind-ignore data-id="{E(pid)}" data-api="{E(VOTE_API)}"><p class=sub>载入中……</p></div>'
                     f'<script src="{"../" * depth}vote.js" defer></script>')
        if parts.get("互见"):
            b += ["<h2>互见</h2><ul class=plain data-pagefind-ignore>"] + [
                f'<li>{E(q["text"])} <span class="src">〔<a href="{yurl(q, depth)}">{E(cite_label(q))}</a>〕</span></li>'
                for q in parts["互见"]] + ["</ul>"]
        notes = [(k, meta.get(k)) for k in ("备注", "异文", "消歧", "待补") if meta.get(k)]
        scan = meta.get("全史扫描")
        if notes or scan:
            b.append("<h2>附记</h2><div data-pagefind-ignore>")
            b += [f'<div class="note">{k}：{E(str(v))}</div>' for k, v in notes]
            if scan:
                if scan.get("复核", True):
                    b.append(f'<div class="note">全史扫描：{E(scan.get("范围", ""))}，命中 {scan.get("命中", "")}，'
                             f'收入后世 {scan.get("收入后世", 0)}，列入互见 {scan.get("列入互见", 0)}。排除：{E(str(scan.get("排除", "")))}</div>')
                else:
                    b.append(f'<div class="note">全史扫描：{E(scan.get("范围", ""))}，命中 {scan.get("命中", "")}，<b>尚未逐条复核</b>'
                             f'（命中多为同名异人或字面误中，待复核后收入后世或互见）。</div>')
            b.append(f'<div class="note">已查：{E("、".join(meta.get("已查") or []))}。校对状态：{E(meta.get("校对状态", ""))}</div></div>')
        b.append(f'<p class="sub" data-pagefind-ignore>源文件：<a href="https://github.com/yuanqingfei/25history/blob/main/{E(path.relative_to(ROOT).as_posix())}">'
                 f'{E(path.relative_to(ROOT).as_posix())}</a></p>')
        body = "<article data-pagefind-body>" + "\n".join(b) + "</article>"
        (OUT / "p" / f"{pid}.html").write_text(page(meta["姓名"] + "传", body, depth), encoding="utf-8")


# ───────────── 家族页 ─────────────
HAN_OVERVIEW = "两汉刘氏宗室"
HAN_OVERVIEW_OLD = "西汉刘氏宗室"   # 旧网址，跳转到新页
HAN_MAIN = "汉（刘氏）"
HAN_EAST = "东汉（刘氏）"
HAN_YAN = "燕王刘泽（刘氏）"
HAN_BRANCHES = (HAN_MAIN, "楚元王（刘氏）", "齐悼惠王（刘氏）", "刘（淮南厉王）",
                "代孝王（刘氏）", "梁孝王（刘氏）", "孝景五宗（刘氏）", "武帝三王（刘氏）", "宣元六王（刘氏）", HAN_EAST, HAN_YAN)
# 主干：姓名 → 标注。父子关系取各家族记录（含外戚家族中所记的帝王父子）；家族记录之间缺的两处见 HAN_LINKS
HAN_TRUNK = {
    "太公": "太上皇", "刘邦": "高祖", "刘交": "楚元王",
    "刘肥": "齐悼惠王", "刘盈": "惠帝", "刘恒": "文帝", "刘长": "淮南厉王",
    "刘参": "代孝王", "刘武（梁孝王）": "梁孝王", "刘启": "景帝", "刘彻": "武帝",
    "刘弗陵": "昭帝", "刘据": "戾太子", "刘进": "史皇孙", "刘询": "宣帝", "刘髆": "昌邑哀王", "刘贺（昌邑王）": "废帝",
    "刘奭": "元帝", "刘骜": "成帝", "刘康（定陶共王）": "定陶共王", "刘欣": "哀帝", "刘舆（中山孝王）": "中山孝王", "刘衎": "平帝",
    "刘发（长沙定王）": "长沙定王", "刘买（舂陵侯）": "舂陵节侯", "刘外": "郁林太守", "刘回（巨鹿都尉）": "巨鹿都尉",
    "刘钦（南顿君）": "南顿令", "刘縯": "齐武王", "刘秀": "光武帝", "刘庄": "明帝", "刘炟": "章帝", "刘肇": "和帝", "刘隆（殇帝）": "殇帝",
    "刘庆（清河孝王）": "清河孝王", "刘祜": "安帝", "刘保": "顺帝", "刘炳": "冲帝",
    "刘伉（千乘贞王）": "千乘贞王", "刘宠（乐安夷王）": "乐安夷王", "刘鸿（勃海孝王）": "勃海孝王", "刘缵": "质帝",
    "刘开（河间孝王）": "河间孝王", "刘翼（蠡吾侯）": "蠡吾侯", "刘志（桓帝）": "桓帝",
    "刘淑（解渎亭侯）": "解渎亭侯", "刘苌（解渎亭侯）": "解渎亭侯", "刘宏（灵帝）": "灵帝", "刘辩（少帝）": "少帝", "刘协（献帝）": "献帝",
}
HAN_LINKS = {   # 子 → (父, 依据)：两个家族记录之间的连接
    "刘发（长沙定王）": ("刘启", "后汉书·1上·2｜出自景帝生长沙定王发"),
    "刘舆（中山孝王）": ("刘奭", "汉书·80·24｜冯昭仪生中山孝王兴"),
}


HAN_MERGE = ("楚元王（刘氏）", "齐悼惠王（刘氏）", "刘（淮南厉王）", "代孝王（刘氏）", "梁孝王（刘氏）", "孝景五宗（刘氏）", "武帝三王（刘氏）",
             "宣元六王（刘氏）", HAN_EAST)   # 汉（刘氏）世系图并入这些家族，接成两汉完整世系


def merged_han_meta(fams):
    """汉（刘氏）页的世系图：本家族 + 主干上缺的西汉诸帝 + 宣元六王 + 东汉（刘氏），世代按父子关系换算到同一标尺。"""
    families = {path.stem: meta for path, meta, _ in fams}
    allm, father = {}, {}
    for meta in families.values():
        for m in meta.get("成员") or []:
            allm.setdefault(m["id"], m)
            allm.setdefault(m["姓名"], m)
            if m.get("父"):
                father.setdefault(m["id"], m["父"])
    for child, (dad, _) in HAN_LINKS.items():
        father[allm[child]["id"]] = allm[dad]["id"]
    out = {m["id"]: dict(m) for m in families[HAN_MAIN]["成员"]}
    gen = {i: int(m["世代"]) for i, m in out.items() if str(m.get("世代", "")).isdigit()}
    # 主干上不在本家族的人（元、成、哀、平诸帝及其父）
    pending = [allm[n] for n in HAN_TRUNK if n in allm and allm[n]["id"] not in out]
    east = {x["id"] for x in families[HAN_EAST]["成员"]}
    groups = [(False, [m for m in pending if m["id"] not in east])]
    groups += [(True, families[f]["成员"]) for f in HAN_MERGE]
    emp = {label: allm[n]["id"] for n, label in HAN_TRUNK.items() if n in allm}   # “宣帝”→刘询 等
    byid = {m["id"]: m for meta in families.values() for m in meta.get("成员") or []}
    for use_own, grp in groups:
        add = {}
        for m in grp:
            if m["id"] in out:
                continue
            dad = m.get("父") or father.get(m["id"])
            mom = byid.get(m.get("母") or "")
            if not dad and mom:   # 只记母亲者：母为“某帝”妃嫔，则父即该帝
                t = re.search(r"（(.帝)）$", mom["姓名"])
                dad = emp.get(t[1]) if t else None
            add[m["id"]] = dict(m, 父=dad)
        own = {m["id"]: int(m["世代"]) for m in grp if use_own and str(m.get("世代", "")).isdigit()}

        def settle():   # 由父推世代，推到不动为止
            while True:
                hit = [(i, gen[m["父"]] + 1) for i, m in add.items() if i not in gen and m.get("父") in gen]
                if not hit:
                    return
                for i, g in hit:
                    gen[i] = g
        settle()
        shift = collections.Counter(gen[i] - own[i] for i in own if i in gen)
        if shift:   # 无父可推者按本组世代差平移（取最常见的差）
            d = shift.most_common(1)[0][0]
            for i in own:
                gen.setdefault(i, own[i] + d)
            settle()
        for i, m in add.items():
            if i in gen:
                m["世代"] = gen[i]
            out[i] = m
    for i, m in out.items():      # 各支中只写“孝景帝姬妾”“宣帝婕妤”者，合并后其夫在图中，补上夫；子女无父者从之
        t = re.match(r"(?:孝|.*，)?(.帝)(?:姬妾|夫人|他姬|婕妤)", m.get("关系", ""))
        h = t and emp.get(t[1])
        if h in out and not any(r["关系"] == "夫" for r in m.get("其他关系") or []):
            out[i] = dict(m, 其他关系=[*(m.get("其他关系") or []), {"对象": h, "关系": "夫"}])
            for j, c in out.items():
                if c.get("母") == i and not c.get("父"):
                    out[j] = dict(c, 父=h)
    meta = dict(families[HAN_MAIN])
    meta["成员"] = list(out.values())
    return meta


def family_card(name, detail):
    return (f'<div class="card"><a href="../f/{E(name)}.html">{E(name)}</a>'
            f'<br><span class="sub">{E(detail)}</span></div>')


def build_han_overview(fams, people):
    families = {path.stem: meta for path, meta, _ in fams}
    members, father = {}, {}
    for meta in families.values():
        for m in meta.get("成员") or []:
            members.setdefault(m["姓名"], m)
            if m.get("父"):
                father.setdefault(m["id"], m["父"])
    for child, (dad, _) in HAN_LINKS.items():
        father[members[child]["id"]] = members[dad]["id"]
    trunk = {members[name]["id"]: (members[name], label) for name, label in HAN_TRUNK.items()}
    root = members["太公"]["id"]
    children = collections.defaultdict(list)
    for pid, (member, _) in trunk.items():
        if pid != root:
            f = father.get(pid)
            if f not in trunk:
                raise ValueError(f'{member["姓名"]}的父系未能接入两汉刘氏宗室主干')
            children[f].append(pid)

    def node(pid):
        member, label = trunk[pid]
        person = people.get(pid)
        name = member["姓名"].split("（")[0]
        text = f'{E(name)}<small>{E(label)}</small>'
        if person:
            emperor = " emperor" if person[1].get("身份") == "帝王" else ""
            box = f'<a class="clan-node{emperor}" href="../p/{E(pid)}.html">{text}</a>'
        else:
            box = f'<span class="clan-node">{text}</span>'
        descendants = children[pid]
        return f'<li>{box}' + ('<ul>' + "".join(map(node, descendants)) + '</ul>' if descendants else '') + '</li>'

    n_of = lambda name: len((merged_han_meta(fams) if name == HAN_MAIN else families[name])["成员"])
    cards = "".join(family_card(name, f'{n_of(name)} 人' + ("（两汉合并）" if name == HAN_MAIN else ""))
                    for name in HAN_BRANCHES if name != HAN_YAN)
    links = "".join(f'<p>{E(c.split("（")[0])}为{E(d.split("（")[0])}之子：</p>' + quote_html(loc_info(loc), 1) for c, (d, loc) in HAN_LINKS.items())
    yan_sources = "".join(quote_html(loc_info(loc), 1) for loc in (
        "史记·51·7｜燕王刘泽者，诸刘远属也。",
        "汉书·35·5｜燕王刘泽，高祖从祖昆弟也。",
    ))
    body = f"""<article data-pagefind-body>
<p class="sub"><a href="../list/families.html#t2">返回家族索引</a></p>
<h1>{HAN_OVERVIEW}</h1><span hidden data-pagefind-filter="类型">家族</span>
<p>从太公、高祖到西汉诸帝，再由景帝子长沙定王发下传舂陵侯一支至光武及东汉诸帝。点姓名可读人物传，各支的完整世系见下方。</p>
<div class="clan-layout">
<section aria-labelledby="clan-heading">
<h2 id="clan-heading">宗室主干</h2>
<div class="clan-chart" role="region" aria-labelledby="clan-heading" tabindex="0">
<ul class="clan-tree">{node(root)}</ul></div>
</section>
<aside class="clan-side" aria-labelledby="yan-heading">
<h2 id="yan-heading">燕王刘泽一支</h2>
{yan_sources}
<p>两书均记刘泽与高祖同宗，未载可接入主干的具体父祖，世系待考。</p>
<p><a href="{HAN_YAN}.html">查看燕王刘泽一支</a></p>
</aside>
</div>
<section><h2>宗室各支</h2><div class="grid">{cards}</div></section>
<section><h2>家族记录之间的连接</h2>{links}</section>
</article>"""
    (OUT / "f" / f"{HAN_OVERVIEW}.html").write_text(page(HAN_OVERVIEW, body, 1), encoding="utf-8")
    (OUT / "f" / f"{HAN_OVERVIEW_OLD}.html").write_text(f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={HAN_OVERVIEW}.html"><a href="{HAN_OVERVIEW}.html">{HAN_OVERVIEW}</a>', encoding="utf-8")


TREE_MIN = 50     # 成员多于此数的家族用竖排可折叠的世系树（shixishu.py），另存横排图供切换


def build_families(fams, people, names):
    MERMAID = ('<script type="module">import m from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";import elk from "https://cdn.jsdelivr.net/npm/@mermaid-js/layout-elk@0/dist/mermaid-layout-elk.esm.min.mjs";m.registerLayoutLoaders(elk);m.initialize({startOnLoad:false,layout:"elk",elk:{mergeEdges:false},flowchart:{curve:"linear"}});const HL=svg=>{const ed=[...svg.querySelectorAll("path[data-edge]")];svg.querySelectorAll("g.node").forEach(g=>{const id=g.id.replace(/^.*flowchart-/,"").replace(/-[0-9]+$/,"");const mine=ed.filter(p=>{const k=p.id.replace(/^.*?L_/,"L_");const t=k.replace(/_[0-9]+$/,"");return t.startsWith("L_"+id+"_")||t.endsWith("_"+id);});const on=()=>{svg.classList.add("hlon");mine.forEach(p=>p.classList.add("hl"));g.classList.add("hln");};const off=()=>{svg.classList.remove("hlon");mine.forEach(p=>p.classList.remove("hl"));g.classList.remove("hln");};g.addEventListener("mouseenter",on);g.addEventListener("mouseleave",off);g.addEventListener("click",()=>{g.classList.contains("hln")?off():(svg.querySelectorAll(".hln").forEach(x=>x.dispatchEvent(new Event("mouseleave"))),on());});});};await m.run();document.querySelectorAll(".mermaid svg").forEach(HL);</script><style>svg.hlon path[data-edge]{opacity:.12}svg.hlon path[data-edge].hl{opacity:1;stroke-width:3px!important}svg.hlon marker{opacity:1}g.node{cursor:pointer}g.node.hln rect{stroke-width:3px!important}</style>')
    # 世系图用 ELK 布局，连线为直角折线、同父子女共用总线。成员超过 30 人的大家族：世系图可缩放、拖动（滚轮/双指缩放，拖动平移，另有按钮与全屏）
    PANZOOM = (
        '<script src="https://cdn.jsdelivr.net/npm/svg-pan-zoom@3.6.1/dist/svg-pan-zoom.min.js"></script>'
        '<script type="module">import m from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";import elk from "https://cdn.jsdelivr.net/npm/@mermaid-js/layout-elk@0/dist/mermaid-layout-elk.esm.min.mjs";m.registerLayoutLoaders(elk);'
        'm.initialize({startOnLoad:false,layout:"elk",elk:{mergeEdges:false},flowchart:{curve:"linear"},maxTextSize:500000,maxEdges:5000});'
        'const HL=svg=>{const ed=[...svg.querySelectorAll("path[data-edge]")];svg.querySelectorAll("g.node").forEach(g=>{const id=g.id.replace(/^.*flowchart-/,"").replace(/-[0-9]+$/,"");const mine=ed.filter(p=>{const k=p.id.replace(/^.*?L_/,"L_");const t=k.replace(/_[0-9]+$/,"");return t.startsWith("L_"+id+"_")||t.endsWith("_"+id);});const on=()=>{svg.classList.add("hlon");mine.forEach(p=>p.classList.add("hl"));g.classList.add("hln");};const off=()=>{svg.classList.remove("hlon");mine.forEach(p=>p.classList.remove("hl"));g.classList.remove("hln");};g.addEventListener("mouseenter",on);g.addEventListener("mouseleave",off);g.addEventListener("click",()=>{g.classList.contains("hln")?off():(svg.querySelectorAll(".hln").forEach(x=>x.dispatchEvent(new Event("mouseleave"))),on());});});};const box=document.querySelector(".pz");await m.run({nodes:[box.querySelector(".mermaid")]});'
        'const svg=box.querySelector("svg");const vb=svg.viewBox.baseVal;if(vb&&vb.width){box.style.height=Math.max(360,Math.min(innerHeight*0.75,box.clientWidth*vb.height/vb.width*1.6))+"px";}svg.removeAttribute("style");svg.setAttribute("width","100%");svg.setAttribute("height","100%");'
        'HL(svg);const z=svgPanZoom(svg,{zoomEnabled:true,controlIconsEnabled:false,fit:true,center:true,minZoom:0.2,maxZoom:40,zoomScaleSensitivity:0.3,dblClickZoomEnabled:true});'
        'const B=(c,f)=>box.querySelector(c).onclick=f;B(".zin",()=>z.zoomIn());B(".zout",()=>z.zoomOut());B(".zfit",()=>{z.resize();z.fit();z.center();});'
        'B(".zfs",()=>{document.fullscreenElement?document.exitFullscreen():box.requestFullscreen();});'
        'document.addEventListener("fullscreenchange",()=>setTimeout(()=>{z.resize();z.fit();z.center();},100));'
        'let t0=null;svg.addEventListener("touchstart",e=>{if(e.touches.length==2){t0=Math.hypot(e.touches[0].clientX-e.touches[1].clientX,e.touches[0].clientY-e.touches[1].clientY);}},{passive:true});'
        'svg.addEventListener("touchmove",e=>{if(e.touches.length==2&&t0){const d=Math.hypot(e.touches[0].clientX-e.touches[1].clientX,e.touches[0].clientY-e.touches[1].clientY);z.zoomBy(d/t0);t0=d;e.preventDefault();}},{passive:false});'
        'svg.addEventListener("touchend",()=>t0=null);</script>'
        '<style>svg.hlon path[data-edge]{opacity:.12}svg.hlon path[data-edge].hl{opacity:1;stroke-width:3px!important}svg.hlon marker{opacity:1}g.node{cursor:pointer}g.node.hln rect{stroke-width:3px!important}</style><style>.pz{position:relative;height:75vh;border:1px solid var(--line);background:#fff;overflow:hidden;touch-action:none}'
        '.pz .mermaid{border:0;padding:0;height:100%;margin:0}.pz:fullscreen{height:100vh}'
        '.pzbar{position:absolute;right:8px;top:8px;z-index:2;display:flex;gap:4px}'
        '.pzbar button{font:inherit;font-size:14px;min-width:32px;padding:2px 8px;border:1px solid #bbb;background:#fafafa;border-radius:4px;cursor:pointer}'
        '.pzhint{color:#888;font-size:13px}</style>')
    from infobox import family_block
    import shixishu
    person_paths = {pid: p for pid, (p, _, _) in people.items()}
    for fp, meta, parts in fams:
        name = fp.stem
        if name == HAN_MAIN:
            meta = merged_han_meta(fams)
        mem = meta.get("成员") or []
        blk = family_block(fp, meta, person_paths, names)
        mer = re.search(r"```mermaid\n(.*?)```", blk, re.S)[1]
        big = len(mem) > 30
        tree = len(mem) > TREE_MIN and fam_era(meta.get("时代") or "")[0] != "先秦"     # 先秦国君世系代多人少，横排图仍清楚
        rows = []
        for m in sorted(mem, key=lambda m: (not str(m.get("世代", "")).isdigit(), str(m.get("世代", "")).zfill(3))):
            link = f'<a href="../p/{E(m["id"])}.html">{E(m["姓名"])}</a>' if m["id"] in people else f'{E(m["姓名"])}<span class="sub">（未立传）</span>'
            rows.append(f'<tr><td>{E(str(m.get("世代", "")))}</td><td>{link}</td><td>{E(m.get("关系", ""))}</td></tr>')
        chart = (
                 f'<p class="pzhint">成员较多，图可缩放、拖动：滚轮或双指缩放，按住拖动平移，双击放大。{"人数很多，画图需等几秒到十几秒。" if len(mem) > 300 else ""}</p>'
                 f'<div class="pz"><div class="pzbar"><button class="zin" title="放大">＋</button><button class="zout" title="缩小">－</button>'
                 f'<button class="zfit" title="复位">复位</button><button class="zfs" title="全屏">全屏</button></div>'
                 f'<pre class="mermaid">{E(mer)}</pre></div>' if big else f'<pre class="mermaid">{E(mer)}</pre>')
        if tree:
            di = {m["id"] for m in mem if m["id"] in people and people[m["id"]][1].get("身份") == "帝王"}
            th, n = shixishu.tree_html(mem, lambda i, s: f'<a href="../p/{E(i)}.html">{E(s)}</a>' if i in people else E(s), di)
            if n != len(mem):
                raise SystemExit(f"世系树人数不符：{name} 成员 {len(mem)}，树中 {n}")
            tu = f"{name}·横排图"
            (OUT / "f" / f"{tu}.html").write_text(page(tu, f'<h1>{E(name)}</h1><p><a class=qh href="{E(name)}.html">切换到世系树</a></p><h2>横排世系图</h2>' + chart, 1, index=False, extra_head=PANZOOM), encoding="utf-8")
            chart = f'<p class="pzhint">共 {len(mem)} 人。{shixishu.NOTE} <a class=qh href="{E(tu)}.html">切换到横排图</a></p>' + th + shixishu.JS
        b = [f'<article data-pagefind-body><h1>{E(name)}</h1><span hidden data-pagefind-filter="类型">家族</span>',
             f'<p class="sub">{E("秦末—东汉" if name == HAN_MAIN else meta.get("时代", ""))}</p>'
             + (f'<p>本页世系图与成员表并入{"、".join(HAN_MERGE)}，由景帝子长沙定王发一支接至光武及东汉诸帝；另有<a href="{HAN_OVERVIEW}.html">两汉刘氏宗室</a>总览。</p>' if name == HAN_MAIN else '')
             + '<h2>世系图</h2>' + chart,
             "<h2>成员</h2><table class=list><tr><th>世代</th><th>成员</th><th>关系</th></tr>" + "".join(rows) + "</table>"]
        if parts.get("main"):
            b += ["<h2>家族记载</h2>"] + [quote_html(q, 1) for q in parts["main"]]
        if meta.get("待补"):
            b.append(f'<div class="note">待补：{E(meta["待补"])}</div>')
        b.append("</article>")
        (OUT / "f" / f"{name}.html").write_text(page(name, "\n".join(b), 1, extra_head=f"<style>{shixishu.CSS}</style>" if tree else PANZOOM if big else MERMAID), encoding="utf-8")
    build_han_overview(fams, people)


# ───────────── 原文页 ─────────────
def build_yuanwen(people, fams):
    cites = collections.defaultdict(list)          # (书, 卷, 段) → [(编号, 姓名)]
    for pid, (_, meta, parts) in people.items():
        for q in parts.get("main", []) + parts.get("后世", []):
            if "h" in q:
                continue
            for k in range(q["lo"], q["hi"] + 1):
                if (pid, meta["姓名"]) not in cites[(q["book"], q["juan"], k)]:
                    cites[(q["book"], q["juan"], k)].append((pid, meta["姓名"]))
    wanted = {(p.parent.name, p.stem) for p in (ROOT / "原文").rglob("[0-9]*.md")}
    n = 0
    for book, jstem in sorted(wanted):
        juan = str(int(jstem[:3])) + jstem[3:]
        paras = next((ps for j, t, ps in juan_list(book) if j == juan), None)
        if paras is None:
            continue
        pages = {}
        pf = SOURCES / book / f"{jstem}.pages.tsv"
        if pf.exists():
            for ln in pf.read_text(encoding="utf-8").splitlines():
                k, _, v = ln.partition("\t"); pages[int(k)] = v
        title = juan_title(book, juan)
        b = [f'<article data-pagefind-body><h1>{E(book)}·卷{E(juan)}</h1><p class="sub">{E(title)}</p>',
             f'<span hidden data-pagefind-filter="类型">原文</span><span hidden data-pagefind-meta="title">{E(book)}·卷{E(juan)} {E(title)}</span>']
        in_table = False
        for k, p in enumerate(paras, 1):
            who = cites.get((book, juan, k))
            c = ('<div class="cites" data-pagefind-ignore>涉及：' + "、".join(f'<a href="../../p/{E(i)}.html">{E(nm)}</a>' for i, nm in who) + "</div>") if who else ""
            if "｜" in p:                       # 表格行：每段一行，单元格以“｜”分隔
                if not in_table:
                    b.append('<div class="tw"><table class="biao">'); in_table = True
                cells = "".join(f"<td>{E(x)}</td>" for x in p.split("｜"))
                b.append(f'<tr id="p{k}"><td class="pn">{k}</td>{cells}</tr>' + (f'<tr><td></td><td colspan=20>{c}</td></tr>' if c else ""))
                continue
            if in_table:
                b.append("</table></div>"); in_table = False
            pg = f'<span class="pg">中华本页 {E(pages[k])}</span>' if pages.get(k) else ""
            b.append(f'<div class="para" id="p{k}"><span class="pn">〔{k}〕</span>{pg}{E(p)}{c}</div>')
        if in_table:
            b.append("</table></div>")
        b.append("</article>")
        d = OUT / "y" / book
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{jstem}.html").write_text(page(f"{book}·卷{juan}", "\n".join(b), 2), encoding="utf-8")
        n += 1
    return n


# ───────────── 列表页与首页 ─────────────
BOOKS = {l.split("\t")[0]: l.split("\t")[1] for l in (ROOT / "scripts" / "books.tsv").read_text(encoding="utf-8").splitlines()
         if l and not l.startswith("#")}


def id_loc(pid):
    """SJ006-001 → ("史记", "6")"""
    m = re.match(r"([A-Z]+)(\d{3})", pid)
    return (BOOKS.get(m[1], m[1]), str(int(m[2]))) if m else ("", "")


def juan_label(pid):
    """SJ006-001 → “史记·6 秦始皇本纪第六”；分上下卷而编号不分者取上卷之名"""
    b, j = id_loc(pid)
    t = juan_title(b, j) or re.sub(r"[上中下]$", "", juan_title(b, j + "上"))
    return f"{b}·{j} {t}".strip()


def year_of(d):
    m = re.search(r"(前)?(\d+)年", str((d or {}).get("公元", "")))
    return (-int(m[2]) if m[1] else int(m[2])) if m else None


BUILT_INDEX = {}


def build_lists(people, fams, names):
    built = set(people)
    rows = []
    for pid, (path, meta, _) in people.items():
        sz = meta.get("生卒") or {}
        book, juan = id_loc(pid)
        rows.append([pid, meta["姓名"], "、".join(all_names(meta)[1:]), meta.get("时代", ""), meta.get("身份", ""), meta.get("品评", ""),
                     meta.get("品评依据类型", ""), book, juan, (sz.get("生") or {}).get("公元", "") if sz.get("生") else "",
                     (sz.get("卒") or {}).get("公元", "") if sz.get("卒") else "", year_of(sz.get("卒")) if sz.get("卒") else None, 1, "",
                     period(meta.get("时代", ""))])
    seen = set(built)
    for t in sorted((ROOT / "人物").rglob("_*人物表.tsv")):
        for ln in t.read_text(encoding="utf-8").splitlines()[1:]:
            if ln.startswith("#") or "\t" not in ln:
                continue
            c = (ln.split("\t") + [""] * 6)[:6]
            if c[0] in seen or c[0] == "—":
                continue
            seen.add(c[0])
            book, juan = id_loc(c[0])
            rows.append([c[0], c[1], c[2].replace(c[1], "").strip("、"), "", "", "", "", book, juan, "", "", None, 0, c[3], ""])
    titles = {}
    for r in rows:
        titles.setdefault(r[7], {})[r[8]] = juan_title(r[7], r[8])
    data = {"cols": ["id", "名", "别称", "时代", "身份", "品评", "依据", "书", "卷", "生", "卒", "卒年", "立传", "备注", "时期"],
            "rows": rows, "periods": [p for p in PERIODS if any(r[14] == p for r in rows)] + sorted({r[14] for r in rows} - set(PERIODS) - {""}), "titles": titles, "books": [b for b in BOOKS.values() if b in titles]}
    (OUT / "list" / "people.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    body = """<h1>人物</h1>
<div id=pf>
<div class=row><input id=q type=search placeholder="姓名、别称或编号，如：亚父、SJ006" autocomplete=off></div>
<div class=row><label>书 <select id=f-书></select></label><label>卷 <select id=f-卷></select></label><label>时代 <select id=f-时代></select></label>
<label>排序 <select id=sort><option value=juan>按卷（出场先后）</option><option value=name>按姓名</option><option value=die>按卒年</option></select></label></div>
<div class=row><span class=lab>立传</span><span class=chips id=c-立传></span></div>
<div class=row><span class=lab>品评</span><span class=chips id=c-品评></span></div>
<div class=row><span class=lab>身份</span><span class=chips id=c-身份></span></div>
<div class=row><span class=lab>依据</span><span class=chips id=c-依据></span></div>
</div>
<p class=sub id=stat>载入中……</p>
<table class="list pl"><thead><tr><th>姓名</th><th>时代</th><th>身份</th><th>品评</th><th>生卒</th><th>首见</th></tr></thead><tbody id=tb></tbody></table>
<p><button id=more hidden>显示更多</button></p>
<script src="../t2s.js"></script><script src="people.js"></script>"""
    (OUT / "list" / "index.html").write_text(page("人物", body, 1, index=False), encoding="utf-8")
    (OUT / "list" / "people.js").write_text(PEOPLE_JS, encoding="utf-8")
    BUILT_INDEX.update(data)
    for old, hash_ in (("all", ""), ("pingping", ""), ("shenfen", "")):   # 旧网址跳转
        (OUT / "list" / f"{old}.html").write_text(f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=index.html{hash_}">'
                                                  f'<a href="index.html">人物</a>', encoding="utf-8")

    groups = collections.OrderedDict((g, []) for g, _ in FAM_ERAS)
    for fp, m, _ in fams:
        name = fp.stem
        if name in HAN_BRANCHES:
            if name == HAN_MAIN:
                for g in ("西汉", "东汉"):
                    groups[g].append(((0, -1), HAN_OVERVIEW, FAM_CAT[name], family_card(HAN_OVERVIEW, f"西汉、东汉主干世系 · {len(HAN_BRANCHES) - 1} 个家族页面")))
            continue
        g, k = fam_group(name, m.get("时代") or "")
        detail = f'{m.get("时代") or ""} · {len(m.get("成员") or [])} 人'
        groups[g].append((k, name, FAM_CAT.get(name, "未分类"), family_card(name, detail)))
    tabs, panes = [], []
    for i, (g, items) in enumerate((g, v) for g, v in groups.items() if v):
        tid = f"t{i}"
        tabs.append(f'<button class=tab data-t="{tid}">{E(g)}<span class=sub> {len(items)}</span></button>')
        items = sorted(items, key=lambda x: (x[0], x[1]))
        if g == "先秦":   # 先秦再按姓分组：上古八大姓在前，其余有姓者次之，姓不详者殿后
            by = collections.defaultdict(list)
            for _, name, _, card in items:
                by[fam_xing(name)].append(card)
            order = sorted(by, key=lambda x: (XING_ORDER.index(x) if x in XING_ORDER else 50 if x != "姓不详" else 99, x))
            inner = "".join(f'<h3 class=xing>{E(x)}<span class=sub> {len(by[x])}</span></h3><div class=grid>' + "".join(by[x]) + "</div>" for x in order)
        else:   # 秦汉以后按家族类别分组（docs/家族分类.tsv），未登记者殿后
            by = collections.defaultdict(list)
            for _, _, category, card in items:
                by[category].append(card)
            order = sorted(by, key=lambda x: (FAM_CAT_ORDER.index(x) if x in FAM_CAT_ORDER else 50, x))
            inner = "".join(f'<h3 class=xing>{E(x)}<span class=sub> {len(by[x])}</span></h3><div class=grid>' + "".join(by[x]) + "</div>" for x in order)
        panes.append(f'<section class=pane id="{tid}"><h2>{E(g)}</h2>' + inner + "</section>")
    b = ["<h1>家族</h1>", '<div class=tabs>' + "".join(tabs) + "</div>"] + panes + [FAM_TABS_JS]
    (OUT / "list" / "families.html").write_text(page("家族", "\n".join(b), 1, index=False), encoding="utf-8")


# 人物筛选的“时期”：把人物“时代”字段（如“西汉文景时”“秦末楚汉之际—西汉初”）按起点归并到朝代级时期，便于筛选
# 这张表是定死的：校验（verify.py）会拒绝归不进表中任何一项的“时代”写法，新写法须先在 PERIOD_ALIAS 登记，不得让它自成一项
PERIODS = ["上古", "五帝", "夏", "商", "西周", "东周", "春秋", "战国", "秦", "秦末楚汉之际", "西汉", "新莽两汉之际", "东汉", "三国", "西晋", "东晋",
           "十六国", "南北朝", "隋", "唐", "五代十国", "北宋", "南宋", "辽", "金", "元", "明", "清", "年代未详"]
SHILIUGUO = ["十六国", "前赵", "后赵", "前燕", "后燕", "南燕", "北燕", "西燕", "前秦", "后秦", "西秦", "前凉", "后凉", "南凉", "北凉", "西凉", "成汉", "西蜀", "冉魏", "仇池"]
PERIOD_ALIAS = {"尧": "五帝", "舜": "五帝", "殷": "商", "秦末": "秦末楚汉之际", "秦汉": "秦末楚汉之际", "楚汉之际": "秦末楚汉之际",
                "汉": "西汉", "新": "新莽两汉之际", "更始": "新莽两汉之际", "两汉之际": "新莽两汉之际", "公孙述时": "新莽两汉之际",
                "建武": "东汉", "汉魏之际": "东汉", "晋": "西晋", "晋时": "年代未详", "宋": "南北朝", "刘宋": "南北朝", "南朝": "南北朝", "北朝": "南北朝", "北魏": "南北朝",
                "五代": "五代十国", "年代不详": "年代未详", **{k: "十六国" for k in SHILIUGUO}}


def period(sd):
    """“时代”字段 → PERIODS 中的一项；归不进者返回空串（校验报错）"""
    start = (sd or "").split("—")[0].strip()
    m = re.search(r"（([^）]*)）$", start)
    if m and (m.group(1) in SHILIUGUO or m.group(1) == "汉"):     # 如“东晋安帝时（西凉）”：以晋纪年而人在诸国
        return "十六国"
    for k in sorted([*PERIODS, *PERIOD_ALIAS], key=len, reverse=True):
        if start.startswith(k):
            return PERIOD_ALIAS.get(k, k)
    return ""


# 家族页分组：按家族“时代”起点所属的大时期。秦汉一段分秦、西汉、东汉三组：
# 起点在东汉末而延及三国者归三国；起点在秦而延及西汉者（汉初功臣、外戚等）归西汉；起点在西汉末、新莽而延及东汉者归东汉；两汉刘氏宗室合为一页，列在西汉、东汉两组。
FAM_ERAS = [("先秦", ("上古", "五帝", "尧", "舜", "夏", "商", "殷", "西周", "东周", "周", "春秋", "战国")),
            ("秦", ("战国末", "秦")),
            ("西汉", ("西汉", "汉", "新")),
            ("东汉", ("两汉之际", "东汉")),
            ("三国", ("三国", "魏", "蜀", "吴")),
            ("两晋南北朝", ("西晋", "东晋", "晋", "南朝", "北朝", "宋", "齐", "梁", "陈", "北魏", "东魏", "西魏", "北齐", "北周")),
            ("隋唐五代", ("隋", "唐", "五代")),
            ("宋辽金元", ("北宋", "南宋", "辽", "金", "元")),
            ("明清", ("明", "清")),
            ("其他", ())]


FAM_CAT_ORDER = ["皇室宗室", "十六国及割据诸国", "外戚", "群雄与异姓王", "开国功臣", "将相臣僚", "四夷", "士民"]
FAM_CAT = {}
FAM_SHIQI = {}     # 家族分类.tsv 第三列“时期”：秦汉以后的家族归入哪一栏，以此为准
_fc = ROOT / "docs" / "家族分类.tsv"
if _fc.exists():
    for _l in _fc.read_text(encoding="utf-8").splitlines():
        _c = _l.split("\t")
        if len(_c) >= 2 and not _l.startswith("#") and _c[0] != "家族":
            FAM_CAT[_c[0]] = _c[1]
            if len(_c) >= 3 and _c[2]:
                FAM_SHIQI[_c[0]] = _c[2]


XING_ORDER = ["姬姓", "姜姓", "姒姓", "嬴姓", "妘姓", "妫姓", "姚姓", "姞姓"]   # 上古八大姓


def fam_xing(stem):
    """家族名括注中的姓（如“周（姬姓）”→姬姓；“芈（宣太后）”→芈姓）；无则“姓不详”"""
    m = re.search(r"（(.)姓）", stem)
    if m:
        return m.group(1) + "姓"
    if stem.startswith("芈"):
        return "芈姓"
    return "姓不详"


def fam_group(stem, sd):
    """家族页所归的栏与排序键：先看分类表的“时期”，先秦家族才由“时代”推出"""
    g, k = fam_era(sd)
    if stem in FAM_SHIQI and FAM_SHIQI[stem] != g:
        g = FAM_SHIQI[stem]
        k = ([n for n, _ in FAM_ERAS].index(g), 0)
    return g, k


def fam_era(sd):
    """家族“时代”字段 → (大时期, 排序键)。取起点（“—”前），按最长前缀匹配"""
    start = sd.split("—")[0].strip()
    rest = sd[len(start):]
    best = None
    for gi, (g, keys) in enumerate(FAM_ERAS):
        for ki, k in enumerate(keys):
            if start.startswith(k) and (best is None or len(k) > best[2]):
                best = (g, (gi, ki), len(k))
    if not best:
        return ("其他", (len(FAM_ERAS), 0))
    g = best[0]
    gi = {name: i for i, (name, _) in enumerate(FAM_ERAS)}
    if g == "秦" and re.search(r"西汉|新莽|东汉", rest):
        g = "西汉"
    if g == "东汉" and start.startswith("东汉末") and "三国" in rest:   # 汉末起家、主要活动在三国者
        g = "三国"
    if g == "西汉" and (start.startswith(("西汉末", "新", "更始")) and "东汉" in rest):
        g = "东汉"
    return (g, (gi[g], best[1][1]))


FAM_TABS_JS = """<script>(function(){var bs=document.querySelectorAll('.tabs .tab'),ps=document.querySelectorAll('.pane');
function show(id){if(!document.getElementById(id))id=bs[0].dataset.t;bs.forEach(function(b){b.classList.toggle('on',b.dataset.t==id)});
ps.forEach(function(p){p.hidden=p.id!=id});}
bs.forEach(function(b){b.onclick=function(){history.replaceState(null,'','#'+b.dataset.t);show(b.dataset.t)}});
show(location.hash.slice(1));})();</script>"""


CAIDING = {}
CD_SECS = [("标记", "一、史料冲突，需拍板", "下列人物的品评依据之间互相冲突（如古今人表等级与论赞评语不一），先按优先级定了一个，请确认或改判。"),
           ("推断", "二、行事推断", "史书没有现成评语，由本项目据言行推断。推断理由与关键原文附后。"),
           ("古今人表", "三、古今人表定为圣人／小人／恶贼", "按《汉书·古今人表》九等直接映射（上上→圣人，下中→小人，下下→恶贼等）。人表等级有时与常识或本书记载不合，可改判。")]


def build_caiding(people):
    from caiding import classify
    secs = collections.defaultdict(list)
    yisi, done = [], []
    for pid, (path, meta, parts) in sorted(people.items()):
        rec = CAIDING.get(pid)
        c = classify(meta, rec)
        if c:
            secs[c].append((pid, path, meta, parts, rec))
        elif rec and rec["处理"] == "确认":
            done.append((pid, meta, rec))
        if "？" in json.dumps(meta.get("生卒") or {}, ensure_ascii=False):
            yisi.append((pid, meta))

    def card(pid, path, meta, parts, rec):
        why = rec["说明"] if rec and rec["处理"] == "待裁定" else meta.get("推断理由") or meta.get("类传") or ""
        qs = [q for q in parts.get("品评依据", []) if "h" not in q][:2]
        qh = "".join(f'<div class=q>{E(q["text"][:90])}{"……" if len(q["text"]) > 90 else ""} '
                     f'<span class=src>〔<a href="{yurl(q, 1)}">{E(cite_label(q))}</a>〕</span></div>' for q in qs)
        opts = "".join(f"<option>{x}</option>" for x in ["—", "维持", "圣人", "君子", "普通", "小人", "恶贼"])
        pg = meta.get("品评", "")
        return (f'<div class=cd data-id="{E(pid)}" data-nm="{E(meta["姓名"])}" data-pp="{E(pg)}">'
                f'<a href="../p/{E(pid)}.html"><b>{E(meta["姓名"])}</b></a> <span class=sub>{E(pid)} · {E(meta.get("身份", ""))}</span> '
                f'<span class="tag {E(pg)}">{E(pg)}</span><span class=sub>依据：{E(meta.get("品评依据类型", ""))}</span>'
                f'<select aria-label="裁定">{opts}</select>'
                f'<div class=why>{E(why)}</div>{qh}</div>')

    n = sum(len(v) for v in secs.values())
    b = [f"<h1>待裁定</h1><p>共 {n} 人的品评需要你过目。每条后面的下拉框选“维持”或改判的品评（选择保存在本浏览器中），"
         "选好后点页面底部的<b>“提交到 GitHub”</b>，会打开一个已填好汇总的新 Issue，确认提交即可（需登录 GitHub）；"
         "之后告诉 Claude “处理裁定”，它会读取 Issue、照改并关闭 Issue。也可以“复制”汇总文字直接发给 Claude。确认过的条目记在 <a href=\"https://github.com/yuanqingfei/25history/blob/main/docs/裁定.tsv\">docs/裁定.tsv</a>，"
         "以后品评若有改动会重新出现在这里。</p>"]
    for key, title, intro in CD_SECS:
        if secs[key]:
            b += [f"<h2>{title}（{len(secs[key])}）</h2><p class=sub>{intro}</p>"] + [card(*x) for x in secs[key]]
    if yisi:
        b.append(f"<h2>附：生卒存疑（{len(yisi)}）</h2><p class=sub>推算的生卒年带“？”者，供核对，不需逐条裁定。</p><div class=grid>")
        b += [f'<div class=card><a href="../p/{E(i)}.html">{E(m["姓名"])}</a> <span class=sub>'
              f'{E(((m["生卒"].get("生") or {}).get("公元") or "?"))}—{E(((m["生卒"].get("卒") or {}).get("公元") or "?"))}</span></div>' for i, m in yisi]
        b.append("</div>")
    if done:
        b.append(f"<h2>已裁定（{len(done)}）</h2><details><summary>展开</summary><table class=list><tr><th>编号</th><th>姓名</th><th>品评</th><th>说明</th><th>日期</th></tr>")
        b += [f'<tr><td>{E(i)}</td><td><a href="../p/{E(i)}.html">{E(m["姓名"])}</a></td><td>{E(r["品评"])}</td><td>{E(r["说明"])}</td><td>{E(r["日期"])}</td></tr>' for i, m, r in done]
        b.append("</table></details>")
    b.append(r"""<div id=cdbar><b>裁定汇总</b> <span class=sub id=cdn>尚未选择</span> <button id=cdgh>提交到 GitHub</button> <button id=cdcopy>复制</button> <button id=cdclear>清空</button>
<span class=sub>改判可在汇总框中某行末尾加“—— 说明”。</span>
<textarea id=cdout placeholder="在上面的下拉框中选择后，这里会出现汇总文字"></textarea></div>
<script>(function(){var K="cd-sel",sel={};try{sel=JSON.parse(localStorage.getItem(K)||"{}")}catch(e){}
function save(){try{localStorage.setItem(K,JSON.stringify(sel))}catch(e){}}
function render(){var L=[];document.querySelectorAll(".cd").forEach(function(c){var v=sel[c.dataset.id];c.classList.toggle("done",!!v);
c.querySelector("select").value=v||"—";if(v)L.push(c.dataset.id+" "+c.dataset.nm+"（现："+c.dataset.pp+"）："+(v=="维持"?"维持":"改为"+v));});
document.getElementById("cdout").value=L.length?"待裁定页裁定如下：\n"+L.join("\n"):"";document.getElementById("cdn").textContent=L.length?"已选 "+L.length+" 条":"尚未选择";}
document.querySelectorAll(".cd select").forEach(function(s){s.addEventListener("change",function(){var id=s.closest(".cd").dataset.id;
if(s.value=="—")delete sel[id];else sel[id]=s.value;save();render();});});
document.getElementById("cdcopy").onclick=function(){var t=document.getElementById("cdout");t.select();
(navigator.clipboard?navigator.clipboard.writeText(t.value):Promise.reject()).catch(function(){document.execCommand("copy")});};
document.getElementById("cdclear").onclick=function(){sel={};save();render();};
document.getElementById("cdgh").onclick=function(){var t=document.getElementById("cdout").value.trim();if(!t){alert("尚未选择任何条目");return}
var n=t.split("\n").length-1,d=new Date().toISOString().slice(0,10),base="https://github.com/yuanqingfei/25history/issues/new?title="+encodeURIComponent("裁定 "+d+"（"+n+" 条）")+"&body=";
var u=base+encodeURIComponent(t);
if(u.length>7500){var c=t.split("\n").map(function(l){return l.replace(/^(\S+) [^（：]*（现：[^）]*）/,"$1")}).join("\n");u=base+encodeURIComponent(c)}
if(u.length>7500){(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).catch(function(){});
u=base+encodeURIComponent("（条目较多，汇总已复制到剪贴板，请在此粘贴）");alert("条目较多，汇总已复制到剪贴板，请在打开的 Issue 页面中粘贴。")}
window.open(u,"_blank");};
render();})();</script>""")
    (OUT / "list" / "caiding.html").write_text(page("待裁定", "\n".join(b), 1, index=False), encoding="utf-8")
    return n


PEOPLE_JS = r"""
(function(){
var D,C={},F={"书":"","卷":"","时代":"","立传":new Set(["已立传"]),"品评":new Set(),"身份":new Set(),"依据":new Set()},Q="",SORT="juan",N=200;
var PP=["圣人","君子","普通","小人","恶贼","未评"],SF=["帝王","国王","后妃","宗室","臣属","将领","士民","妇女","四夷","方外","其他"],YJ=["类传归属","史臣论赞","史家叙评","书中人物评语","行事推断","无"];
var $=function(i){return document.getElementById(i)};
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function v(r,k){if(k=="卷")return r[C["书"]]+"|"+r[C["卷"]];if(k=="时代")return r[C["时期"]];var x=r[C[k]];return k=="立传"?(x?"已立传":"未立传"):x}
function t2(s){return (window.t2s?t2s(s):s).toLowerCase()}
function match(r,skip){
  if(Q){var h=t2(r[0]+" "+r[1]+" "+r[2]);if(h.indexOf(Q)<0)return false}
  for(var k of ["书","卷","时代"]) if(k!=skip&&F[k]&&v(r,k)!=F[k])return false;
  for(var k of ["立传","品评","身份","依据"]) if(k!=skip&&F[k].size&&!F[k].has(v(r,k)))return false;
  return true}
function counts(k){var c={};D.rows.forEach(function(r){if(match(r,k)){var x=v(r,k);c[x]=(c[x]||0)+1}});return c}
function chips(k,order){var c=counts(k),keys=order.filter(function(x){return x in c||F[k].has(x)});
  Object.keys(c).forEach(function(x){if(x&&keys.indexOf(x)<0)keys.push(x)});
  $("c-"+k).innerHTML=keys.filter(function(x){return x}).map(function(x){return '<span class="chip'+(F[k].has(x)?" on":"")+(c[x]?"":" zero")+'" data-k="'+k+'" data-v="'+esc(x)+'">'+esc(x)+"<i>"+(c[x]||0)+"</i></span>"}).join("")}
function sel(k,allLabel,opts,lab){var c=counts(k),s=$("f-"+k);
  s.innerHTML='<option value="">'+allLabel+"</option>"+opts.filter(function(o){return c[o]||F[k]==o}).map(function(o){return '<option value="'+esc(o)+'"'+(F[k]==o?" selected":"")+">"+esc(lab?lab(o):o)+"（"+(c[o]||0)+"）</option>"}).join("")}
function juanKey(r){return [D.books.indexOf(r[C["书"]]),parseInt(r[C["卷"]])||0,r[C["卷"]],r[0]]}
function cmp(a,b){for(var i=0;i<a.length;i++){if(a[i]<b[i])return -1;if(a[i]>b[i])return 1}return 0}
function render(){
  var rs=D.rows.filter(function(r){return match(r)});
  if(SORT=="name")rs.sort(function(a,b){return a[1].localeCompare(b[1],"zh")});
  else if(SORT=="die")rs.sort(function(a,b){var x=a[C["卒年"]],y=b[C["卒年"]];if(x==null)return 1;if(y==null)return -1;return x-y});
  else rs.sort(function(a,b){return cmp(juanKey(a),juanKey(b))});
  $("stat").textContent="共 "+rs.length+" 人"+(rs.length>N?"，显示前 "+N+" 人":"");
  var h=[],last="";
  rs.slice(0,N).forEach(function(r){
    var bk=r[C["书"]],jn=r[C["卷"]];
    if(SORT=="juan"&&bk+jn!=last){last=bk+jn;var t=(D.titles[bk]||{})[jn]||"";
      h.push('<tr class=gh><td colspan=6>'+esc(bk)+"·卷"+esc(jn)+" "+esc(t)+"</td></tr>")}
    var built=r[C["立传"]],nm=built?'<a href="../p/'+r[0]+'.html">'+esc(r[1])+"</a>":esc(r[1]);
    var sub=r[2]?"<small>"+esc(r[2])+"</small>":"";if(!built&&r[C["备注"]])sub+="<small>"+esc(r[C["备注"]])+"</small>";
    var pp=r[C["品评"]]?'<span class="tag '+esc(r[C["品评"]])+'">'+esc(r[C["品评"]])+"</span>":"";
    var sz=(r[C["生"]]||r[C["卒"]])?esc(r[C["生"]]||"？")+"—"+esc(r[C["卒"]]||"？"):"";
    h.push("<tr"+(built?"":" class=wl")+'><td class=nm>'+nm+sub+"</td><td>"+esc(r[C["时代"]])+"</td><td>"+esc(r[C["身份"]])+"</td><td>"+pp+"</td><td>"+sz+"</td><td>"+esc(bk)+"·"+esc(jn)+"</td></tr>")});
  $("tb").innerHTML=h.join("");$("more").hidden=rs.length<=N;
  chips("立传",["已立传","未立传"]);chips("品评",PP);chips("身份",SF);chips("依据",YJ);
  sel("书","全部书",D.books);
  var c=counts("卷"),s=$("f-卷"),seenj={},opts=[];
  D.rows.slice().sort(function(a,b){return cmp(juanKey(a),juanKey(b))}).forEach(function(r){var j=r[C["卷"]];if((!F["书"]||r[C["书"]]==F["书"])&&!seenj[r[C["书"]]+j]){seenj[r[C["书"]]+j]=1;var key=r[C["书"]]+"|"+j;if(c[key]||F["卷"]==key)opts.push([r[C["书"]],j])}});
  s.innerHTML='<option value="">全部卷</option>'+opts.map(function(o){var key=o[0]+"|"+o[1];return '<option value="'+esc(key)+'"'+(F["卷"]==key?" selected":"")+">"+(F["书"]?"":esc(o[0])+"·")+"卷"+esc(o[1])+" "+esc((D.titles[o[0]]||{})[o[1]]||"")+"（"+(c[key]||0)+"）</option>"}).join("");
  sel("时代","全部时代",D.periods);
  save()}
function save(){var p=new URLSearchParams();if(Q)p.set("q",$("q").value);["书","卷","时代"].forEach(function(k){if(F[k])p.set(k,F[k])});
  ["立传","品评","身份","依据"].forEach(function(k){if(F[k].size)p.set(k,[...F[k]].join(","))});if(SORT!="juan")p.set("sort",SORT);
  var s=p.toString();history.replaceState(null,"",s?"#"+s:location.pathname)}
function load(){var p=new URLSearchParams(location.hash.slice(1));if(p.has("q")){$("q").value=p.get("q");Q=t2(p.get("q").trim())}
  ["书","卷","时代"].forEach(function(k){F[k]=p.get(k)||""});
  ["立传","品评","身份","依据"].forEach(function(k){if(p.has(k))F[k]=new Set(p.get(k).split(",").filter(Boolean))});
  if(p.has("sort"))SORT=p.get("sort");$("sort").value=SORT}
document.addEventListener("click",function(e){var c=e.target.closest(".chip");if(!c)return;var k=c.dataset.k,x=c.dataset.v;
  if(F[k].has(x))F[k].delete(x);else F[k].add(x);N=200;render()});
$("q").addEventListener("input",function(){Q=t2(this.value.trim());N=200;render()});
["书","卷","时代"].forEach(function(k){$("f-"+k).addEventListener("change",function(){F[k]=this.value;if(k=="书")F["卷"]="";N=200;render()})});
$("sort").addEventListener("change",function(){SORT=this.value;render()});
$("more").addEventListener("click",function(){N+=500;render()});
fetch("people.json").then(function(r){return r.json()}).then(function(d){D=d;d.cols.forEach(function(c,i){C[c]=i});load();render()});
})();
"""


def build_index(people, fams, n_yuan, n_roster):
    stats = [(len(people), "已立传"), (n_roster, "人物表已收"), (len(fams), "家族"), (n_yuan, "原文卷")]
    cards = "".join(f'<div class=card><div class=big>{n}</div>{t}</div>' for n, t in stats)
    body = f"""<h1>{SITE}</h1>
<p>为二十五史（二十四史＋《清史稿》）中出现的每一个人立一篇纪传体传记：正文全部是史书原文，逐字校验，每句可点击跳到底本原文。</p>
<div id="search"></div><div class=grid>{cards}</div>
<h2>浏览</h2><p><a href="list/index.html">人物（按书卷、品评、身份、时代筛选）</a> · <a href="list/families.html">家族</a> · <a href="list/tongming.html">同名人物对照</a> · <a href="list/guanxi.html">人物关系查询</a> · <a href="list/caiding.html">待裁定</a></p>
<p class=sub>搜索支持简体、繁体、别称（如“亚父”）与正文词句；可按 类型（人物／原文／家族）、品评、身份 筛选。</p>
<link href="pagefind/pagefind-ui.css" rel="stylesheet"><script src="pagefind/pagefind-ui.js"></script><script src="t2s.js"></script>
<script>window.addEventListener('DOMContentLoaded',()=>{{new PagefindUI({{element:"#search",showSubResults:true,
processTerm:t=>t2s(t),translations:{{placeholder:"输入人名、别称或词句，如：亚父、项伯、鸿门",zero_results:"没有找到“[SEARCH_TERM]”",
many_results:"找到 [COUNT] 条结果",one_result:"找到 1 条结果",filters_label:"筛选",load_more:"更多结果",search_label:"搜索"}}}});}});</script>"""
    (OUT / "index.html").write_text(page(SITE, body, 0, index=False), encoding="utf-8")


def build_about():
    body = f"""<h1>说明</h1>
<h2>原则</h2><ul class=plain><li>传记正文只用二十五史原文，由程序逐字核对底本；AI 只负责找、选、排，不负责写。</li>
<li>品评分圣人、君子、普通、小人、恶贼五类，按修史者当时的价值观：类传归属优先，其次史臣论赞、史家叙评、书中人物评语，最后才是本项目据言行所作推断（必附理由）。“圣人”必须有史书明文（如《汉书·古今人表》列为“上上·圣人”者），不作推断。</li>
<li>众评：品评依据为“行事推断”或“无”的人物开放读者投票（史有明文者锁定）。用 GitHub 账号登录（注册满 30 天），每人每条一票，可改投、撤票，所投公开可查。至少 20 票且一项过半即为定评，直接作为该人物的品评，原品评作为“史评”并列显示；票数每日回写到仓库 docs/众评.tsv。</li>
<li>生卒以公元纪年；推算而不确定者加“？”，并说明依据。秦及汉初以十月为岁首。</li>
<li>生平时间轴由程序从引文中取出：只收原文写明年份，或本纪、年表中可以承接上文年份的事，换算为公元年；没有年份的不收，也不推测。汉初以十月为岁首，仍按原纪年换算，岁首几个月可能差一年。</li>
<li>人物编号永久不变，网址可放心引用。</li></ul>
<h2>底本</h2><p>多数史书用 TLS（Thesaurus Linguae Sericae）据中华书局点校本整理的文本；周书、宋史、明史、清史稿及若干缺卷用维基文库。均为繁体，自动转为简体工作文本。授权 CC BY-SA 4.0。详见仓库
<a href="https://github.com/yuanqingfei/25history/blob/main/docs/底本说明.md">底本说明</a> 与
<a href="https://github.com/yuanqingfei/25history/blob/main/docs/编写规范.md">编写规范</a>。</p>
<h2>数据接口与 AI 查询</h2><p>本站数据另以 JSON 提供，程序和 AI 可直接读取：<a href="api/index.json">api/index.json</a>（说明与字段含义）、
<a href="api/people.json">api/people.json</a>（人物索引）、<code>api/p/编号.json</code>（人物，含原文与定位符）、<code>api/y/书/卷.json</code>（原文分段）、<code>api/f/家族.json</code>。</p>
<p>写给 AI 的用法说明见 <a href="llms.txt">llms.txt</a>。数据授权 CC BY-SA 4.0，转用请注明“二十五史人物传”。</p>"""
    (OUT / "about.html").write_text(page("说明", body, 0, index=False), encoding="utf-8")


def build_t2s():
    """浏览器端查询词繁转简：单字对照表"""
    c = opencc.OpenCC("t2s")
    import unicodedata
    m = {}
    for cp in range(0x3400, 0x9FFF + 1):
        ch = chr(cp); s = c.convert(ch)
        if s != ch and len(s) == 1:
            m[ch] = s
    js = "var T2S=" + json.dumps("".join(k + v for k, v in m.items()), ensure_ascii=False) + ";" \
         "var T2SM=(function(){var o={},A=Array.from(T2S);for(var i=0;i<A.length;i+=2)o[A[i]]=A[i+1];return o})();" \
         "function t2s(t){return Array.from(t).map(function(c){return T2SM[c]||c}).join('')}"
    (OUT / "t2s.js").write_text(js, encoding="utf-8")


VOTE_API = ""


def build_jiu():
    """旧编号、旧家族名（docs/旧编号.tsv）的网页跳到新页，旧接口写明去处。在 build_api 之后调用。"""
    n = 0
    for ln in (ROOT / "docs" / "旧编号.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        k, old, new = ln.split("\t")[:3]
        d = "p" if k == "人物" else "f"
        (OUT / d / f"{old}.html").write_text(f'<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url={E(new)}.html">'
                                             f'<a href="{E(new)}.html">已移至 {E(new)}</a>', encoding="utf-8")
        (OUT / "api" / d / f"{old}.json").write_text(json.dumps({"id" if d == "p" else "name": old, "moved_to": new, "url": f"https://yuanqingfei.github.io/25history/{d}/{new}.html"}, ensure_ascii=False), encoding="utf-8")
        n += 1
    return n


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    for d in ("p", "f", "y", "list"):
        (OUT / d).mkdir(parents=True)
    (OUT / "style.css").write_text(CSS, encoding="utf-8")
    (OUT / ".nojekyll").write_text("")
    people = {}
    for p in sorted((ROOT / "人物").rglob("*.md")):
        if p.name.startswith("_"):
            continue
        meta, body = read_doc(p)
        people[meta["id"]] = (p, meta, parse_body(body))
    fams = []
    for p in sorted((ROOT / "家族").glob("*.md")):
        meta, body = read_doc(p)
        fams.append((p, meta, parse_body(body)))
    fam_of = collections.defaultdict(list)
    for fp, m, _ in fams:
        for x in m.get("成员") or []:
            fam_of[x["id"]].append(fp.stem)
    import zhongping
    zhongping.apply(people)
    global VOTE_API
    VOTE_API = zhongping.api_url()
    shutil.copy(ROOT / "scripts" / "vote.js", OUT / "vote.js")
    names = roster()
    from caiding import load as load_caiding
    CAIDING.update(load_caiding())
    build_people(people, fam_of)
    build_families(fams, people, names)
    n_yuan = build_yuanwen(people, fams)
    build_lists(people, fams, names)
    n_gx = guanxi.build(OUT, people, fams, page, same={i: tongming.brief(*people[i][:2]) for ids in tongming_groups(people).values() for i in ids})
    print(f"关系查询：{n_gx[1]} 人 {n_gx[0]} 条亲属记录")
    n_tm = tongming.build(OUT, people, tongming_groups(people), juan_label, period, page)
    print(f"生平时间轴：{len(TL)} 人，{sum(TL)} 个年份")
    print(f"同名对照：{n_tm[0]} 组 {n_tm[1]} 人")
    n_cd = build_caiding(people)
    build_index(people, fams, n_yuan, len(names))
    build_about()
    build_t2s()
    import build_api
    juans = {(p.parent.name, str(int(p.stem[:3])) + p.stem[3:]) for p in (ROOT / "原文").rglob("[0-9]*.md")}
    n_api = build_api.build(OUT, people, fams, juans, BUILT_INDEX, CAIDING, yurl, juan_title, juan_file,
                            lambda b, j: next((ps for jj, t, ps in juan_list(b) if jj == j), None))
    print(f"旧网址跳转：{build_jiu()} 个")
    open_ids = sorted(pid for pid, (_, m, _) in people.items() if m.get("_开放投票"))
    (OUT / "api" / "vote_open.json").write_text(json.dumps(open_ids, ensure_ascii=False), encoding="utf-8")
    print(f"数据接口：api/ 人物 {len(people)}、原文 {n_api} 卷；开放众评 {len(open_ids)} 人")
    print(f"网站：待裁定 {n_cd} 人；人物 {len(people)} 页，家族 {len(fams)} 页，原文 {n_yuan} 卷 → _site/")


if __name__ == "__main__":
    main()
