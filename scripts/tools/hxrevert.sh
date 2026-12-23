# 用法：rv.sh 名1 名2 ...：撤销这些人物文件的改动，并加入 skipcommon.COMMON
cd /home/claude/25history
for n in "$@"; do git checkout -q $(ls 人物/*/"$n".md); done
python3 - "$@" <<'PY'
import sys
f='/home/claude/25history/scripts/批次/skipcommon.py'; s=open(f).read()
add=[n for n in sys.argv[1:] if f'"{n}",' not in s]
s=s.rstrip()[:-1]+''.join(f'    "{n}",\n' for n in add)+')\n'; open(f,'w').write(s)
PY
