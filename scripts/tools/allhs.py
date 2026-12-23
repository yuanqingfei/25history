# 用法：allhs.py 编号 [互见书前缀,...]：把该人未复核命中全部收入后世（列在第二参数中的书收入互见）
import sys,subprocess
pid=sys.argv[1]; hxb=tuple(sys.argv[2].split(',')) if len(sys.argv)>2 else ()
out=subprocess.run(['python3','scripts/scanreview.py','列出',pid],capture_output=True,text=True,cwd='/home/claude/25history').stdout
L=[l.split('|')[:2] for l in out.split('\n')[1:] if '|' in l]
hx=[i for i,s in L if hxb and s.startswith(hxb)]; hs=[i for i,s in L if i not in hx]
parts=[]
if hx: parts.append('互见 '+','.join(hx))
if hs: parts.append('后世 '+','.join(hs))
print(pid+' '+(' ; '.join(parts) if parts else '无'))
