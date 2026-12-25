"""大家族（多于 50 人）的世系树：竖排、可折叠，取代 mermaid 横排图。
父子以缩进和短线相承；妻写在夫的同一行；子女后注母；隔代、推断、出继而生父不详者用虚线；无从挂靠者列在末尾。
用法（单页预览）：python3 scripts/shixishu.py 家族名 输出.html"""
import html, json, re, sys
from pathlib import Path
E = lambda s: html.escape(str(s or ""))
ANC = re.compile(r"^(父|养父|祖父|曾祖|高祖|族祖|远祖|始祖|先祖|.{1,2}世祖|舅（夫之父）|岳父)")   # 系于其人之下
SIB = re.compile(r"^(庶?兄|庶?弟|姊|妹)")                 # 兄弟姊妹：系于其人之父
SHU = re.compile(r"^(伯父|叔父|季父|伯叔父)")            # 伯叔父：系于其人之父（隔一代）
FU = re.compile(r"^(夫|幸$|皇后$)")
SI = ("嗣父", "嗣祖", "嗣曾祖")
GROUP = 5     # 主干各代的旁支多于此数时并为一行收起


def build(mem):
    ids = {m["id"]: m for m in mem}
    R = lambda m: [(r["关系"], r["对象"]) for r in m.get("其他关系") or [] if r.get("对象") in ids]
    wives, inline = {}, set()
    for m in mem:
        hs = [o for k, o in R(m) if re.match("夫|幸$", k)] or list(dict.fromkeys(c["父"] for c in mem if c.get("母") == m["id"] and c.get("父") in ids))
        if hs and m.get("父") not in ids:
            inline.add(m["id"])
            for h in hs:
                wives.setdefault(h, []).append(m["id"])
        for k, o in R(m):
            if k in ("妻", "皇后") and m.get("父") not in ids and ids[o].get("父") in ids:      # 夫婿，写在公主、女儿的同一行
                wives.setdefault(o, []).append(m["id"]); inline.add(m["id"])
            elif k == "妻" and ids[o].get("父") not in ids and o not in wives.get(m["id"], []):
                wives.setdefault(m["id"], []).append(o); inline.add(o)
    husband = {w: h for h, ws in reversed(list(wives.items())) for w in ws}
    par, dash = {}, {}
    for m in mem:
        i = m["id"]
        if i in inline:
            continue
        if m.get("父") in ids:
            par[i] = m["父"]; continue
        if m.get("母") in ids:
            par[i] = husband.get(m["母"], m["母"]); dash[i] = "系于母"; continue
        a = next(((k, o) for k, o in R(m) if ANC.match(k)), None) or next(((k, o) for k, o in R(m) if k in SI), None)
        if a:
            par[i] = a[1]; dash[i] = f"{a[0]} {ids[a[1]]['姓名']}"
    # 只记兄弟、伯叔者：其人之父已知，则系于其父（虚线）；父未载，则与其人并为“兄弟，父未载”一组
    back = {}
    for m in mem:
        for k, o in R(m):
            if SIB.match(k):
                back.setdefault(o, []).append((k, m["id"]))
    grp = {}
    for _ in range(4):
        for m in mem:
            i = m["id"]
            if i in par or i in inline:
                continue
            c = [(k, o, f"{k} {ids[o]['姓名']}") for k, o in R(m) if SIB.match(k) or SHU.match(k)] + [(k, o, f"{ids[o]['姓名']}之{k}") for k, o in back.get(i, [])]
            c = [x for x in c if x[1] not in inline]
            for k, o, t in c:
                if o in par and (par[o] not in ids or not dash.get(o) or re.search("^庶?[兄弟姊妹]|之庶?[兄弟姊妹]$|世祖|^[曾高远始先]?祖", dash[o])) and par[o] != i:
                    par[i], dash[i] = par[o], t; break
    for m in mem:            # 父皆未载的兄弟
        i = m["id"]
        if i in par or i in inline:
            continue
        for k, o in R(m):
            if (SIB.match(k) or SHU.match(k)) and o not in par and o not in inline and o != i:
                a, b = grp.get(i), grp.get(o); g = b or a or [o]
                if a and b and a is not b:
                    b += [x for x in a if x not in b]
                    for x in a: grp[x] = b
                for x in (o, i):
                    if x not in g: g.append(x)
                    grp[x] = g
                dash[i] = f"{k} {ids[o]['姓名']}"
    for g in {id(g): g for g in grp.values()}.values():
        v = "V" + g[0]; ids = {**ids, v: {"id": v, "姓名": ""}}
        for x in g:
            par[x] = v
    for i in par:            # 父（或系属之人）是写在同一行的配偶：系于所在的那一行
        while par[i] in inline:
            par[i] = husband[par[i]]
    for i in list(par):      # 防环
        seen, x = {i}, par.get(i)
        while x:
            if x in seen:
                del par[i]; break
            seen.add(x); x = par.get(x)
    R = lambda m: [(r["关系"], r["对象"]) for r in m.get("其他关系") or [] if r.get("对象") in ids]
    kids = {}
    for m in mem:
        if m["id"] in par:
            kids.setdefault(par[m["id"]], []).append(m["id"])
    roots = [i for i in ids if i not in par and i not in inline]
    return ids, R, wives, par, dash, kids, roots


def tree_html(mem, link, di):
    """link(编号, 姓名) → 人名的 HTML；di：帝王编号集合"""
    ids, R, wives, par, dash, kids, roots = build(mem)
    heirs = {}
    for m in mem:
        for k, o in R(m):
            if k in SI and par.get(m["id"]) != o:
                heirs.setdefault(o, []).append((k, m["id"]))
    size = {}
    def cnt(i):
        size[i] = sum(1 + cnt(k) for k in kids.get(i, [])); return size[i]
    for r in roots:
        cnt(r)
    trunk = set()
    for i in di:
        while i in ids and i not in trunk:
            trunk.add(i); i = par.get(i)
    if not trunk and roots:      # 无帝王之家：取后裔最多的一支为主干
        i = max(roots, key=size.get)
        while i:
            trunk.add(i); i = max(kids.get(i, []), key=size.get, default=None)
    nm = lambda i: link(i, ids[i]["姓名"])
    def short(w, h):      # 妻名括注只为区别同名而设者（夫名、某某妻、某帝），在夫名同行时省去
        n = ids[w]["姓名"]; x = re.search(r"（(.*)）$", n); hn = ids[h]["姓名"].split("（")[0]
        return link(w, n[:x.start()] if x and "皇后" not in n and "太后" not in n and (hn in x[1] or re.search("妻$|妃$|帝$", x[1])) else n)
    def row(i):
        m = ids[i]
        if i.startswith("V"):
            return f'<span class=xu>{E("、".join(ids[k]["姓名"].split("（")[0] for k in kids[i][:3]))}{"等" if len(kids[i]) > 3 else ""}兄弟叔侄（父未载）</span><span class=n>{size[i]} 人</span>'
        s = f'<span class="nm{" di" if i in di else ""}" data-i="{E(i)}">{nm(i)}</span>'
        gx = m.get("关系") or ""
        if m.get("父") in ids:
            f = ids[m["父"]]["姓名"].split("（")[0]
            gx = re.sub(rf"^{re.escape(f)}之子(，|$)|^晋武帝之子$", "", gx)
        if gx:
            s += f'<span class=gx>{E(gx)}</span>'
        if m.get("父") in ids and par.get(i) != m["父"]:
            s += f'<span class=mu>父 {nm(m["父"])}</span>'
        if m.get("母") in ids and par.get(i) != m["母"]:
            s += f'<span class=mu>母 {nm(m["母"])}</span>'
        if i in dash:
            s += f'<span class=xu>{E(dash[i])}</span>'
        for k, o in R(m):
            if k in SI and par.get(i) != o:
                s += f'<span class=si>出继，{E(k)} {nm(o)}</span>'
        for k, o in heirs.get(i, []):
            s += f'<span class=si>{ {"嗣父": "嗣子", "嗣祖": "嗣孙"}.get(k, "嗣曾孙")} {nm(o)}</span>'
        if wives.get(i):
            s += f'<span class=qi>{"夫" if any(k in ("妻", "皇后") for k, _ in R(ids[wives[i][0]])) and ids[i].get("父") in ids else "妻"} ' + "、".join(f'<span data-i="{E(w)}" title="{E(ids[w].get("关系"))}">{short(w, i)}</span>' for w in wives[i]) + "</span>"
        if size.get(i):
            s += f'<span class=n>后裔 {size[i]} 人</span>'
        return s
    def node(i):
        c = kids.get(i, []); cls = " class=xuxian" if i in dash else ""
        if not c:
            return f"<li{cls}><div class=r>{row(i)}</div></li>"
        on = [k for k in c if k in trunk]; off = [k for k in c if k not in trunk]
        if i in trunk and on and len(off) > GROUP:
            inner = "".join(map(node, on)) + f'<li><details class=grp><summary>其余子女 {len(off)} 人（连同后裔共 {sum(1 + size[k] for k in off)} 人）</summary><ul>' + "".join(map(node, off)) + "</ul></details></li>"
        else:
            inner = "".join(map(node, c))
        op = " open" if any(k in trunk for k in c) else ""
        return f'<li{cls}><details{op}{" data-t" if op else ""}><summary class=r>{row(i)}</summary><ul>{inner}</ul></details></li>'
    pang = lambda r: any(re.match("从|族|兄|弟|叔|伯|舅", k) for k, _ in R(ids[r]))
    main = [r for r in roots if size[r] and r in trunk or size[r] >= 3 and not pang(r)]; rest = [r for r in roots if r not in main]
    for r in rest:
        o = next(((k, x) for k, x in R(ids[r])), None)
        if r.startswith("V"):
            continue
        dash.setdefault(r, f"{o[0]} {ids[o[1]]['姓名']}" if o else "世系未详")
    h = '<div class=sx><div class=sxb><input type=search placeholder="查人：输入姓名" aria-label="查人"><button data-a=zg>主干</button><button data-a=kai>全部展开</button><button data-a=shou>全部收起</button><span class=msg role=status></span></div>'
    h += "<ul class=top>" + "".join(map(node, main)) + "</ul>"
    if rest:
        h += f"<h3>世系不详、不能接入主图者（{sum(1 + size[r] - r.startswith('V') for r in rest)} 人）</h3><ul class=top>" + "".join(map(node, rest)) + "</ul>"
    return h + "</div>", len(set(re.findall(r'data-i="([^"]+)"', h)) & set(ids))


CSS = """
.sx{line-height:1.7}.sx details{margin:0;padding:0;border:0;background:none}.sx summary{font-size:inherit;color:inherit;margin:0;padding:0}.sx li{margin:0}.sxb{display:flex;flex-wrap:wrap;gap:8px;align-items:center;position:sticky;top:0;background:#fbf8f2;padding:10px 0;z-index:2;border-bottom:1px solid #e5dcc8}
.sxb input,.sxb button{font:inherit;font-size:15px;padding:4px 12px;border:1px solid #cbbfa5;border-radius:6px;background:#fff;color:#222}.sxb input{min-width:12em}.sxb button{cursor:pointer}.sxb button:hover{background:#f3ecdc}
.sx .msg{color:#8a6d3b;font-size:14px}.sx ul{list-style:none;margin:0;padding:0 0 0 11px}.sx ul.top{padding:8px 0 0}
.sx li{position:relative;padding-left:20px}.sx ul.top>li{padding-left:0}.sx .n{white-space:nowrap}
.sx ul:not(.top)>li::before{content:"";position:absolute;left:0;top:0;height:1.15em;width:15px;border-left:1.5px solid #b9a98a;border-bottom:1.5px solid #b9a98a}
.sx ul:not(.top)>li:not(:last-child)::after{content:"";position:absolute;left:0;top:0;bottom:0;border-left:1.5px solid #b9a98a}
.sx ul:not(.top)>li.xuxian::before{border-bottom-style:dashed}
.sx summary{cursor:pointer;list-style:none}.sx summary::-webkit-details-marker{display:none}
.sx summary::before{content:"▸";display:inline-block;width:1.1em;color:#9a3b1f}.sx details[open]>summary::before{content:"▾"}.sx div.r{padding-left:1.1em}
.sx summary:hover{background:#f6f0e2}.sx .r>span{margin-right:.7em}.sx .nm{font-weight:600;font-size:17px}.sx .nm.di{background:#fde68a;border-radius:4px;padding:0 5px}
.sx .gx{color:#444;font-size:15px}.sx .mu{color:#a83a5c;font-size:14px}.sx .qi{color:#a83a5c;font-size:14px}.sx .si,.sx .xu{color:#6b5d86;font-size:14px}.sx .n{color:#857a66;font-size:13px}
.sx .grp>summary{color:#6b6250;font-size:15px}.sx .hit>.r,.sx .hit>details>.r{background:#fff1b8}.sx .path>details>summary{background:#fbf3d9}.sx .zhong{outline:2px solid #b45309;border-radius:4px}
.sx a{color:#8b2f14;text-decoration:none}.sx a:hover{text-decoration:underline}.sx .mu a,.sx .qi a{color:inherit}.sx summary:focus-visible,.sx a:focus-visible{outline:2px solid #b45309}
@media(max-width:600px){.sx ul{padding-left:3px}.sx li{padding-left:8px}.sx ul:not(.top)>li::before{width:7px}.sx .r>span{overflow-wrap:anywhere}}
"""
JS = """<script>document.querySelectorAll('.sx').forEach(function(b){var q=b.querySelector('input'),msg=b.querySelector('.msg'),last='',k=0;
function clr(){b.querySelectorAll('.hit,.path,.zhong').forEach(function(e){e.classList.remove('hit','path','zhong')});msg.textContent=''}
b.querySelectorAll('button').forEach(function(t){t.onclick=function(){clr();q.value='';last='';var a=t.dataset.a;b.querySelectorAll('details').forEach(function(d){d.open=a=='kai'||(a=='zg'&&d.hasAttribute('data-t'))})}});
function find(){var s=q.value.trim();if(!s){clr();last='';return}k=s==last?k+1:0;last=s;clr();
var L=[...b.querySelectorAll('[data-i]')].filter(function(e){return e.textContent.indexOf(s)>=0});L.sort(function(x,y){return (y.textContent==s)-(x.textContent==s)});
if(!L.length){msg.textContent='本家族没有找到“'+s+'”';return}var e=L[k%L.length];e.classList.add('zhong');
var li=e.closest('li');li.classList.add('hit');for(var p=li.parentElement;p&&p!=b;p=p.parentElement){if(p.tagName=='DETAILS')p.open=true;if(p.tagName=='LI')p.classList.add('path')}
msg.textContent='第 '+(k%L.length+1)+' / '+L.length+' 个'+(L.length>1?'，再按回车看下一个':'');e.scrollIntoView({block:'center'})}
q.addEventListener('keydown',function(e){if(e.key=='Enter'){e.preventDefault();find()}});q.addEventListener('change',function(){if(q.value.trim()!=last)find()});});</script>"""
NOTE = "点 ▸ 展开、▾ 收起；点人名进传记。金底为帝王；竖线、短横线为父子相承，短横为虚线者是隔代、推断或出继而生父不详。"

if __name__ == "__main__":
    import infobox
    R = Path(__file__).resolve().parents[1]; name, out = sys.argv[1:3]
    meta = infobox.load_meta(R / "家族" / f"{name}.md"); mem = meta["成员"]; pf = infobox.person_files()
    di = {m["id"] for m in mem if m["id"] in pf and infobox.load_meta(pf[m["id"]]).get("身份") == "帝王"}
    U = "https://yuanqingfei.me/25history/"
    t, n = tree_html(mem, lambda i, s: f'<a href="{U}p/{E(i)}.html" target="_blank" rel="noopener">{E(s)}</a>' if i in pf else E(s), di)
    assert n == len(mem), (n, len(mem))
    Path(out).write_text(f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(name)}世系树（样例）</title>
<style>body{{font-family:"Noto Serif SC","Source Han Serif SC","Songti SC",SimSun,serif;background:#fcf9f2;color:#222;max-width:1100px;margin:0 auto;padding:20px 16px 60px;font-size:17px}}h1{{font-size:26px;margin:0 0 6px}}h3{{font-size:18px}}p{{color:#6b6250;font-size:15px;margin:0 0 8px}}{CSS}</style></head>
<body><h1>{E(name)}</h1><p>{E(meta["时代"])}，{len(mem)} 人。{NOTE}</p>{t}{JS}</body></html>''', encoding="utf-8")
    print(len(mem), "人，帝王", len(di))
