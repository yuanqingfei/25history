"""两书对读：同一个人在两部史书里的段落左右并列，标出相同文字。供 build_site.py 用。

  list/duidu.html#编号[,左书,右书]

段落取自该人传记的引文（正文、后世、互见、品评依据），由网页读 api/p、api/y 现取现比，不另存数据。
"""


def books(parts):
    """该人引文所涉的书（按出现次序），两部以上才能对读"""
    return list(dict.fromkeys(q["book"] for k in ("main", "后世", "互见", "品评依据") for q in parts.get(k, []) if "h" not in q))


def build(out, page):
    body = f"""<h1>两书对读</h1>
<p>选一个人，把两部史书里写到此人的段落左右并列。<span class=same>黄底</span>是两栏相同的文字（连续五字以上，不计标点），
<span class=cited>下划线</span>是此人传记引用的部分。点一段，另一栏会跳到文字最接近的段落。</p>
<div class=pick><label for=q>人物</label><input id=q type=search autocomplete=off placeholder="姓名，如：项籍"><div class=sug id=s></div></div>
<div id=out></div>
<style>{CSS}</style>
<script src="../t2s.js"></script><script>{JS}</script>"""
    (out / "list" / "duidu.html").write_text(page("两书对读", body, 1, index=False), encoding="utf-8")


CSS = """main{max-width:1280px}.pick{position:relative;max-width:420px;margin:12px 0}.pick label{display:block;font-size:14px;color:var(--muted)}
.pick input{width:100%;font:inherit;font-size:17px;padding:6px 10px;border:1px solid var(--line);border-radius:6px;background:#fff;box-sizing:border-box}
.sug{position:absolute;z-index:9;left:0;right:0;top:100%;background:#fff;border:1px solid var(--line);border-radius:6px;max-height:340px;overflow:auto;box-shadow:0 4px 14px rgba(0,0,0,.12)}.sug:empty{display:none}
.sug div{padding:6px 10px;cursor:pointer;font-size:16px;line-height:1.4}.sug div:hover{background:#f3eee4}.sug small{color:var(--muted);display:block;font-size:13px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:14px}.col{min-width:0}.col select{font:inherit;padding:4px 8px;margin-bottom:6px;max-width:100%}
.scroll{position:relative;height:72vh;overflow:auto;border:1px solid var(--line);border-radius:6px;background:var(--card);padding:0 14px}
.dp{padding:10px 0;border-bottom:1px solid var(--line);cursor:pointer;line-height:1.85}.dp .src{display:block;font-size:13px}.dp.hit{outline:2px solid var(--accent);outline-offset:4px}
.same{background:#fde9b8}.cited{text-decoration:underline;text-decoration-color:var(--accent);text-underline-offset:4px}
@media(max-width:700px){.two{grid-template-columns:1fr}.scroll{height:42vh}}"""

JS = r"""(function(){
var L=[],P={},CUR="",RUN=0,N=5,DATA=null,JUAN={};
var $=function(i){return document.getElementById(i)};
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function t2(s){return window.t2s?t2s(s):s}
function base(n){return n.replace(/（.*/,"")}
function json(u){return fetch(u).then(function(r){if(!r.ok)throw 0;return r.json()})}
// 只取汉字比对；at[k] 记第 k 个汉字在原段中的位置
function norm(s){var c=Array.from(s),t=[],at=[];c.forEach(function(x,i){if(/[\u3400-\u9fff\uf900-\ufaff]|[\u{20000}-\u{3ffff}]/u.test(x)){t.push(x);at.push(i)}});return {c:c,t:t,at:at}}
function grams(t){var r=[];for(var i=0;i+N<=t.length;i++)r.push(t.slice(i,i+N).join(""));return r}
function mark(o,set){var m=[];grams(o.t).forEach(function(g,i){if(set.has(g))for(var k=i;k<i+N;k++)m[o.at[k]]=1});
  // 两个相同汉字之间的标点一并涂上
  for(var k=1;k<o.at.length;k++)if(m[o.at[k-1]]&&m[o.at[k]])for(var j=o.at[k-1]+1;j<o.at[k];j++)m[j]=1;return m}
function paint(o,same,cited){var h="",open="";o.c.forEach(function(x,i){var k=(same[i]?"same":"")+(cited[i]?" cited":"");k=k.trim();
    if(k!=open){if(open)h+="</span>";if(k)h+='<span class="'+k+'">';open=k}h+=esc(x)});return h+(open?"</span>":"")}
function file(j){return j.replace(/^\d+/,function(d){return ("00"+d).slice(-3)})}
function juanKey(j){var m=/^(\d+)(.*)/.exec(j);return m?[+m[1],m[2]]:[0,j]}
function collect(d){var B={},order=[];["正文","后世","互见","品评依据"].forEach(function(k){(d[k]||[]).forEach(function(q){if(!q.cite)return;
    var c=q.cite.split("·"),r=c[2].split("-"),b=c[0];if(!B[b]){B[b]={};order.push(b)}
    for(var n=+r[0];n<=+(r[1]||r[0]);n++){var key=c[1]+"·"+n;(B[b][key]=B[b][key]||{juan:c[1],n:n,q:[]}).q.push(q.text)}})});
  return {B:B,order:order}}
function juan(b,j){var k=b+"/"+file(j);return JUAN[k]||(JUAN[k]=json("../api/y/"+encodeURIComponent(b)+"/"+file(j)+".json").catch(function(e){delete JUAN[k];throw e}))}
function load(b){var list=Object.keys(DATA.B[b]).map(function(k){return DATA.B[b][k]});
  list.sort(function(x,y){var a=juanKey(x.juan),c=juanKey(y.juan);return a[0]-c[0]||a[1].localeCompare(c[1])||x.n-y.n});
  return Promise.all(list.map(function(p){return juan(b,p.juan).then(function(y){var o=norm(String(y.paras[p.n-1]||"").replace(/｜/g,"　"));
    var cs=new Set();p.q.forEach(function(s){grams(norm(s).t).forEach(function(g){cs.add(g)})});
    return {book:b,juan:p.juan,n:p.n,title:y.title,o:o,g:new Set(grams(o.t)),cited:mark(o,cs)}})}))}
function render(col,list,other){var all=new Set();other.forEach(function(p){p.g.forEach(function(g){all.add(g)})});
  col.innerHTML=list.map(function(p,i){return '<div class=dp data-i="'+i+'" tabindex=0><a class=src href="../y/'+encodeURIComponent(p.book)+"/"+file(p.juan)+".html#p"+p.n+'">〔'+
    esc(p.book+"·"+p.juan+"·"+p.n+" "+p.title)+"〕</a>"+paint(p.o,mark(p.o,all),p.cited)+"</div>"}).join("")}
function jump(p,list,col){var best=-1,top=0;list.forEach(function(x,i){var n=0;p.g.forEach(function(g){if(x.g.has(g))n++});if(n>top){top=n;best=i}});
  col.querySelectorAll(".hit").forEach(function(e){e.classList.remove("hit")});if(best<0)return false;
  var e=col.children[best];e.classList.add("hit");col.scrollTo({top:e.offsetTop-8,behavior:"smooth"});return true}
function pair(a,b){var run=++RUN;history.replaceState(null,"","#"+CUR+","+a+","+b);
  var opt=function(v){return DATA.order.map(function(x){return '<option value="'+esc(x)+'"'+(x==v?" selected":"")+">"+esc(x)+"（"+Object.keys(DATA.B[x]).length+" 段）</option>"}).join("")};
  var head='<p><a href="../p/'+CUR+'.html">'+esc(P[CUR].n)+"</a> 的传记</p>";
  $("out").innerHTML=head+'<div class=two><div class=col><select id=ba aria-label="左栏史书">'+opt(a)+'</select><div class=scroll id=ca>载入中……</div></div>'+
    '<div class=col><select id=bb aria-label="右栏史书">'+opt(b)+'</select><div class=scroll id=cb>载入中……</div></div></div><p class=sub id=msg></p>';
  $("ba").onchange=$("bb").onchange=function(){pair($("ba").value,$("bb").value)};
  Promise.all([load(a),load(b)]).then(function(r){if(run!=RUN)return;render($("ca"),r[0],r[1]);render($("cb"),r[1],r[0]);
    [["ca","cb",0],["cb","ca",1]].forEach(function(s){var f=function(ev){if(ev.target.closest("a"))return;if(ev.type=="keydown"&&ev.key!="Enter")return;
        var d=ev.target.closest(".dp");if(!d)return;$("msg").textContent=jump(r[s[2]][d.dataset.i],r[1-s[2]],$(s[1]))?"":"另一栏没有与这一段文字相同的段落。"};
      $(s[0]).onclick=f;$(s[0]).onkeydown=f})}).catch(function(){if(run==RUN)$("msg").textContent="原文没有载入，请刷新再试。"})}
function show(id,a,b){var run=++RUN;CUR=id;$("q").value=P[id].n;$("s").innerHTML="";$("out").innerHTML="<p class=sub>载入中……</p>";
  json("../api/p/"+id+".json").then(function(d){if(run!=RUN)return;DATA=collect(d);
    if(DATA.order.length<2){$("out").innerHTML='<p class=sub>此人的记载只见于《'+esc(DATA.order[0]||"")+"》，无从对读。</p>";return}
    var by=DATA.order.slice().sort(function(x,y){return Object.keys(DATA.B[y]).length-Object.keys(DATA.B[x]).length});
    if(!DATA.B[a])a=by[0];if(!DATA.B[b]||a==b)b=by.filter(function(x){return x!=a})[0];
    pair(a,b)}).catch(function(){if(run==RUN)$("out").innerHTML="<p class=sub>记载没有载入，请刷新再试。</p>"})}
function hash(){var h=decodeURIComponent(location.hash.slice(1)).split(",");if(P[h[0]])show(h[0],h[1],h[2])}
json("people.json").then(function(r){var c={};r.cols.forEach(function(x,i){c[x]=i});
  r.rows.forEach(function(w){if(!w[c["立传"]])return;var al=[].concat(w[c["别称"]]||[]).join("、");
    var p={i:w[c.id],n:w[c["名"]],al:al,sd:w[c["时代"]]||"",bz:w[c["备注"]]||""};P[p.i]=p;L.push(p)});
  var I=$("q"),S=$("s");
  I.oninput=function(){var q=t2(I.value.trim());if(!q){S.innerHTML="";return}
    var r=[];L.forEach(function(p){var b=base(p.n),s=b==q||p.n==q?0:p.al.split(/[、,，\s]+/).indexOf(q)>=0?1:b.indexOf(q)==0?2:p.n.indexOf(q)>=0?3:-1;if(s>=0)r.push([s,b.length,p])});
    r.sort(function(x,y){return x[0]-y[0]||x[1]-y[1]});
    S.innerHTML=r.slice(0,30).map(function(x){var p=x[2];return '<div data-i="'+p.i+'">'+esc(p.n)+"<small>"+esc([p.sd,p.bz.slice(0,40)].filter(Boolean).join(" · "))+"</small></div>"}).join("")||"<div><small>没有此人</small></div>"};
  S.onclick=function(e){var d=e.target.closest("[data-i]");if(d)show(d.dataset.i)};
  window.addEventListener("hashchange",hash);hash()}).catch(function(){$("out").innerHTML="<p class=sub>人物索引没有载入，请刷新再试。</p>"});
})();"""
