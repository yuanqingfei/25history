# 用法：rule3.py 名人编号前缀... ：三国志命中→互见；列在 FAMOUS 环境变量里的编号，其余书命中→后世；其他人非三国志命中→不收
import sys,os
txt=open('/tmp/s.txt').read(); famous=set(os.environ.get('FAMOUS','').split())
out=[]
for blk in txt.split('## ')[1:]:
    lines=blk.strip().split('\n'); pid=lines[0].split()[0]
    L=[l.split('|')[:2] for l in lines[1:] if '|' in l]
    hx=[i for i,s in L if s.startswith('三国志')]
    hs=[i for i,s in L if not s.startswith('三国志')] if pid in famous else []
    parts=[]
    if hx: parts.append('互见 '+','.join(hx))
    if hs: parts.append('后世 '+','.join(hs))
    out.append(pid+' '+(' ; '.join(parts) if parts else '无'))
open('/tmp/d.txt','w').write('\n'.join(out)+'\n'); print(len(out))
