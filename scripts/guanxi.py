"""人物关系查询页 list/guanxi.html：选两人，看亲属关系（取自家族文件）与同见的记载。供 build_site.py 用。

  list/guanxi.json   亲属边：[甲, 乙, “乙是甲的何人”, 步子, 存疑?, 依据]
步子：f 父 m 母 p 父或母 · s 同辈兄弟姊妹 · w 夫妻 · d 子女 · K 同族而世数不明 · A 远祖 · X 其他；查询时在网页上连成路径。
同见的记载不预先计算，由网页读取两人的 api/p/*.json 比对。
"""
import collections
import json
import re

from corpus import ROOT
from refs import resolve

CN = {c: i for i, c in enumerate("零一二三四五六七八九")}
MAP = {}
for ks, v in (("父 嗣父 养父 名义之父 所后", "f"), ("母 继母 后母 名义之母 养母", "m"), ("祖父 嗣祖 祖", "ff"), ("曾祖 曾祖父 嗣曾祖", "fff"), ("高祖 高祖父", "ffff"),
              ("祖母", "fm"), ("曾祖母", "ffm"), ("外祖父 外祖", "mf"), ("外祖母", "mm"), ("外曾祖父", "mff"), ("从外祖 外从祖", "mfs"),
              ("叔父 伯父 伯叔父 从父 叔 季父 世父 叔伯父 姑", "fs"), ("舅 从母", "ms"), ("从祖 从祖母 从祖姑", "ffs"), ("从曾祖 从曾祖姑", "fffs"), ("从姑", "ffsd"),
              ("兄 弟 姊 妹 兄弟 姊妹 异母兄 同母兄 庶弟 庶兄 同母姊 同母弟 异父兄 兄姊 昆弟", "s"), ("从兄 从弟 从父兄 从父弟 从父兄弟 从姊妹", "fsF"), ("从祖兄 从祖弟", "ffsFF"),
              ("表兄弟 表兄 舅表兄弟 从母兄 从母弟 舅子 从姑表兄弟 姑之子 表姊妹", "msd"), ("从子 从女 侄 兄子 兄女", "sF"), ("甥", "sd"), ("从侄", "fsFF"), ("从孙", "sFF"),
              ("子 嗣子 女 继子 史记：子；世数存疑", "d"), ("孙", "dd"), ("外孙", "dd"), ("夫 妻 主 姬 妾 后夫 前夫 皇后 幸", "w"), ("岳父 妻父 夫之父", "wf"), ("妻祖父", "wff"),
              ("妻兄 妻弟 夫弟 妇弟", "ws"), ("姊夫 妹夫", "sw"), ("姑婿", "fsw"), ("婿 女婿", "dw"),
              ("族父 族弟 族兄 族祖 族人 族子 宗人 族叔 同宗 族曾祖 宗亲", "K"), ("远祖 先祖 先世 后裔 先人 祖先", "A")):
    for k in ks.split():
        MAP[k] = v


def steps(r):
    r0 = re.sub(r"（.*", "", r).rstrip("？").strip()
    if r0 in MAP:
        return MAP[r0]
    m = re.fullmatch(r"([一二三四五六七八九]?)(十?)([一二三四五六七八九]?)世祖", r0)
    if m and r0 != "世祖":
        n = (CN.get(m[1], 1) * 10 + CN.get(m[3], 0)) if m[2] else CN[m[1] or m[3]]
        return "f" * n
    return "X"


def hao():
    """docs/帝号.tsv → {编号: [[称呼, [[书, 起, 止]…]]…]}；“太祖”“武帝”数人共有，须按书卷认人；范围为 * 者不限"""
    out = collections.defaultdict(list)
    for x in (ROOT / "docs" / "帝号.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        i, _, k, r = x.split("\t")
        L = []
        for part in r.split(";") if r != "*" else []:
            b, js = part.split("·")
            L += [[b, int(j.split("-")[0]), int(j.split("-")[-1])] for j in js.split(",")]
        out[i].append([k, L])
    return out


def source(y):
    """依据的定位符 → “书·卷·段｜原文”，过长者截短"""
    try:
        t, _ = resolve(y)
    except Exception:
        return y
    return y.split("｜")[0] + "｜" + (t if len(t) <= 64 else t[:60] + "……")


def edges(fams, people):
    seen, out = set(), []
    for fp, m, _ in fams:
        for x in m.get("成员") or []:
            L = [(x.get(k), k, str(x.get("依据") or "")) for k in ("父", "母") if x.get(k)]
            L += [(o.get("对象"), o["关系"], str(o.get("依据") or x.get("依据") or "")) for o in x.get("其他关系") or []]
            for o, r, yj in L:
                if o not in people or x["id"] not in people or (x["id"], o, r) in seen or o == x["id"]:
                    continue
                seen.add((x["id"], o, r))
                out.append([x["id"], o, r, steps(r), int("？" in r or "存疑" in r), source(yj)])
    # 已有确切父母者，不再重列同一对象的推定
    return out


def build(out, people, fams, page, same):
    """same：同名者 → 简短说明，供挑选时区分"""
    E = edges(fams, people)
    fam = collections.defaultdict(list)
    for fp, m, _ in fams:
        for x in m.get("成员") or []:
            if x["id"] in people:
                fam[fp.stem].append(x["id"])
    (out / "list" / "guanxi.json").write_text(json.dumps({"edges": E, "fams": fam, "hao": hao(), "same": {i: [people[i][0].stem, t] for i, t in same.items()}}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    body = f"""<h1>人物关系查询</h1>
<p>选两个人，看他们是什么亲属，又同在哪些记载里出现。只选一人，则列出他有记载的亲属。</p>
<div class=gx><div class=pick><label for=a>甲</label><input id=a type=search autocomplete=off placeholder="姓名，如：诸葛亮"><div class=sug id=sa></div></div>
<button id=swap title="甲乙对调" aria-label="甲乙对调">⇄</button>
<div class=pick><label for=b>乙</label><input id=b type=search autocomplete=off placeholder="姓名，如：诸葛瑾"><div class=sug id=sb></div></div></div>
<p class=sub id=eg>试试：<a href="#SGZ003-041,SGZ047-033">诸葛亮、诸葛瑾</a></p>
<div id=out></div>
<style>.gx{{display:flex;gap:10px;align-items:flex-end;margin:12px 0}}.pick{{position:relative;flex:1;min-width:0}}.pick label{{display:block;font-size:14px;color:var(--muted)}}
.pick input{{width:100%;font:inherit;font-size:17px;padding:6px 10px;border:1px solid var(--line);border-radius:6px;background:#fff;box-sizing:border-box}}
#swap{{font:inherit;padding:6px 12px;border:1px solid var(--line);border-radius:6px;background:var(--card);cursor:pointer}}
.sug{{position:absolute;z-index:9;left:0;right:0;top:100%;background:#fff;border:1px solid var(--line);border-radius:6px;max-height:340px;overflow:auto;box-shadow:0 4px 14px rgba(0,0,0,.12)}}.sug:empty{{display:none}}
.sug div{{padding:6px 10px;cursor:pointer;font-size:16px;line-height:1.4}}.sug div:hover,.sug .on{{background:#f3eee4}}.sug small{{color:var(--muted);display:block;font-size:13px}}
.ans{{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:12px 16px;margin:10px 0}}.ans .big{{font-size:19px;font-weight:600;margin:0 0 6px}}
.ans ol{{margin:6px 0 0;padding-left:1.5em}}.ans li{{margin:5px 0;font-size:16px;line-height:1.6}}.ans li small{{display:block;color:var(--muted);font-size:14px}}
.ev{{border-left:3px solid var(--accent);background:var(--card);padding:8px 14px;margin:0 0 10px;font-size:16px;line-height:1.75}}.ev mark{{background:#fde9b8;color:inherit}}.ev .src{{white-space:normal}}
@media(max-width:640px){{.gx{{flex-wrap:wrap}}.pick{{flex:1 1 100%}}#swap{{order:3}}}}</style>
<script src="../t2s.js"></script><script>{JS}</script>"""
    (out / "list" / "guanxi.html").write_text(page("人物关系查询", body, 1, index=False), encoding="utf-8")
    return len(E), len({i for e in E for i in e[:2]})


JS = r"""(function(){
var P={},L=[],ADJ={},FAM={},SEL={a:"",b:""},RUN=0;
var $=function(i){return document.getElementById(i)};
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function t2(s){return (window.t2s?t2s(s):s)}
function base(n){return n.replace(/（.*/,"")}
function nm(i){return P[i]?P[i].n:i}
function lk(i){return '<a href="../p/'+i+'.html">'+esc(nm(i))+"</a>"}
// 反向：乙是甲的父 → 甲是乙的子女。大写＝向下（F 由父、M 由母、P 不明）
var INV={f:"F",m:"M",p:"P",F:"f",M:"m",P:"p",d:"p",s:"s",w:"w",K:"K",A:"B",B:"A",X:"X"};
function inv(s){return s.split("").reverse().map(function(c){return INV[c]}).join("")}
function cost(s,q){var n=0;for(var i=0;i<s.length;i++)n+={w:1.5,K:4,A:8,B:8,X:4}[s[i]]||1;return n+(q?.5:0)}
function path(a,b){var D={},F={},done={},H=[[0,a]];D[a]=0;
  while(H.length){var k=0;for(var i=1;i<H.length;i++)if(H[i][0]<H[k][0])k=i;var h=H.splice(k,1)[0],u=h[1];if(done[u])continue;done[u]=1;if(u==b)break;
    (ADJ[u]||[]).forEach(function(e){var d=h[0]+e.c;if(D[e.to]===undefined||d<D[e.to]-1e-9){D[e.to]=d;F[e.to]=e;H.push([d,e.to])}})}
  if(D[b]===undefined)return null;var r=[];for(var x=b;x!=a;x=F[x].from)r.unshift(F[x]);return r}
function norm(s){var o;do{o=s;s=s.replace(/d/g,"P").replace(/ss/g,"s").replace(/s([fmp])/g,"$1").replace(/([FMP])s/g,"$1")
  .replace(/F[mp]|M[fp]|P[fmp]/g,"w").replace(/ww/g,"w")}while(o!=s);return s}
var Z="零一二三四五六七八九十";function cn(n){return n<=10?Z[n]:n<20?"十"+(n%10?Z[n%10]:""):Z[Math.floor(n/10)]+"十"+(n%10?Z[n%10]:"")}
// 乙是甲的……
function term(s){
  if(/[KABX]/.test(s))return /w/.test(s)?"姻亲":/X/.test(s)?"":"同族";
  if(/w/.test(s)){
    if(s=="w")return "配偶";if(/^w[fmp]$/.test(s))return "配偶的"+(s[1]=="f"?"父亲":s[1]=="m"?"母亲":"父母");
    if(/^[FMP]w$/.test(s))return "子女的配偶";if(s=="ws")return "配偶的兄弟姊妹";if(s=="sw")return "兄弟姊妹的配偶";
    if(/^[fmp]w$/.test(s))return "父母的配偶";if(/^w[FMP]$/.test(s))return "配偶的子女";if(s=="wfF"||s=="wmM"||s=="wpP")return "配偶的兄弟姊妹";
    if(s=="fFw"||s=="mMw"||s=="pPw")return "兄弟姊妹的配偶";if(/^[FMP]w[fmp]$/.test(s))return "亲家";return "姻亲"}
  var m=/^([fmp]*)(s?)([FMP]*)$/.exec(s);if(!m)return "亲属";
  var a=m[1].length+(m[2]?1:0),b=m[3].length+(m[2]?1:0),mu=/m/.test(m[1])||/M/.test(m[3]),out1=m[1][0]=="m";
  var up=["","父母","祖辈","曾祖辈","高祖辈"],dn=["","子女","孙辈","曾孙辈","玄孙辈"];
  if(!b){if(a==1)return m[1]=="f"?"父亲":m[1]=="m"?"母亲":"父母";var g={ff:"祖父",fm:"祖母",mf:"外祖父",mm:"外祖母"}[m[1]];return g||(out1?"外家":"")+(a<5?up[a]:cn(a)+"世祖")}
  if(!a)return b<5?dn[b]:cn(b)+"世孙";
  if(a==1&&b==1)return "兄弟姊妹";
  if(b==1)return a==2?(out1?"舅父或姨母":"伯叔父或姑母"):(a==3?"祖父母的兄弟姊妹":"长"+cn(a-1)+"辈的族亲");
  var zt=m[3][m[3].length-(b-1)]||"P";if(a==1)return b==2?(zt=="F"?"侄":zt=="M"?"甥":"侄或甥"):b==3?(zt=="F"?"侄孙":zt=="M"?"甥孙":"侄孙或甥孙"):"晚"+cn(b-1)+"辈的族亲";
  if(a==2&&b==2)return m[1][0]=="f"&&zt=="F"?"堂兄弟姊妹":out1||zt=="M"?"表兄弟姊妹":"堂兄弟姊妹或表兄弟姊妹";
  return (mu?"表亲":"族亲")+"，"+(a==b?"平辈":a>b?"长"+cn(a-b)+"辈":"晚"+cn(b-a)+"辈")}
function say(e){ // 一条边按原记载的方向写出：乙是甲的某
  return lk(e.o)+" 是 "+lk(e.x)+" 的"+esc(e.r.replace(/？/,"").replace(/（只云.*/,""))+(e.q?"（推定）":"")}
function cite(y){var m=/^([^·｜]+)·([^·｜]+)·(\d+)(?:-\d+)?｜(.*)$/.exec(y);if(!m)return esc(y);
  return esc(m[4])+" 〔<a href=\""+url(m[1],m[2],m[3])+"\">"+m[1]+"·"+m[2]+"·"+m[3]+"</a>〕"}
function url(b,j,p){var d=/^(\d+)(.*)$/.exec(j);return "../y/"+encodeURIComponent(b)+"/"+("000"+d[1]).slice(-3)+encodeURIComponent(d[2])+".html#p"+p}
function kin(a,b){
  var p=path(a,b),h="<h2>亲属关系</h2>",ff=Object.keys(FAM).filter(function(f){return FAM[f].indexOf(a)>=0&&FAM[f].indexOf(b)>=0});
  var fl=ff.length?'<p class=sub>同见于家族：'+ff.map(function(f){return '<a href="../f/'+encodeURIComponent(f)+'.html">'+esc(f)+"</a>"}).join("、")+"</p>":"";
  if(!p)return h+'<div class=ans><p class=big>'+(ff.length?"同族，具体关系史书未详":"没有查到亲属关系")+"</p>"+(ff.length?"":"<p class=sub>只查本站家族资料所录；史书未写明、或本站未录的，不在其中。</p>")+fl+"</div>";
  var big,s=norm(p.map(function(e){return e.s}).join("")),q=p.some(function(e){return e.q}),far=p.length>8||/w.*w/.test(s);
  if(p.length==1)big=say(p[0]);
  else{var t=far&&/[wKABX]/.test(s)?"":term(s);
    big=t&&t!="姻亲"&&t!="同族"&&t!="亲属"?lk(b)+" 是 "+lk(a)+" 的"+t:(/w/.test(s)||far?"辗转的姻亲":t||"有亲属关系")+"，中间隔着 "+(p.length-1)+" 人";
    if(p.length>9&&/w/.test(s))big="没有较近的亲属关系，只能辗转经过 "+(p.length-1)+" 人连上";
    if(q)big+="（其中有推定的一环）";
    if(/^[fmp]+[FMP]+$/.test(p.map(function(e){return e.s}).join(""))){var x=a,i=0;while(/^[fmp]+$/.test(p[i].s)){x=p[i].to;i++}big+="，同出于 "+lk(x)}}
  return h+'<div class=ans><p class=big>'+big+"</p>"+(p.length>1?"<ol>"+p.map(function(e){return "<li>"+say(e)+(e.y?"<small>"+cite(e.y)+"</small>":"")+"</li>"}).join("")+"</ol>":p[0].y?"<p class=sub>"+cite(p[0].y)+"</p>":"")+fl+"</div>"}
function one(a){var seen={},r=(ADJ[a]||[]).filter(function(e){var k=e.x+e.o+e.r;if(seen[k])return 0;return seen[k]=1});
  return "<h2>"+lk(a)+" 有记载的亲属</h2>"+(r.length?'<div class=ans><ol>'+r.map(function(e){return "<li>"+say(e)+' <a class=sub href="#'+a+","+e.to+'">看二人同见的记载</a></li>'}).join("")+"</ol></div>":"<p class=sub>本站家族资料中没有录到。请再选一人，可看二人同见的记载。</p>")}
var AC={}; // 别称的人数：数人共有的（大将军、景帝）不用来认人
function keys(i){var n=base(P[i].n);return [n].concat(P[i].al.filter(function(x){return x!=n&&AC[x]==1&&!/(将军|司马|丞相|太守|尚书|刺史|司徒|司空|太尉|太傅|太保|太师|令|尉|太后|皇后|太子|单于|夫人|公主)$/.test(x)})).filter(function(x){return x.length>1})}
var HAO={};
function keysAt(i,ks,cite){ // 帝号按出处所在书卷认人
  var c=cite.split("·"),j=parseInt(c[1],10);
  return ks.concat((HAO[i]||[]).filter(function(h){return !h[1].length||h[1].some(function(r){return r[0]==c[0]&&j>=r[1]&&j<=r[2]})}).map(function(h){return h[0]}))}
// “汉武帝”不是晋书的武帝：称呼之前另有朝代字样者不算
function at(t,k,p){p=t.indexOf(k,p||0);while(p>=0&&/^.{0,2}帝$|^[文宣景]王$/.test(k)&&p&&"汉魏晋吴宋光燕齐秦周".indexOf(t[p-1])>=0)p=t.indexOf(k,p+1);return p}
function has(t,ks){return ks.some(function(k){return at(t,k)>=0})}
function cut(t,ka,kb){ // 取提到二人的句子
  if(t.length<=170)return t;var S=t.match(/[^。！？｜]*[。！？｜]+[”’]*|[^。！？｜]+$/g)||[t],w=S.map(function(x){return (has(x,ka)?1:0)+(has(x,kb)?1:0)}),m=Math.max.apply(null,w),i=m?w.indexOf(m):0,j=i,n=S[i].length;
  while(n<150&&(j+1<S.length||i>0)){if(j+1<S.length){j++;n+=S[j].length}else{i--;n+=S[i].length}}
  var r=S.slice(i,j+1).join("");if(r.length>260){var k=0;ka.concat(kb).forEach(function(x){var p=r.indexOf(x);if(p>=0&&(!k||p<k))k=p});k=Math.max(0,k-60);r=(k?"……":"")+r.slice(k,k+240)+"……"}
  return (i?"……":"")+r+(j+1<S.length?"……":"")}
function hl(t,ks){var h=esc(t);ks.slice().sort(function(a,b){return b.length-a.length}).forEach(function(k){h=h.split(esc(k)).join("\u0001"+ks.indexOf(k)+"\u0002")});
  return h.replace(/\u0001(\d+)\u0002/g,function(_,i){return "<mark>"+esc(ks[i])+"</mark>"})}
function common(a,b,A,B){
  var ka=keys(a),kb=keys(b),p=path(a,b),out=[],seen={};
  if(p&&p.length<=6)[[a,ka],[b,kb]].forEach(function(x){var n=base(P[x[0]].n);if(n.length==3)x[1].push(n.slice(1))}); // 亲属之间，史文常只称名
  function qs(R){return (R["正文"]||[]).concat(R["互见"]||[]).filter(function(q){return q.text})}
  var qa=qs(A),qb=qs(B),M={};qb.forEach(function(q){(M[q.cite]=M[q.cite]||[]).push(q.text)});
  function add(q,t){var k=q.cite;if(seen[k]&&seen[k].some(function(x){return x.indexOf(t)>=0||t.indexOf(x)>=0}))return;(seen[k]=seen[k]||[]).push(t);out.push({c:q.cite,u:q.url,t:t,a:keysAt(a,ka,k),b:keysAt(b,kb,k)})}
  qa.forEach(function(q){var hit=0;(M[q.cite]||[]).forEach(function(t){var s=q.text.indexOf(t)>=0?t:t.indexOf(q.text)>=0?q.text:"";if(s&&!hit){hit=1;add(q,s)}});
    if(!hit&&has(q.text,keysAt(b,kb,q.cite)))add(q,q.text)});
  qb.forEach(function(q){if(has(q.text,keysAt(a,ka,q.cite)))add(q,q.text)});
  if(!out.length)return "<h2>同见的记载</h2><p class=sub>二人的传与互见中，没有查到同时写到他们的段落。史书在本传里常只称名或字，这类记载可能查不到，请再看二人的传。</p>";
  var N=20;window.gxAll=function(){N=1e9;draw()};
  function draw(){$("ev").innerHTML=out.slice(0,N).map(function(o){return '<div class=ev>'+hl(cut((o.t.split("｜").filter(function(x){return x.length>3}).join("　")||o.t),o.a,o.b),o.a.concat(o.b))+' <span class=src>〔<a href="'+esc(o.u.replace(/^https?:\/\/[^/]+\/25history\//,"../"))+'">'+esc(o.c)+"</a>〕</span></div>"}).join("")+(out.length>N?'<p><button onclick="gxAll()">显示全部 '+out.length+" 条</button></p>":"")}
  setTimeout(draw,0);
  return "<h2>同见的记载 <small class=sub>"+out.length+" 条</small></h2><p class=sub>先列正文，后列互见。长段只摘提到二人的几句。只称名、称字的地方可能漏收。</p><div id=ev></div>"}
function show(){
  var a=SEL.a,b=SEL.b,run=++RUN;$("a").value=a?nm(a):$("a").value;$("b").value=b?nm(b):$("b").value;
  if(!a&&!b){$("out").innerHTML="";return}
  if(!a||!b||a==b){$("out").innerHTML=(a==b&&a?"<p class=sub>甲乙是同一人，请另选一人。</p>":"")+one(a||b);return}
  var h=kin(a,b);$("out").innerHTML=h+"<p class=sub>正在比对二人的传……</p>";
  Promise.all([a,b].map(function(i){return fetch("../api/p/"+i+".json").then(function(r){if(!r.ok)throw 0;return r.json()})})).then(function(r){if(run==RUN)$("out").innerHTML=h+common(a,b,r[0],r[1])})
   .catch(function(){if(run==RUN)$("out").innerHTML=h+"<p class=sub>记载没有载入，请刷新再试。</p>"})}
function hash(){var h=decodeURIComponent(location.hash.slice(1)).split(",");["a","b"].forEach(function(k,i){SEL[k]=P[h[i]]?h[i]:"";$(k).value=""});show()}
function push(){history.replaceState(null,"","#"+SEL.a+(SEL.b?","+SEL.b:""));show()}
["a","b"].forEach(function(k){var I=$(k),S=$("s"+k),on=-1;
  function pick(i){SEL[k]=i;I.value=nm(i);S.innerHTML="";push()}
  function sug(){var q=t2(I.value.trim());on=-1;if(!q){S.innerHTML="";SEL[k]="";push();return}
    var r=[];L.forEach(function(p){var b=base(p.n),s=b==q||p.n==q?0:p.al.indexOf(q)>=0?1:b.indexOf(q)==0?2:p.n.indexOf(q)>=0?3:-1;if(s>=0)r.push([s,b.length,-p.w,p])});
    r.sort(function(x,y){return x[0]-y[0]||x[1]-y[1]||x[2]-y[2]});
    S.innerHTML=r.slice(0,30).map(function(x){var p=x[3];return '<div data-i="'+p.i+'">'+esc(p.n)+"<small>"+esc([p.bz?"":p.sd,x[0]==1?"又称"+q:"",p.bz.slice(0,40)].filter(Boolean).join(" · "))+"</small></div>"}).join("")||"<div><small>没有此人</small></div>"}
  I.addEventListener("input",sug);I.addEventListener("focus",function(){this.select()});
  S.addEventListener("mousedown",function(e){var d=e.target.closest("[data-i]");if(d){e.preventDefault();pick(d.dataset.i)}});
  I.addEventListener("blur",function(){setTimeout(function(){S.innerHTML="";if(SEL[k])I.value=nm(SEL[k])},150)});
  I.addEventListener("keydown",function(e){var D=S.querySelectorAll("[data-i]");if(!D.length)return;
    if(e.key=="ArrowDown"||e.key=="ArrowUp"){e.preventDefault();if(D[on])D[on].className="";on=(on+(e.key=="ArrowDown"?1:-1)+D.length)%D.length;D[on].className="on";D[on].scrollIntoView({block:"nearest"})}
    if(e.key=="Enter"){e.preventDefault();pick(D[Math.max(on,0)].dataset.i)}})});
$("swap").addEventListener("click",function(){var t=SEL.a;SEL.a=SEL.b;SEL.b=t;$("a").value="";$("b").value="";push()});
window.addEventListener("hashchange",hash);
$("out").innerHTML="<p class=sub>载入中……</p>";
Promise.all(["people.json","guanxi.json"].map(function(u){return fetch(u).then(function(r){return r.json()})})).then(function(r){
  var c={};r[0].cols.forEach(function(x,i){c[x]=i});
  r[1].edges.forEach(function(e){var s=e[3],k=cost(s,e[4]),o={x:e[0],o:e[1],r:e[2],q:e[4],y:e[5],c:k};
    (ADJ[e[0]]=ADJ[e[0]]||[]).push(Object.assign({from:e[0],to:e[1],s:s.replace(/d/g,"P")},o));(ADJ[e[1]]=ADJ[e[1]]||[]).push(Object.assign({from:e[1],to:e[0],s:inv(s)},o))});
  FAM=r[1].fams;HAO=r[1].hao;
  r[0].rows.forEach(function(x){if(!x[c["立传"]])return;var z=r[1].same[x[c.id]]||[],p={i:x[c.id],n:z[0]||x[c["名"]],al:String(x[c["别称"]]||"").split(/[、，,\s]+/).filter(Boolean),sd:x[c["时代"]]||"",bz:z[1]||x[c["备注"]]||"",w:(ADJ[x[c.id]]||[]).length};p.al.concat([base(p.n)]).forEach(function(k){AC[k]=(AC[k]||0)+1});P[p.i]=p;L.push(p)});
  hash()}).catch(function(){$("out").innerHTML="<p class=sub>资料没有载入，请刷新再试。</p>"})
})();"""
