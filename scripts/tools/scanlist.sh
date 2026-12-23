#!/usr/bin/env bash
# 列出给定编号前缀（可多个）尚未复核的全史扫描命中，写入 /tmp/s.txt，并打印每人命中数。
cd "$(dirname "$0")/../.."
python3 scripts/rescan_flag.py >/dev/null
for p in "$@"; do python3 scripts/scanreview.py 列出 "$p"; done > /tmp/s.txt
awk '/^## /{if(n)print c"\t"n; n=$2" "$3; c=0; next}{c++}END{if(n)print c"\t"n}' /tmp/s.txt | sort -rn | cut -c1-40
