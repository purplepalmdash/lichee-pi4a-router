#!/bin/bash
# 备份 Lichee Pi 4A 软路由配置（#0011）
# 用法：sudo bash backup-config.sh
# 产物：/root/router-backups/router-config-<时间戳>.tar.gz（含凭据，仅 root 可读，禁止入库）
set -euo pipefail
umask 077

BACKUP_DIR="${BACKUP_DIR:-/root/router-backups}"
TS="$(date +%Y%m%d-%H%M%S)"
OUT="$BACKUP_DIR/router-config-${TS}.tar.gz"

FILES=(
  etc/nftables.conf
  etc/sysctl.d/99-lichee-router.conf
  etc/dnsmasq-lan.conf
  etc/hostapd/lan.conf
  etc/systemd/system/default.target
  etc/systemd/system/dnsmasq-lan.service
  etc/systemd/system/hostapd-lan.service
  etc/systemd/system/v2raya.service.d/override.conf
  etc/systemd/system/multi-user.target.wants/dnsmasq-lan.service
  etc/systemd/system/multi-user.target.wants/hostapd-lan.service
  etc/systemd/system/multi-user.target.wants/v2raya.service
  etc/systemd/system/sysinit.target.wants/nftables.service
  etc/NetworkManager/system-connections/lan-bridge.nmconnection
  etc/NetworkManager/system-connections/lan-port-end0.nmconnection
  etc/NetworkManager/conf.d/99-unmanaged-wlan0.conf
  etc/v2raya
  etc/luci-lite
  etc/nftables.d
)

if [ "$(id -u)" -ne 0 ]; then
  echo "需要 root 运行（sudo bash $0）" >&2
  exit 1
fi

mkdir -p "$BACKUP_DIR"
cd /

tar -czf "$OUT" "${FILES[@]}"
sha256sum "$OUT" > "$OUT.sha256"
tar -tzf "$OUT" > "$OUT.list"

echo "backup: $OUT"
echo "sha256: $(cut -d' ' -f1 "$OUT.sha256")"
echo "files:  $(wc -l < "$OUT.list")"