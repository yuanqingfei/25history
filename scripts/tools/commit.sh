#!/usr/bin/env bash
# 在 scripts/批次/README.md 表格末尾加一行，提交并推送到 main。
# 用法：scripts/tools/commit.sh "| batch154 | 汉书卷20 古今人表 |" "汉书卷20 古今人表：……"
# 提交署名：环境变量 COMMIT_NAME / COMMIT_EMAIL（默认 Claude），COMMIT_TRAILER 为说明末尾的署名行（可空）。
set -e
cd "$(dirname "$0")/../.."
row="$1"; msg="$2"
if [ -n "$row" ]; then
python3 - "$row" <<'PY'
import sys,re
p='scripts/批次/README.md'; L=open(p,encoding='utf-8').read().split('\n')
idx=max(i for i,l in enumerate(L) if re.match(r'^\| batch\d+ \|',l))
L.insert(idx+1, sys.argv[1]); open(p,'w',encoding='utf-8').write('\n'.join(L))
PY
fi
NAME="${COMMIT_NAME:-Claude}"; EMAIL="${COMMIT_EMAIL:-noreply@anthropic.com}"
full="$msg"; [ -n "$COMMIT_TRAILER" ] && full="$msg

$COMMIT_TRAILER"
git add -A
git -c user.name="$NAME" -c user.email="$EMAIL" commit -qm "$full"
git -c push.negotiate=true push -q
git log --oneline -1 | cut -c1-60
