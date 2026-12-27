#!/usr/bin/env bash
# 前回公開した exhibitions.json を gh-pages から docs/data に復元する。
# scripts.main はこのファイルを引き継ぎ元として、会期中の展示を残す。
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"
output=docs/data/exhibitions.json

# --exit-code はブランチが無いとき 2 を返す。通信エラーなどそれ以外の失敗では、
# 古いデータで公開データを上書きしないように中断する。
status=0
git ls-remote --exit-code --heads origin refs/heads/gh-pages >/dev/null || status=$?
if [ "$status" -eq 2 ]; then
  echo "gh-pages がまだ無いため、リポジトリ内のデータを引き継ぎます"
  exit 0
elif [ "$status" -ne 0 ]; then
  echo "gh-pages を確認できませんでした" >&2
  exit "$status"
fi

git fetch --depth=1 origin refs/heads/gh-pages
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
git show FETCH_HEAD:data/exhibitions.json >"$tmp"
mkdir -p "$(dirname "$output")"
cp "$tmp" "$output"
echo "前回の公開データを復元しました"
