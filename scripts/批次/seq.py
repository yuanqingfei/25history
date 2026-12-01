import re,glob,yaml,sys
sys.path.insert(0,'scripts')
from bodyline import parse_line
pat=sys.argv[1]
for f in sorted(glob.glob('人物/史记/*.md')):
    t=open(f).read(); _,h,b=t.split('---\n',2); m=yaml.safe_load(h)
    if not re.match(pat,m['id']): continue
    main=b.split('\n## ')[0]; seq=[]
    for line in main.splitlines():
        if line.startswith('###'): seq.append('|'); continue
        r=parse_line(line.strip())
        if r:
            x=r[0].split('｜')[0].replace('史记·','').replace('汉书·','汉')
            seq.append(x)
    js={s.split('·')[0] for s in seq if s!='|'}
    if len(js)>1: print(m['姓名'],m['id'],' '.join(seq))
