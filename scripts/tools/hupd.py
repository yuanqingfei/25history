import sys,re,glob
b,juan,nxt,row=sys.argv[1:5]
R='/home/claude/25history/'
n=len(glob.glob(R+'人物/后汉书/*.md'))
f=R+'scripts/批次/README.md'; s=open(f).read()
i=s.index('| fm.py'); s=s[:i]+f'| batch{b} | {row} |\n'+s[i:]; open(f,'w').write(s)
f=R+'HANDOFF.md'; s=open(f).read()
s=re.sub(r'- \*\*后汉书\*\*：卷1上～\S+ 完成，人物文件 \d+ 个，批次做到 batch\d+', f'- **后汉书**：卷1上～{juan} 完成，人物文件 {n} 个，批次做到 batch{b}', s)
s=re.sub(r'\*\*下一步\*\*：后汉书卷[^。]*。', f'**下一步**：后汉书卷{nxt}。', s)
open(f,'w').write(s)
