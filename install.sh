#!/bin/bash
# Lichee Pi 4A 软路由一键安装脚本（适用于 Sipeed Lichee Pi 4A / TH1520 / Debian 13 revyos）
#
# 用法（在板子上以 root 运行）：
#   sudo bash install.sh [选项]
#
# 选项：
#   --lan-ip IP           LAN 网关地址（默认 10.171.172.1）
#   --lan-prefix N       LAN 前缀（默认 24）
#   --dhcp-start IP      DHCP 起始地址（默认自动按 LAN 计算 .100）
#   --dhcp-end IP        DHCP 结束地址（默认自动 .250）
#   --lease-hours N      DHCP 租期小时（默认 12）
#   --ssid NAME          WiFi SSID（默认 LicheePi-4A）
#   --wifi-password PWD  WiFi 密码（8–63 可打印 ASCII；留空自动生成）
#   --admin-password PWD 2018 面板管理密码（留空自动生成）
#   --hostapd-deb PATH   本地 hostapd riscv64 deb（默认用 vendor/ 或联网下载）
#   --v2raya-deb PATH    本地 v2rayA riscv64 deb（默认联网下载 2.5.18）
#   --keep-desktop       保留 XFCE/lightdm 桌面（默认精简为无桌面路由器）
#   -h, --help           显示帮助
#
# 安装完成后会在终端和 /root/router-install-info.txt（600）打印：
#   LAN 地址、WiFi SSID/密码、2018 管理密码、后续 v2rayA 配置步骤。
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VERSION="0.2.0"
export DEBIAN_FRONTEND=noninteractive

LAN_IP="10.171.172.1"
LAN_PREFIX="24"
DHCP_START=""
DHCP_END=""
LEASE_HOURS="12"
WIFI_SSID="LicheePi-4A"
WIFI_PASSWORD=""
ADMIN_PASSWORD=""
HOSTAPD_DEB=""
V2RAYA_DEB=""
KEEP_DESKTOP=0
DNS1="223.5.5.5"
DNS2="180.76.76.76"

HOSTAPD_URL="https://mirrors.tuna.tsinghua.edu.cn/debian/pool/main/w/wpa/hostapd_2.10-24%2Bdeb13u1_riscv64.deb"
HOSTAPD_SHA="cb66b844e7312ed1852c38346916e3da1c1bd856f8c689f07c67dce3dd409384"
V2RAYA_URL="https://github.com/v2rayA/v2rayA/releases/download/v2.5.18/installer_debian_riscv64_2.5.18.deb"
V2RAYA_API_URL="https://api.github.com/repos/v2rayA/v2rayA/releases/assets/895698035"
V2RAYA_SHA="b7f2cea94440671c6c85e49739118d3c9c80b90ef57e9b93813007aa7ff9562e"

usage() {
  cat <<'EOF'
Lichee Pi 4A 软路由一键安装脚本（Sipeed Lichee Pi 4A / TH1520 / Debian 13 revyos）

用法（在板子上以 root 运行）：
  sudo bash install.sh [选项]

选项：
  --lan-ip IP           LAN 网关地址（默认 10.171.172.1）
  --lan-prefix N        LAN 前缀（默认 24）
  --dhcp-start IP       DHCP 起始地址（默认自动按 LAN 计算 .100）
  --dhcp-end IP         DHCP 结束地址（默认自动 .250）
  --lease-hours N       DHCP 租期小时（默认 12）
  --ssid NAME           WiFi SSID（默认 LicheePi-4A）
  --wifi-password PWD   WiFi 密码（8–63 可打印 ASCII；留空自动生成）
  --admin-password PWD  2018 面板管理密码（留空自动生成）
  --hostapd-deb PATH    本地 hostapd riscv64 deb（默认用 vendor/ 或联网下载）
  --v2raya-deb PATH     本地 v2rayA riscv64 deb（默认联网下载 2.5.18）
  --keep-desktop        保留 XFCE/lightdm 桌面（默认精简为无桌面路由器）
  -h, --help            显示帮助

安装完成后会在终端与 /root/router-install-info.txt（600）打印：
  LAN 地址、WiFi SSID/密码、2018 管理密码、后续 v2rayA 配置步骤。
EOF
  exit 0
}

while [ $# -gt 0 ]; do
  case "$1" in
    --lan-ip) LAN_IP="${2:?}"; shift 2 ;;
    --lan-prefix) LAN_PREFIX="${2:?}"; shift 2 ;;
    --dhcp-start) DHCP_START="${2:?}"; shift 2 ;;
    --dhcp-end) DHCP_END="${2:?}"; shift 2 ;;
    --lease-hours) LEASE_HOURS="${2:?}"; shift 2 ;;
    --ssid) WIFI_SSID="${2:?}"; shift 2 ;;
    --wifi-password) WIFI_PASSWORD="${2:?}"; shift 2 ;;
    --admin-password) ADMIN_PASSWORD="${2:?}"; shift 2 ;;
    --hostapd-deb) HOSTAPD_DEB="${2:?}"; shift 2 ;;
    --v2raya-deb) V2RAYA_DEB="${2:?}"; shift 2 ;;
    --keep-desktop) KEEP_DESKTOP=1; shift ;;
    -h|--help) usage ;;
    *) echo "未知参数: $1" >&2; usage ;;
  esac
done

log() { printf '\n[install] %s\n' "$*"; }
die() { printf '\n[install] 错误: %s\n' "$*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || die "请用 root 运行：sudo bash install.sh"
command -v python3 >/dev/null 2>&1 || die "缺少 python3（revyos 镜像自带，请先安装）"
ARCH="$(uname -m)"
[ "$ARCH" = "riscv64" ] || die "本安装包面向 RISC-V（riscv64），当前架构为 $ARCH"
for i in end0 end1 wlan0; do
  [ -e "/sys/class/net/$i" ] || die "找不到网卡 $i（需要 Lichee Pi 4A 的 end0/end1/wlan0）"
done
[ -d "$REPO_DIR/dashboard/luci-lite" ] || die "安装包不完整：缺少 dashboard/luci-lite（请在解压后的项目根目录运行）"

# ---- 参数校验与默认值计算 ----
NL_LEASE="$LEASE_HOURS"
DERIVED="$(python3 - "$LAN_IP" "$LAN_PREFIX" "$DHCP_START" "$DHCP_END" "$NL_LEASE" "$WIFI_SSID" "$WIFI_PASSWORD" "$ADMIN_PASSWORD" <<'PY'
import sys, ipaddress, secrets, shlex
lan_ip, prefix, ds, de, lease, ssid, wpw, apw = sys.argv[1:9]
try:
    iface = ipaddress.ip_interface("%s/%s" % (lan_ip, prefix))
except Exception as e:
    raise SystemExit("LAN 地址/前缀无效: %s" % e)
net = iface.network
if iface.ip in (net.network_address, net.broadcast_address):
    raise SystemExit("LAN 地址不能是网络地址或广播地址")
base = int(net.network_address); top = int(net.broadcast_address) - 1; gw = int(iface.ip)
def usable(x): return base + 1 <= x <= top and x != gw
def parse_ip(s):
    try: return int(ipaddress.IPv4Address(s))
    except Exception: raise SystemExit("DHCP 地址无效: %s" % s)
if not ds or not de:
    s, e = base + 100, base + 250
    if not (usable(s) and usable(e) and s <= e):
        if gw - base - 1 >= 2: s, e = base + 1, gw - 1
        elif top - gw >= 2: s, e = gw + 1, top
        else: raise SystemExit("子网太小，请用 --dhcp-start/--dhcp-end 指定")
else:
    s, e = parse_ip(ds), parse_ip(de)
    for label, v in (("起始", s), ("结束", e)):
        if not usable(v):
            raise SystemExit("DHCP %s地址无效（需在子网内且非网关/网络/广播）: %s" % (label, ipaddress.IPv4Address(v)))
    if s > e:
        raise SystemExit("DHCP 起始地址不能大于结束地址")
if lease != str(int(lease)) or not (1 <= int(lease) <= 87600):
    raise SystemExit("租期必须为 1–87600 的整数小时")
if not ssid or len(ssid.encode("utf-8")) > 32 or any(ord(c) < 32 for c in ssid):
    raise SystemExit("WiFi SSID 无效（1–32 字节，不含控制字符）")
if not wpw:
    wpw = secrets.token_urlsafe(9)
if not (8 <= len(wpw) <= 63) or any(not (32 <= ord(c) <= 126) for c in wpw):
    raise SystemExit("WiFi 密码需为 8–63 个可打印 ASCII 字符")
if not apw:
    apw = secrets.token_urlsafe(9)
print("LAN_IP=%s" % shlex.quote(str(iface.ip)))
print("LAN_PREFIX=%s" % shlex.quote(str(net.prefixlen)))
print("LAN_NETMASK=%s" % shlex.quote(str(net.netmask)))
print("LAN_CIDR=%s" % shlex.quote(str(net.with_prefixlen)))
print("DHCP_START=%s" % shlex.quote(str(ipaddress.IPv4Address(s))))
print("DHCP_END=%s" % shlex.quote(str(ipaddress.IPv4Address(e))))
print("LEASE_HOURS=%s" % shlex.quote(str(int(lease))))
print("WIFI_PASSWORD=%s" % shlex.quote(str(wpw)))
print("ADMIN_PASSWORD=%s" % shlex.quote(str(apw)))
PY
)" || die "参数校验失败"
eval "$DERIVED"

# ---- 工具函数 ----
download_file() {
  local url="$1" dst="$2"
  python3 - "$url" "$dst" <<'PY'
import sys, urllib.request
url, dst = sys.argv[1], sys.argv[2]
req = urllib.request.Request(url, headers={"User-Agent": "lichee-pi4a-router-installer", "Accept": "application/octet-stream"})
with urllib.request.urlopen(req, timeout=180) as r, open(dst, "wb") as f:
    while True:
        b = r.read(1 << 20)
        if not b: break
        f.write(b)
PY
}

check_sha256() {
  local file="$1" want="$2"
  local got
  got="$(sha256sum "$file" | awk '{print $1}')"
  [ "$got" = "$want" ] || die "SHA256 校验失败: $file（期望 $want，实际 $got）"
}

apt_install_missing() {
  local pkgs=()
  for p in "$@"; do
    dpkg -s "$p" >/dev/null 2>&1 || pkgs+=("$p")
  done
  if [ ${#pkgs[@]} -gt 0 ]; then
    log "安装 apt 软件包: ${pkgs[*]}"
    apt-get update -qq || true
    apt-get install -y -qq "${pkgs[@]}" || die "apt 安装失败: ${pkgs[*]}"
  fi
}

# ---- 1. 依赖软件 ----
log "步骤 1/8：检查 / 安装依赖（nftables、dnsmasq-base、hostapd、v2rayA）"
apt_install_missing nftables dnsmasq-base network-manager python3

if [ ! -x /usr/sbin/hostapd ]; then
  if [ -z "$HOSTAPD_DEB" ]; then
    if [ -f "$REPO_DIR/vendor/hostapd_2.10-24+deb13u1_riscv64.deb" ]; then
      HOSTAPD_DEB="$REPO_DIR/vendor/hostapd_2.10-24+deb13u1_riscv64.deb"
    else
      HOSTAPD_DEB="/tmp/hostapd_2.10-24+deb13u1_riscv64.deb"
      download_file "$HOSTAPD_URL" "$HOSTAPD_DEB" || die "hostapd 下载失败；可用 --hostapd-deb 指定本地 .deb"
    fi
  fi
  check_sha256 "$HOSTAPD_DEB" "$HOSTAPD_SHA"
  # Debian trixie hostapd 2.10 依赖的 libnl 库通常已随系统存在
  dpkg -i "$HOSTAPD_DEB" || { apt-get -f install -y -qq || true; dpkg -i "$HOSTAPD_DEB"; } || die "hostapd 安装失败"
fi

if [ ! -x /usr/bin/v2raya ] || [ ! -x /usr/bin/v2raya_core ]; then
  if [ -z "$V2RAYA_DEB" ] && [ -f "$REPO_DIR/vendor/v2raya_2.5.18_riscv64.deb" ]; then
    V2RAYA_DEB="$REPO_DIR/vendor/v2raya_2.5.18_riscv64.deb"
  fi
  if [ -z "$V2RAYA_DEB" ]; then
    V2RAYA_DEB="/tmp/v2raya_2.5.18_riscv64.deb"
    log "下载 v2rayA 2.5.18 riscv64 deb（约 31MB）..."
    download_file "$V2RAYA_URL" "$V2RAYA_DEB" || {
      log "直接从 release 下载失败，改用 GitHub API asset 地址重试..."
      download_file "$V2RAYA_API_URL" "$V2RAYA_DEB"
    } || die "v2rayA 下载失败。可在电脑下载 installer_debian_riscv64_2.5.18.deb 后传到板子并用 --v2raya-deb 指定。"
  fi
  check_sha256 "$V2RAYA_DEB" "$V2RAYA_SHA"
  dpkg -i "$V2RAYA_DEB" || { apt-get -f install -y -qq || true; dpkg -i "$V2RAYA_DEB"; } || die "v2rayA 安装失败"
fi

# ---- 2. 部署配置与代码 ----
log "步骤 2/8：写入配置（LAN=$LAN_IP/$LAN_PREFIX, DHCP=$DHCP_START-$DHCP_END/${LEASE_HOURS}h, SSID=$WIFI_SSID）"
install -d /etc/luci-lite /etc/nftables.d /usr/local/lib/luci-lite /etc/systemd/system/v2raya.service.d /etc/NetworkManager/conf.d /etc/hostapd /var/lib/misc

# sysctl
install -m644 "$REPO_DIR/configs/sysctl.d/99-lichee-router.conf" /etc/sysctl.d/99-lichee-router.conf
sysctl -p /etc/sysctl.d/99-lichee-router.conf >/dev/null || true

# nftables（按 LAN 网段替换）
sed "s|10\\.171\\.172\\.0/24|$LAN_CIDR|g" "$REPO_DIR/configs/nftables.conf" > /etc/nftables.conf
install -m644 "$REPO_DIR/configs/nftables.d/port-forwards.nft" /etc/nftables.d/port-forwards.nft

# dnsmasq-lan
cat > /etc/dnsmasq-lan.conf <<EOF
# Lichee Pi 4A LAN DNS/DHCP（由 install.sh 生成）
interface=br0
bind-interfaces

dhcp-range=${DHCP_START},${DHCP_END},${LAN_NETMASK},${LEASE_HOURS}h
dhcp-authoritative
dhcp-option=option:router,${LAN_IP}
dhcp-option=option:dns-server,${DNS1},${DNS2}
dhcp-leasefile=/var/lib/misc/dnsmasq.leases

no-resolv
server=${DNS1}
server=${DNS2}

cache-size=1000
domain-needed
bogus-priv
EOF
chmod 644 /etc/dnsmasq-lan.conf

# hostapd（密码本地，mode 600，不入库）
cat > /etc/hostapd/lan.conf <<EOF
interface=wlan0
driver=nl80211
ctrl_interface=/run/hostapd
ctrl_interface_group=0
bridge=br0

ssid=${WIFI_SSID}
utf8_ssid=1
hw_mode=g
channel=6
country_code=CN
ieee80211n=1
wmm_enabled=1

auth_algs=1
ignore_broadcast_ssid=0
wpa=2
wpa_key_mgmt=WPA-PSK
rsn_pairwise=CCMP
wpa_passphrase=${WIFI_PASSWORD}
EOF
chmod 600 /etc/hostapd/lan.conf

# 2018 面板管理密码与默认值（600，不入库）
printf '%s\n' "$ADMIN_PASSWORD" > /etc/luci-lite/admin_password
chmod 600 /etc/luci-lite/admin_password
python3 - "$LAN_IP" "$LAN_NETMASK" "$DHCP_START" "$DHCP_END" "$LEASE_HOURS" "$WIFI_SSID" "$WIFI_PASSWORD" <<'PY'
import json, sys
lan_ip, mask, ds, de, lease, ssid, pw = sys.argv[1:8]
d = {
    "lan": {"address": lan_ip, "netmask": mask},
    "dhcp": {"start": ds, "end": de, "lease_hours": int(lease)},
    "wifi": {"ssid": ssid, "password": pw},
}
with open("/etc/luci-lite/defaults.json", "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
    f.write("\n")
PY
chmod 600 /etc/luci-lite/defaults.json
[ -f /etc/luci-lite/port-forwards.json ] || printf '[]\n' > /etc/luci-lite/port-forwards.json
chmod 644 /etc/luci-lite/port-forwards.json

# NetworkManager：wlan0 交给 hostapd
install -m644 "$REPO_DIR/configs/NetworkManager/99-unmanaged-wlan0.conf" /etc/NetworkManager/conf.d/99-unmanaged-wlan0.conf

# systemd units 与 dashboard
install -m644 "$REPO_DIR/configs/systemd/dnsmasq-lan.service" /etc/systemd/system/dnsmasq-lan.service
install -m644 "$REPO_DIR/configs/systemd/hostapd-lan.service" /etc/systemd/system/hostapd-lan.service
install -m644 "$REPO_DIR/configs/systemd/luci-lite.service" /etc/systemd/system/luci-lite.service
install -m644 "$REPO_DIR/configs/v2raya.service.d/override.conf" /etc/systemd/system/v2raya.service.d/override.conf
install -m755 "$REPO_DIR/dashboard/luci-lite/server.py" /usr/local/lib/luci-lite/server.py
install -m644 "$REPO_DIR/dashboard/luci-lite/index.html" /usr/local/lib/luci-lite/index.html
install -m644 "$REPO_DIR/dashboard/luci-lite/config.html" /usr/local/lib/luci-lite/config.html

# 备份/恢复脚本（可选工具）
install -m755 "$REPO_DIR/scripts/backup-config.sh" /usr/local/sbin/router-backup-config.sh
install -m755 "$REPO_DIR/scripts/restore-config.sh" /usr/local/sbin/router-restore-config.sh

# ---- 3. 服务精简（默认无桌面） ----
if [ "$KEEP_DESKTOP" -eq 0 ]; then
  log "步骤 3/8：精简桌面/无关服务（默认目标 multi-user.target）"
  ln -sf /usr/lib/systemd/system/multi-user.target /etc/systemd/system/default.target
  rm -f /etc/systemd/system/display-manager.service
  for f in auto-hciattach.service blueman-mechanism.service rtkit-daemon.service \
           wpa_supplicant.service systemd-networkd.service systemd-networkd.socket \
           systemd-networkd-wait-online.service NetworkManager-wait-online.service hostapd.service; do
    rm -f "/etc/systemd/system/multi-user.target.wants/$f"
  done
  rm -f /etc/systemd/system/graphical.target.wants/udisks2.service /etc/systemd/system/graphical.target.wants/upower.service || true
  for s in lightdm rtkit-daemon udisks2 upower auto-hciattach blueman-mechanism wpa_supplicant; do
    systemctl stop "$s" 2>/dev/null || true
  done
fi

# ---- 4. NetworkManager 网桥 ----
log "步骤 4/8：配置 NetworkManager（lan-bridge + end0 桥端口，end1 保持 WAN DHCP）"
# 删除除 lan-port-end0 外绑定在 end0 上的旧连接（自动生成的 DHCP 配置）
while IFS= read -r cn; do
  [ -z "$cn" ] && continue
  case "$cn" in
    "lan-bridge"|"lan-port-end0"|"lo") continue ;;
  esac
  ifn="$(nmcli -t -f connection.interface-name connection show "$cn" 2>/dev/null | head -1 | cut -d: -f2- || true)"
  if [ "$ifn" = "end0" ]; then
    nmcli connection delete "$cn" 2>/dev/null || true
  fi
done < <(nmcli -t -f NAME connection show 2>/dev/null || true)

if nmcli -t -f NAME connection show 2>/dev/null | grep -qx "lan-bridge"; then
  nmcli connection modify lan-bridge ipv4.addresses "${LAN_IP}/${LAN_PREFIX}" ipv4.method manual \
    ipv4.never-default yes ipv6.method ignore connection.autoconnect yes bridge.stp no
else
  nmcli connection add type bridge con-name lan-bridge ifname br0 ipv4.method manual \
    ipv4.addresses "${LAN_IP}/${LAN_PREFIX}" ipv4.never-default yes ipv6.method ignore \
    connection.autoconnect yes bridge.stp no
fi
if nmcli -t -f NAME connection show 2>/dev/null | grep -qx "lan-port-end0"; then
  nmcli connection modify lan-port-end0 ipv4.method disabled ipv6.method disabled \
    connection.autoconnect yes connection.master br0 connection.slave-type bridge
else
  nmcli connection add type ethernet con-name lan-port-end0 ifname end0 ipv4.method disabled ipv6.method disabled connection.autoconnect yes
  nmcli connection modify lan-port-end0 connection.master br0 connection.slave-type bridge
fi
nmcli device set wlan0 managed no 2>/dev/null || true
nmcli connection up lan-bridge 2>/dev/null || true
ip link set wlan0 up 2>/dev/null || true

# ---- 5. 防火墙 / 服务启动 ----
log "步骤 5/8：加载 nftables 并启用服务"
systemctl daemon-reload
systemctl enable nftables.service 2>/dev/null || true
nft -c -f /etc/nftables.conf || die "nftables 配置校验失败，请检查 /etc/nftables.conf"
nft -f /etc/nftables.conf || die "nftables 加载失败"
systemctl enable dnsmasq-lan.service hostapd-lan.service v2raya.service luci-lite.service 2>/dev/null || true
service dnsmasq-lan restart 2>/dev/null || systemctl restart dnsmasq-lan.service || true
service hostapd-lan restart 2>/dev/null || systemctl restart hostapd-lan.service || true
service v2raya restart 2>/dev/null || systemctl restart v2raya.service || true
service luci-lite restart 2>/dev/null || systemctl restart luci-lite.service || true

# ---- 6. 校验 ----
log "步骤 6/8：等待服务就绪并校验"
sleep 8
echo "  br0:   $(ip -br addr show br0 2>/dev/null | tr -s ' ' | cut -d' ' -f2-)"
echo "  end1:  $(ip -br addr show end1 2>/dev/null | tr -s ' ' | cut -d' ' -f2-)"
echo "  nft:   $(nft list tables 2>/dev/null | tr '\n' ' ')"
echo "  hostapd: $(hostapd_cli -i wlan0 status 2>/dev/null | grep -E '^(state|ssid)' | tr '\n' ' ')"
echo "  luci-lite: $(ss -lnt 2>/dev/null | grep -c ':2018' || true) listener(s) on :2018"

# ---- 7. 输出交付信息 ----
WAN_IP="$(ip -4 -o addr show dev end1 2>/dev/null | awk '{print $4}' | cut -d/ -f1 | head -1 || true)"
[ -n "$WAN_IP" ] || WAN_IP="<end1 未获取到地址>"
INFO=/root/router-install-info.txt
{
  echo "Lichee Pi 4A 软路由安装完成（installer v${VERSION}） $(date '+%F %T')"
  echo "LAN 地址:      ${LAN_IP}/${LAN_PREFIX}"
  echo "DHCP 范围:     ${DHCP_START} - ${DHCP_END} / ${LEASE_HOURS}h"
  echo "WAN 地址:      ${WAN_IP}（DHCP）"
  echo "WiFi SSID:     ${WIFI_SSID}"
  echo "WiFi 密码:     ${WIFI_PASSWORD}"
  echo "2018 管理密码: ${ADMIN_PASSWORD}  （用户名 admin；只读状态页无需密码）"
  echo "状态页:        http://${WAN_IP}:2018/   或  http://${LAN_IP}:2018/"
  echo "配置页:        http://${WAN_IP}:2018/config"
  echo "v2rayA 面板:   http://${WAN_IP}:2017/"
  echo ""
  echo "后续（v2rayA，必须手工完成）："
  echo " 1) 打开 http://${WAN_IP}:2017/ 注册管理员，导入订阅并建代理组；"
  echo " 2) 透明代理/系统代理：启用「大陆白名单模式」，实现方式选 TPROXY；"
  echo " 3) DNS 设置：规则1 localhost / direct / geosite:private；规则2 223.5.5.5 / direct / geosite:cn；"
  echo "    规则3 tcp://8.8.8.8 / proxy（域名列表留空=默认）；保存并重启 core；"
  echo " 4) 若要从互联网访问端口转发，还需在上级路由器把端口转发到本板 ${WAN_IP}。"
  echo ""
  echo "提示：管理密码、WiFi 密码、默认配置都在 /etc/luci-lite/（600），备份脚本在 /usr/local/sbin/。"
} > "$INFO"
chmod 600 "$INFO"

log "步骤 7/8：完成！交付信息已写入 ${INFO}："
cat "$INFO"

if [ "$WAN_IP" = "<end1 未获取到地址>" ]; then
  echo
  echo "[提醒] end1 还没有 IPv4 地址，请确认网线插在 end1 且上游路由器 DHCP 可用，稍后重试 ip -br addr show end1。"
fi