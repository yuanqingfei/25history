#!/usr/bin/env bash
# 每卷立传后的标准流水线：同步人物表 → 重排定位符 → 原文反向链接 → 索引 → 只校验本次改动的人物/家族文件。
# 用法：scripts/tools/vchg.sh        （全量校验用 python3 scripts/verify.py，较慢）
set -e
cd "$(dirname "$0")/../.."
python3 scripts/sync_roster.py >/dev/null
python3 scripts/reanchor.py >/dev/null
python3 scripts/build_yuanwen.py >/dev/null
python3 scripts/index.py >/dev/null
files=$(git -c core.quotepath=false status --porcelain -uall | awk '{print $2}' | grep -E '^(人物|家族)/.*\.md$' || true)
if [ -n "$files" ]; then
  out=$(python3 scripts/verify.py $files 2>&1 | grep -v "^警告" | tail -2); echo "$out"
  echo "$out" | grep -q "错误 0 处" || { echo "校验有错误，勿提交"; exit 1; }
else echo "无人物/家族文件改动"; fi
