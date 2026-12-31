"""同名人物对照：姓名（去括注）相同者归为一组。供 build_site.py 用。

  list/tongming.html   对照页，可按姓名、时代、备注搜索，#姓名 直达某一组
  人物页                 姓名之下列出同名者
"""
import collections
import html
import json
import re

E = html.escape
KINDS = ["同姓名", "只知姓氏", "只存单名", "称号官号"]
HAO = re.compile(r"(公主|君|君女|夫人|大夫|都尉|单于|阏氏|先生|后|美人|贵人|婕妤|公|侯|王|将军)$")


# 无卒年者按“时代”所称帝世估一约数，只供组内排序，不显示
REIGN = {"西汉": "初-200 高-200 惠-190 吕-183 文-165 景-148 武-110 昭-80 宣-60 元-40 成-20 哀-3 平3 末5",
         "东汉": "初35 光40 明65 章82 和97 安115 顺135 桓155 灵178 献205 末205",
         "西晋": "初270 武275 惠298 怀310 愍315 末315",
         "东晋": "初320 元320 明324 成333 康343 穆352 哀363 废368 简371 孝385 安408 末415"}
REIGN = {k: {x[0]: int(x[1:]) for x in v.split()} for k, v in REIGN.items()}


def near(period, sd):
    for c in sd.replace(period, "", 1):
        if c in REIGN.get(period, {}):
            return REIGN[period][c]
    return 9999


def base(name):
    return re.sub(r"（.*", "", name)


def kind(name, metas):
    if name.endswith("氏") and "阏氏" not in name:
        return "只知姓氏"
    if len(name) == 1:
        return "只存单名"
    if any(m.get("无名") for m in metas) or len(name) > 2 and HAO.search(name):
        return "称号官号"
    return "同姓名"


def label(path, meta):
    """文件名的括注即区别所在"""
    m = re.search(r"（(.*)）$", path.stem)
    return m[1] if m else ""


def groups(people, order):
    """→ {姓名: [编号…]}，两人以上者；组内按时期先后。order: 编号 → 排序键"""
    g = collections.defaultdict(list)
    for pid, (_, meta, _) in people.items():
        g[base(meta["姓名"])].append(pid)
    return {k: sorted(v, key=order) for k, v in g.items() if len(v) > 1}


def brief(path, meta, n=34):
    """一人的简短说明：时代，备注首句"""
    b = re.split(r"[；。]", str(meta.get("备注") or ""))[0].strip()
    b = b if len(b) <= n else b[:n] + "…"
    return "，".join(x for x in (meta.get("时代") or "", b or label(path, meta)) if x)


def person_note(pid, people, group):
    """人物页姓名下的提示"""
    name = base(people[pid][1]["姓名"])
    rest = [i for i in group if i != pid]
    a = f'<a href="../list/tongming.html#{E(name)}">'
    if kind(name, [people[i][1] for i in group]) == "只知姓氏":
        return f'<p class=sub data-pagefind-ignore>史书只记姓氏，同称“{E(name)}”者另有 {len(rest)} 人（{a}对照</a>）</p>'
    if len(rest) > 4:
        return f'<p class=sub data-pagefind-ignore>同名者另有 {len(rest)} 人，{a}看对照</a></p>'
    li = "".join(f'<li><a href="{E(i)}.html">{E(people[i][0].stem)}</a>：{E(brief(*people[i][:2]))}</li>' for i in rest)
    return f'<div class=note data-pagefind-ignore>同名者另有 {len(rest)} 人（{a}对照</a>）<ul class=plain style="margin:2px 0">{li}</ul></div>'


def build(out, people, gs, first, period, page):
    rows = []
    for name, ids in gs.items():
        ps = []
        for i in ids:
            path, meta, _ = people[i]
            sz = meta.get("生卒") or {}
            y = [((sz.get(k) or {}).get("公元") or "") for k in ("生", "卒")]
            bz = str(meta.get("备注") or "")
            ps.append([i, path.stem, meta.get("时代") or "", meta.get("身份") or "", bz if len(bz) <= 90 else bz[:90] + "…",
                       f"{y[0] or '？'}—{y[1] or '？'}" if any(y) else "", first(i), period(meta.get("时代", ""))])
        rows.append([name, KINDS.index(kind(name, [people[i][1] for i in ids])), ps])
    rows.sort(key=lambda r: -len(r[2]))
    (out / "list" / "tongming.json").write_text(json.dumps({"kinds": KINDS, "rows": rows}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    n = sum(len(r[2]) for r in rows)
    body = f"""<h1>同名人物对照</h1>
<p>五史中姓名相同而各有其人的，共 {len(rows)} 组、{n} 人。每组按时代先后排列，写明各是谁、哪朝人、首见于哪一卷。</p>
<div id=pf>
<div class=row><input id=q type=search placeholder="姓名、时代或事迹，如：召平、绿林、梁孝王" autocomplete=off></div>
<div class=row><span class=lab>类别</span><span id=kinds></span></div>
<div class=row><label>排序 <select id=sort><option value=n>按人数</option><option value=name>按姓名</option></select></label></div>
</div>
<p class=sub id=stat>载入中……</p><div id=gs></div><p><button id=more hidden>显示更多</button></p>
<style>.tm{{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:10px 14px;margin:0 0 12px}}.tm h2{{margin:0 0 4px;border:0;font-size:19px}}.tm h2 small{{font-size:14px;color:var(--muted);font-weight:400}}.tm ol{{margin:0;padding-left:1.6em}}.tm li{{margin:6px 0;line-height:1.6;font-size:16px}}.tm li small{{color:var(--muted);font-size:14px}}.tm .bz{{display:block;font-size:15px;color:#555}}</style>
<script src="../t2s.js"></script><script>{JS}</script>"""
    (out / "list" / "tongming.html").write_text(page("同名人物对照", body, 1, index=False), encoding="utf-8")
    return len(rows), n


JS = r"""(function(){
var D,Q="",K=0,SORT="n",N=40,ONE="";
var $=function(i){return document.getElementById(i)};
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function t2(s){return (window.t2s?t2s(s):s).toLowerCase()}
function hit(r){if(ONE)return r[0]==ONE;if(!Q)return true;
  return t2(r[0]).indexOf(Q)>=0||r[2].some(function(p){return t2(p.slice(0,5).join(" ")).indexOf(Q)>=0})}
function render(){
  var all=D.rows.filter(hit),c={};all.forEach(function(r){c[r[1]]=(c[r[1]]||0)+1});
  $("kinds").innerHTML=D.kinds.map(function(k,i){return '<span class="chip'+(K==i&&!Q&&!ONE?" on":"")+(c[i]?"":" zero")+'" data-k="'+i+'">'+k+"<i>"+(c[i]||0)+"</i></span> "}).join("");
  var rs=Q||ONE?all:all.filter(function(r){return r[1]==K});
  if(SORT=="name")rs=rs.slice().sort(function(a,b){return a[0].localeCompare(b[0],"zh")});
  if(Q)rs=rs.slice().sort(function(a,b){return (t2(b[0])==Q)-(t2(a[0])==Q)});
  $("stat").innerHTML=ONE?(rs.length?"":"没有“"+esc(ONE)+"”这一组。")+'<a href="#" id=all>看全部同名者</a>':"共 "+rs.length+" 组"+(rs.length>N?"，显示前 "+N+" 组":"");
  $("gs").innerHTML=rs.slice(0,N).map(function(r){
    return '<section class=tm><h2>'+esc(r[0])+" <small>"+r[2].length+" 人</small></h2><ol>"+r[2].map(function(p){
      return '<li><a href="../p/'+p[0]+'.html">'+esc(p[1])+"</a> <small>"+[p[2],p[3],p[5],"首见"+p[6]].filter(Boolean).map(esc).join(" · ")+"</small>"+(p[4]?'<span class=bz>'+esc(p[4])+"</span>":"")+"</li>"}).join("")+"</ol></section>"}).join("");
  $("more").hidden=rs.length<=N}
function load(){ONE=decodeURIComponent(location.hash.slice(1));if(ONE){Q="";$("q").value=""}N=40;render();window.scrollTo(0,0)}
function clear(){ONE="";history.replaceState(null,"",location.pathname)}
$("q").addEventListener("input",function(){clear();Q=t2(this.value.trim());N=40;render()});
$("sort").addEventListener("change",function(){SORT=this.value;render()});
$("more").addEventListener("click",function(){N+=100;render()});
document.addEventListener("click",function(e){var c=e.target.closest(".chip");if(c){clear();Q="";$("q").value="";K=+c.dataset.k;N=40;render()}
  if(e.target.id=="all"){e.preventDefault();clear();render()}});
window.addEventListener("hashchange",load);
fetch("tongming.json").then(function(r){return r.json()}).then(function(d){D=d;load()});
})();"""
