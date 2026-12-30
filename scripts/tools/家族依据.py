"""查家族成员的依据句是否写明亲属关系，列出存疑者供人工复核。

用法（仓库根目录）：
    python3 scripts/tools/家族依据.py              统计
    python3 scripts/tools/家族依据.py --列出 晋书    列出某书人物中存疑者（省略书名则全列）

判断靠亲属字样和前后两段，只作筛查：史文承上省略主语者常被列出，不等于有错。
"""
import collections
import glob
import re
import sys
from functools import lru_cache

import yaml

sys.path.insert(0, 'scripts')
from corpus import juan_paras
from refs import resolve

CMP='司马 欧阳 诸葛 夏侯 皇甫 慕容 宇文 公孙 令狐 上官 淳于 东方 独孤 秃发 乞伏 沮渠 赫连 尉迟 长孙 拓跋 南宫 百里 太史 申屠 司徒 司空 闻人 澹台 钟离 第五 鲜于 段干 公冶 仲孙 叔孙 季孙 孟孙 东郭 呼延 轩辕 端木 濮阳 毌丘 公山 胥余'.split()
def given(n):
    n=re.sub(r'（.*','',n)
    if len(n)>2 and n[:2] in CMP: return n[2:]
    return n[1:] if len(n)>1 else n
info={}
for f in glob.glob('人物/*/*.md'):
    t=open(f).read().split('---\n',2); m=yaml.safe_load(t[1]); info[m['id']]=(m['姓名'],[str(a) for a in m.get('别称') or []]+[str(m.get('字') or '')],f)
def names(i,nm):
    s={given(nm),re.sub(r'（.*','',nm)}
    if i in info: s|={a for a in info[i][1] if a and len(a)<=5}; s|={given(a) for a in info[i][1] if len(a)>=2 and len(a)<4}
    return {x for x in s if x}
def ev(x):
    d=x.get('依据') or ''
    out=[]
    for e in (d if isinstance(d,list) else [d]):
        try: r=resolve(e); out.append(e.split('｜')[0]+'｜'+(r if isinstance(r,str) else r[0]))
        except Exception as ex: out.append(e)
    return '；'.join(out)


J=lru_cache(None)(juan_paras)
LOC=re.compile(r'([\u4e00-\u9fff]+)·(\d+[上中下附之]*)·(\d+)(?:-(\d+))?')
body=lru_cache(None)(lambda i: open(info[i][2]).read() if i in info else '')


@lru_cache(None)
def locs(i):
    return {(a,b,int(c)) for a,b,c,_ in LOC.findall(body(i).split('---\n',2)[-1])} if i in info else set()


def alt(s): return '(?:'+'|'.join(sorted(map(re.escape,s),key=len,reverse=True))+')'
CH='(?:子|女|男|息|胤|公主)'
def locof(e):
    m=LOC.search(e.split('｜')[0]); return (m[1],m[2],int(m[3])) if m else None
def ctx(l,back=2):
    ps=J(l[0],l[1]); return ''.join(ps[max(0,l[2]-1-back):l[2]])
def okchild(txt,l,S,O,sid,oid):
    s,o=alt(S),alt(O)
    if re.search(o+r'[^。；？！]{0,40}'+CH+r'[^。；？！]{0,60}'+s,txt): return 5
    if re.search(s+r'[^。；？！]{0,25}'+o+r'[^。；？！]{0,8}'+CH,txt): return 5
    if re.search(r'(?:父|母)(?:曰|名|讳)?[^。，；]{0,4}'+o,txt) and (l in locs(sid) or any(n in ctx(l,1) for n in S)): return 4
    if re.search(o+r'[^。]{0,60}生[^。]{0,40}'+s,txt): return 4
    n=l and (l in locs(oid) or any(n in ctx(l) for n in O))
    if n and re.search(r'(?:'+CH+r'|次|少|长|幼|生|嫡|季|仲|嗣)[^。；？！]{0,60}'+s,txt): return 3
    if n and re.search(r'立(?:其|太)?子?'+s,txt): return 3
    return 0
KS='子孙弟兄女妻侄妹姊夫后妃叔伯舅甥婿壻尚娶适嫁妾媪姬祖曾太世从昆母父室聘配纳人元裔玄胄先苗自出'
def okother(txt,l,S,O,sid,oid):
    s,o=alt(S),alt(O); a=re.search(s,txt); b=re.search(o,txt); k=any(c in txt for c in KS)
    if a and b and k: return 4
    if k and b and l and (l in locs(sid)): return 3
    if a and k and l and (l in locs(oid) or any(n in ctx(l) for n in O)): return 3
    return 0
def check(x,M,txt,l):
    S=names(x['id'],x['姓名']); r=[]
    for k in('父','母'):
        if x.get(k):
            p=x[k]; r.append(okchild(txt,l,S,names(p,M[p]['姓名'] if p in M else info[p][0]),x['id'],p))
    if r: return max(r)
    for o in x.get('其他关系') or []:
        p=o.get('对象'); rel=str(o.get('关系'))
        if '立' in rel or p not in M and p not in info: return 9
        r.append(okother(txt,l,S,names(p,M[p]['姓名'] if p in M else info[p][0]),x['id'],p))
    return max(r) if r else 9
if __name__ == '__main__':
    bad=[]; n=0
    for f in sorted(glob.glob('家族/*.md')):
        m=yaml.safe_load(open(f).read().split('---\n')[1]); M={x['id']:x for x in m['成员']}
        for x in m['成员']:
            n+=1; e=ev(x)
            v=max([check(x,M,p.split('｜',1)[-1],locof(p)) for p in e.split('；') if '｜' in p] or [0])
            if v==0: bad.append((f[3:-3],x,e))
    shu=lambda x: info[x['id']][2].split('/')[1] if x['id'] in info else '无传'
    if '--列出' in sys.argv:
        w=sys.argv[sys.argv.index('--列出')+1:]
        for f,x,e in bad:
            if not w or shu(x) in w: print(f,x['id'],x['姓名'],x.get('关系',''),e[:120],sep=' | ')
    print(f'成员 {n}，存疑 {len(bad)}',dict(collections.Counter(shu(b[1]) for b in bad)))
