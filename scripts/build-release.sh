#!/bin/bash
# 构建面向新用户的交付包（tar.gz）
# 用法：bash scripts/build-release.sh [输出路径]
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION="${VERSION:-0.2.0}"
OUT="${1:-dist/lichee-pi4a-router-v${VERSION}.tar.gz}"
mkdir -p "$(dirname "$OUT")"
tar -czf "$OUT" \
  --exclude='__pycache__' --exclude='*.pyc' --exclude='.temp' --exclude='dist' \
  README.md ROADMAP.md CHANGELOG.md install.sh docs configs dashboard scripts vendor
sha256sum "$OUT" > "$OUT.sha256"
echo "built:   $OUT"
echo "sha256:  $(cut -d' ' -f1 "$OUT.sha256")"
echo "size:    $(du -h "$OUT" | cut -f1)"
echo "files:   $(tar -tzf "$OUT" | wc -l)"