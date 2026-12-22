#!/bin/bash
# 从备份包恢复 Lichee Pi 4A 软路由配置（#0011）
# 用法：
#   sudo bash restore-config.sh <backup.tar.gz>                         # 恢复到本机（/）
#   sudo bash restore-config.sh <backup.tar.gz> --root /tmp/drill       # 演练：只恢复到指定根目录
#   sudo bash restore-config.sh <backup.tar.gz> --only etc/dnsmasq-lan.conf   # 只恢复指定路径（可重复）
#   sudo bash restore-config.sh <backup.tar.gz> --apply                 # 恢复后重新加载并重启服务（仅 / 有效）
set -euo pipefail

usage() {
  echo "用法: $0 <backup.tar.gz> [--root DIR] [--only PATH]... [--apply]" >&2
  exit 1
}

[ $# -ge 1 ] || usage
BACKUP="$1"; shift
ROOT="/"
APPLY=0
ONLY=()
while [ $# -gt 0 ]; do
  case "$1" in
    --root) ROOT="${2:?需要目录参数}"; shift 2 ;;
    --only) ONLY+=("${2:?需要路径参数}"); shift 2 ;;
    --apply) APPLY=1; shift ;;
    -h|--help) usage ;;
    *) echo "未知参数: $1" >&2; usage ;;
  esac
done

if [ "$(id -u)" -ne 0 ] && [ "$ROOT" = "/" ]; then
  echo "恢复到 / 需要 root 运行" >&2
  exit 1
fi
[ -f "$BACKUP" ] || { echo "备份文件不存在: $BACKUP" >&2; exit 1; }

if [ -f "$BACKUP.sha256" ]; then
  (cd "$(dirname "$BACKUP")" && sha256sum -c "$(basename "$BACKUP").sha256")
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
tar -xzf "$BACKUP" -C "$TMP"

if [ ${#ONLY[@]} -eq 0 ]; then
  if [ "$ROOT" = "/" ]; then
    cp -a "$TMP"/. /
  else
    mkdir -p "$ROOT"
    cp -a "$TMP"/. "$ROOT"/
  fi
  echo "restored to $ROOT ($(tar -tzf "$BACKUP" | wc -l) entries)"
else
  count=0
  for p in "${ONLY[@]}"; do
    [ -e "$TMP/$p" ] || [ -L "$TMP/$p" ] || { echo "备份里没有: $p" >&2; exit 1; }
    while IFS= read -r -d '' f; do
      target="$ROOT/${f#./}"
      mkdir -p "$(dirname "$target")"
      cp -a "$TMP/$f" "$target"
      count=$((count + 1))
    done < <(cd "$TMP" && find "$p" \( -type f -o -type l \) -print0)
  done
  echo "restored ${#ONLY[@]} path(s) ($count entries) to $ROOT"
fi

if [ "$APPLY" -eq 1 ] && [ "$ROOT" = "/" ]; then
  [ -f /etc/sysctl.d/99-lichee-router.conf ] && sysctl -p /etc/sysctl.d/99-lichee-router.conf || true
  nft -c -f /etc/nftables.conf && nft -f /etc/nftables.conf || true
  for s in NetworkManager dnsmasq-lan hostapd-lan v2raya; do
    service "$s" restart >/dev/null 2>&1 || true
  done
  echo "services reloaded"
fi