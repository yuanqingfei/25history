import sys,glob
R='/home/claude/25history/人物/'
rows=[]
for f in glob.glob(R+'*/_*人物表.tsv'):
    for l in open(f,encoding='utf-8').read().splitlines()[1:]:
        c=l.split('\t')
        if len(c)>=5: rows.append(c)
seen=set()
for n in sys.argv[1:]:
    hits=[]
    for c in rows:
        if (c[1]==n or c[1].startswith(n+'（') or n in c[2].split('、')) and (c[0],c[1]) not in seen:
            hits.append(f"{c[0]}:{c[1]}:{c[4][:1]}:{c[3][:25]}"); 
    print(n, ' | '.join(sorted(set(hits))[:4]) or '-')
