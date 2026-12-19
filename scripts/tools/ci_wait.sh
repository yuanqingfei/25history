#!/usr/bin/env bash
# 等最近一次“构建并发布网站”结束并显示结果（一次约 12—15 分钟；新推送会取消旧的运行）。
# 只能用 gh 的 REST 子命令（本环境 GraphQL 403 时，gh run list 仍可用）。
for i in $(seq 80); do
  r=$(gh run list -L1 --json status,conclusion,headSha -q '.[0].status+" "+.[0].conclusion+" "+.[0].headSha[:8]')
  case "$r" in completed*) echo "$r"; exit 0;; esac
  sleep 15
done
echo "超时：$r"
