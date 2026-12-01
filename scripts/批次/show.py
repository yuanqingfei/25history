import re,sys
sys.path.insert(0,'scripts')
from corpus import juan_paras
from bodyline import parse_line
from refs import resolve
for nm in sys.argv[1:]:
    t=open(f'人物/史记/{nm}.md').read(); _,h,b=t.split('---\n',2)
    main=b.split('\n## ')[0]
    print('=====',nm)
    for line in main.splitlines():
        if line.startswith('###'): print(line); continue
        r=parse_line(line.strip())
        if not r: continue
        text,m=resolve(r[0]); pn=m['para']; a=pn[0] if isinstance(pn,tuple) else pn
        p=juan_paras(m['name'],m['juan'])[a-1]
        tag='全段' if len(text)>=len(p)*0.95 else f'{len(text)}/{len(p)}'
        print(f"  {m['name']}·{m['juan']}·{pn} {tag}  {text[:60]}")
