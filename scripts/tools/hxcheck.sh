#!/usr/bin/env bash
# 列出本批次改动、但批次文件中未点名的人物文件及其新增首条互见，用于排查自动互见误中。
# 用法：scripts/tools/hxcheck.sh scripts/批次/batchNNN.py
cd "$(dirname "$0")/../.."
git status --short | grep "^ M" | cut -c4- | grep "人物/.*\.md" | while read f; do
  n=$(basename "$f" .md)
  grep -q "\"$n\"" "$1" && continue
  l=$(git diff -U0 "$f" | grep '^+- ' | head -1 | cut -c3-70)
  echo "$n｜$l"
done
