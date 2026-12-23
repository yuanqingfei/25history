import sys, collections; sys.path.insert(0,'/home/claude/25history/scripts')
from corpus import juan_list
L=juan_list('后汉书')
for n in sys.argv[2:]:
    c=collections.Counter()
    for j,t,ps in L:
        k=sum(1 for p in ps if n in p)
        if k: c[j]=k
    cur=c.get(sys.argv[1],0)
    print(n, cur, ' '.join(f"{j}:{k}" for j,k in c.most_common(4) if j!=sys.argv[1]))
