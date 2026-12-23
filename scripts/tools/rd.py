import sys; sys.path.insert(0,'/home/claude/25history/scripts')
from corpus import juan_paras
j=sys.argv[1]; w=int(sys.argv[2]) if len(sys.argv)>2 else 400
for i,t in enumerate(juan_paras(sys.argv[3] if len(sys.argv)>3 else "后汉书",j),1):
    print(i, t[:w])
