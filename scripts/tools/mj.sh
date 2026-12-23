#!/usr/bin/env bash
# 三国志核名：mj.sh 卷 名… ；分“已有”“新”两类，简短输出
python3 "$(dirname "$0")/mingdan.py" 三国志 "$@" | awk -F'|' '{if($4!=""){print "有 "$1"|"$3"|"substr($4,1,150)}else n=n" "$1"("$3")"}END{print "新"n}'
