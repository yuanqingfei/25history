#!/usr/bin/env bash
# 按 scripts/dibens.tsv 获取主底本（含补卷），转为简体工作文本放到 sources/<书名>/（繁体原本在 sources/_繁/）。
# 用法: scripts/fetch_sources.sh              获取 已用书目（被传记引用到的书，见 scripts/used_books.txt）
#       scripts/fetch_sources.sh 全部         获取全部 25 部
#       scripts/fetch_sources.sh 宋史 明史    获取指定的书
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .cache sources

# tls-texts 上游 2026-12-03（512d879）删去 data/KR/KR2/KR2a/ 下的旧格式文本，改为 data/tls/ 下另一种切分的本子，
# 与本项目的段落编号不合，故固定在删除前的一次提交。
TLS_PIN=69af2d20940808b8e83a04578b65666dafea7c9e
tls() { # $1=KR编号 $2=书名
  D=.cache/tls-texts
  if [ ! -d "$D/.git" ]; then
    git clone -q --filter=blob:none --sparse --no-checkout https://github.com/tls-kr/tls-texts "$D"
    git -C "$D" sparse-checkout set --no-cone "/LICENSE.md"
    git -C "$D" checkout -q "$TLS_PIN"
  fi
  git -C "$D" sparse-checkout add "/data/KR/KR2/KR2a/$1.xml"
  python3 -I scripts/import_tls.py "$D/data/KR/KR2/KR2a/$1.xml" "$2"
}
wiki() { # $1=维基书名 $2=书名 [$3=卷范围]
  if [ ! -d "底本/维基文库/$1" ]; then
    echo "！底本/维基文库/$1 不存在：先在 GitHub Actions 运行“下载维基文库底本”"; return 1
  fi
  python3 -I scripts/import_wikisource.py "$1" "$2" ${3:+--only $3}
}

beixuan() { # $1=书名 $2=备选底本说明（wenku:仓库 / daizhige:书名 / kanripo:KR编号）→ sources/_备/<书名>/
  IFS=: read -r kind arg <<< "$2"
  case "$kind" in
    wenku)
      [ -d ".cache/$arg/.git" ] || git clone -q --depth 1 "https://github.com/wenku/$arg" ".cache/$arg"
      rm -rf "sources/_备/$1"; mkdir -p "sources/_备/$1"; cp .cache/"$arg"/zh-tw/[0-9]*.md "sources/_备/$1/"
      echo "$1：备选（wenku）$(ls sources/_备/$1 | wc -l) 卷" ;;
    daizhige)
      D=.cache/daizhige
      if [ ! -d "$D/.git" ]; then
        git clone -q --depth 1 --filter=blob:none --sparse https://github.com/garychowcmu/daizhigev20 "$D"
        git -C "$D" sparse-checkout set --no-cone "/README.md"
      fi
      git -C "$D" sparse-checkout add "/史藏/正史/$arg.txt"
      rm -rf "sources/_备/$1"; mkdir -p "sources/_备/$1"      # 对校按全文定位，不需分卷：整书一个文件
      { echo "# $arg（殆知阁）"; echo; cat "$D/史藏/正史/$arg.txt"; } > "sources/_备/$1/001.md"
      echo "$1：备选（殆知阁，整书）" ;;
    kanripo)
      [ -d ".cache/$arg/.git" ] || git clone -q --depth 1 "https://github.com/kanripo/$arg" ".cache/$arg"
      python3 -I scripts/import_kanripo.py ".cache/$arg" "$1" ;;
  esac
}

if [ "${1:-}" = "备选" ]; then          # scripts/fetch_sources.sh 备选 [书名...]：获取备选底本供对校
  shift
  if [ $# -eq 0 ]; then mapfile -t BOOKS < <(grep -v '^#' scripts/dibens.tsv | cut -f1); else BOOKS=("$@"); fi
  for b in "${BOOKS[@]}"; do
    spec=$(grep -P "^$b\t" scripts/dibens.tsv | cut -f4); [ -n "$spec" ] && beixuan "$b" "$spec"
  done
  exit 0
fi

if [ $# -eq 0 ]; then mapfile -t BOOKS < scripts/used_books.txt
elif [ "$1" = "全部" ]; then mapfile -t BOOKS < <(grep -v '^#' scripts/dibens.tsv | cut -f1)
else BOOKS=("$@"); fi

for b in "${BOOKS[@]}"; do
  line=$(grep -P "^$b\t" scripts/dibens.tsv)
  main=$(echo "$line" | cut -f2); extra=$(echo "$line" | cut -f3); tables=$(echo "$line" | cut -f5)
  case "$main" in
    TLS:*) tls "${main#TLS:}" "$b" ;;
    维基文库:*) wiki "${main#维基文库:}" "$b" ;;
  esac
  if [ -n "$extra" ]; then
    IFS=: read -r _ w rng <<< "$extra"; wiki "$w" "$b" "$rng"
  fi
  if [ -n "$tables" ]; then
    IFS=: read -r _ w rng <<< "$tables"; python3 -I scripts/import_tables.py "$b" "$w" "$rng"
  fi
  python3 -I scripts/jianti.py "$b"     # 转简体；繁体保留在 sources/_繁/
  python3 -I scripts/fix_ids.py "sources/_繁/$b" "sources/$b"   # IDS 换为字（见 ids_fix.tsv、ids_map.tsv）
  python3 -I scripts/apply_jiaokan_jian.py "$b"
  python3 -I scripts/apply_louzi.py "$b"            # 补源文件漏字、乱码（见 louzi.tsv）
done
