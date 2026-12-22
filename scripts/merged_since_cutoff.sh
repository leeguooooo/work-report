#!/usr/bin/env bash
# 列出截止点之后合进部署分支（默认 test）的自己的分支（自己合的，或机器人合的、来自自己 fork 的），及分支内提交标题和禅道编号。
# 截止点存在 ~/.config/work-report/cutoffs/<repo>.<branch>，一行一个 sha。
#
#   merged_since_cutoff.sh [--repo <path>] [--branch test] [--author <名字>]
#   merged_since_cutoff.sh --mark      # 日报定稿后：把截止点挪到本次列出的最后一个合并
#   merged_since_cutoff.sh --since <sha>   # 手动指定起点（不读截止点文件）
set -euo pipefail

REPO="$PWD"; BRANCH="test"; AUTHOR=""; MARK=0; SINCE=""
while [ $# -gt 0 ]; do
  case "$1" in
    --repo) REPO="$2"; shift 2;;
    --branch) BRANCH="$2"; shift 2;;
    --author) AUTHOR="$2"; shift 2;;
    --since) SINCE="$2"; shift 2;;
    --mark) MARK=1; shift;;
    -h|--help) sed -n 2,8p "$0"; exit 0;;
    *) echo "未知参数 $1" >&2; exit 2;;
  esac
done

cd "$REPO"
NAME="$(basename "$(git rev-parse --show-toplevel)")"
STATE_DIR="$HOME/.config/work-report/cutoffs"; mkdir -p "$STATE_DIR"
STATE="$STATE_DIR/$NAME.$BRANCH"

git fetch -q origin "$BRANCH"
TIP="origin/$BRANCH"

if [ -z "$SINCE" ]; then
  if [ -s "$STATE" ]; then SINCE="$(cat "$STATE")"
  else
    echo "✗ 没有截止点（$STATE）。第一次用 --since <sha> 指定起点，或 --since \"\$(git log $TIP --first-parent --until=midnight -1 --format=%H)\" 从今天零点起。" >&2
    exit 1
  fi
fi

# 作者：合并提交的作者，默认按 git user.name 模糊匹配
if [ -z "$AUTHOR" ]; then AUTHOR="$(git config user.name)"; fi

# 两种都算自己的：合并提交作者是自己；或由合并机器人合、但分支来自自己的 fork
# （标题形如 "Merge branch 'x' of <fork 所有者>/<仓库> into test"）。fork 名按作者名模糊匹配，与 --author 同口径。
MERGES="$(git log "$TIP" --first-parent --merges --format='%H%x09%an%x09%s' "$SINCE..$TIP" \
  | awk -F'\t' -v a="$AUTHOR" '
      index(tolower($2), tolower(a)) { print $1; next }
      match($3, / of [^ \/]+\//) { owner = substr($3, RSTART + 4, RLENGTH - 5); if (index(tolower(owner), tolower(a))) print $1 }')"
if [ -z "$MERGES" ]; then echo "（截止点 ${SINCE:0:8} 之后没有 $AUTHOR 合进 $BRANCH 的分支）"; exit 0; fi

LAST=""
# 按时间正序输出
for m in $(tac <<<"$MERGES" 2>/dev/null || tail -r <<<"$MERGES"); do
  LAST="$m"
  subj="$(git log -1 --format=%s "$m")"
  br="$(sed -E "s/^Merge branch '([^']+)'.*/\1/" <<<"$subj")"
  when="$(TZ=Asia/Tokyo git log -1 --format=%ad --date=format:'%m-%d %H:%M' "$m")"
  commits="$(git log --no-merges --format=%s "$m^1..$m^2")"
  ids="$( { grep -oE 'zt[0-9]+' <<<"$br" | sed 's/zt//' || true; grep -oE '禅道[[:space:]]*#?[0-9]+' <<<"$commits" | grep -oE '[0-9]+' || true; } | sort -u | tr '\n' ' ' | sed 's/ $//')"
  echo "== ${m:0:8} $when $br${ids:+  [禅道 $ids]}"
  sed 's/^/   /' <<<"$commits"
done

echo
echo "截止点候选：${LAST:0:8}（本次最后一个合并）。日报定稿后跑 --mark 记下。"
if [ "$MARK" = 1 ]; then echo "$LAST" > "$STATE"; echo "✓ 截止点已记为 ${LAST:0:8} → $STATE"; fi