#!/usr/bin/env bash
# 构建玄穹全部包并生成仓库索引
set -euo pipefail
cd "$(dirname "$0")/.."

OUT="${1:-dist}"
rm -rf "$OUT"
mkdir -p "$OUT"

for pkg in distro/packages/*/; do
  [ -f "$pkg/manifest.json" ] || continue
  echo "==> 构建 $pkg"
  python3 -m xqpkg build "$pkg" -o "$OUT"
done

echo "==> 生成仓库索引"
python3 -m xqpkg index "$OUT" -o repo/index.json

echo "==> 校验全部产物"
for f in "$OUT"/*.xqp; do
  python3 -m xqpkg verify "$f"
done

echo "完成：$OUT"
