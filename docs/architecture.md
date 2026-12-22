# Lichee Pi 4A 软路由 · 架构说明

> 日期：2026-12-22 · 对应最新架构状态（含 `#0001`–`#0021`）

## 1. 总体架构图

```mermaid
flowchart TB
  I((Internet)) --> R["上级路由器<br/>192.168.1.33 · 192.168.1.0/24"]
  ADMIN["管理终端<br/>192.168.1.208"]

  subgraph BOARD["Lichee Pi 4A · TH1520 · 4×C910 @1.85GHz · 16GB · Debian 13 revyos · 内核 6.6.137-th1520"]
    subgraph NET["内核网络平面"]
      END1["end1 · WAN<br/>DHCP · 192.168.1.80/24"]
      BR["br0 网桥<br/>10.171.172.1/24"]
      END0["end0 · LAN 口"]
      WLAN0["wlan0 · 2.4GHz AP"]
      NFT["nftables<br/>table ip router：input 默认 drop / forward / masquerade<br/>table ip port_forward：prerouting DNAT<br/>canonical 规则文件 configs/nftables.conf"]
      TP["TPROXY 入口 :52345<br/>DNS redirect :52353"]
    end

    subgraph SVC["常驻服务（systemd · multi-user.target）"]
      NM["NetworkManager<br/>lan-bridge（br0）<br/>lan-port-end0（end0）<br/>end1 DHCP（Wired connection）"]
      HOSTAPD["hostapd-lan<br/>SSID LicheePi-4A<br/>WPA2-PSK（CCMP）"]
      DNSMASQ["dnsmasq-lan<br/>DHCP 10.171.172.100–250 · 12h<br/>DNS 上游 223.5.5.5 / 180.76.76.76"]
      V2RAYA["v2rayA 面板 :2017<br/>v2raya_core（xray-core 26.10.31）<br/>tproxy · 大陆白名单 · DNS 分流"]
      LUCI["luci-lite 状态/配置面板 :2018<br/>/ 只读状态页 · /api/status<br/>/config：LAN / DHCP / WiFi / 端口转发 / Factory Reset<br/>HTTP Basic（admin）"]
    end

    subgraph DATA["本机数据与持久化"]
      FILES["/etc/nftables.conf + /etc/nftables.d/port-forwards.nft<br/>/etc/dnsmasq-lan.conf · /etc/hostapd/lan.conf<br/>/etc/NetworkManager/system-connections/*<br/>/etc/v2raya/* · /etc/luci-lite/*"]
      PROCS["/proc · /sys（温度 / pwmfan）<br/>dnsmasq.leases · hostapd_cli · ip neigh · conntrack<br/>v2raya_core api statsquery（127.0.0.1:35729）"]
      BACKUP["/root/router-backups/*.tar.gz<br/>backup-config.sh / restore-config.sh"]
    end
  end

  subgraph LAN["LAN 子网 10.171.172.0/24"]
    SW["交换机（end0 下联）"]
    LENOVO["Lenovo 基准机<br/>10.171.172.217"]
    RPI["Raspberry Pi<br/>10.171.172.131"]
    PHONE["无线终端<br/>10.171.172.x"]
  end

  R -->|"end1 DHCP + 上游 NAT"| END1
  END1 --> NFT
  NFT --> BR
  NFT --> TP
  TP --> V2RAYA
  V2RAYA -.-> TP
  V2RAYA -->|"直连/代理出站"| NFT
  NFT -->|"masquerade oif end1"| END1
  NFT -->|"port_forward DNAT"| BR
  BR --> END0 --> SW
  BR --> WLAN0 --> PHONE
  SW --> LENOVO
  SW --> RPI
  HOSTAPD -.-> WLAN0
  DNSMASQ -.-> BR
  NM -.-> BR
  LUCI -->|"读写配置"| FILES
  LUCI -->|"本地采集"| PROCS
  ADMIN -->|"v2rayA 面板 :2017"| V2RAYA
  ADMIN -->|"状态 / 配置 :2018"| LUCI
  FILES -.->|"nft -f / 服务重启"| NFT
```

## 2. 分层说明

### 2.1 物理与网络拓扑

```
Internet → 上级路由器（192.168.1.33）→ [end1] Lichee Pi 4A [br0] → end0 → 交换机 → Lenovo / Raspberry Pi
                                                        └→ wlan0（AP 2.4GHz）→ 无线终端
```

- **WAN**：`end1` 由 NetworkManager 作为 DHCP 客户端，当前获得 `192.168.1.80/24`，默认网关 `192.168.1.33`。
- **LAN**：`br0` 为 Linux 网桥，成员包括 `end0`（接交换机/树莓派/Lenovo）与 `wlan0`（hostapd AP），`br0` 网关地址 `10.171.172.1/24`。
- **无线**：`wlan0` 实际硬件为 Realtek RTL8723DS（SDIO `024C:D723`，`rtw_8723ds`），2.4GHz 802.11n，仅支持 AP 模式（`hostapd` 2.10）并桥接进 `br0`。

### 2.2 内核转发与防火墙（nftables）

| 表 / 链 | 作用 |
| --- | --- |
| `table ip router` → `input`（policy drop） | 放行 loopback、已建立连接、DHCP 客户端回包（`iif end1`）、SSH（end1/br0）、面板 2017/2018（end1/br0）、LAN 侧 DHCP/DNS、DNS redirect 52353、TPROXY mark `0x40`、ICMP |
| `table ip router` → `forward`（policy drop） | `ct state established,related`、`ct status dnat accept`（端口转发回程/转发）、`iif br0 oif end1` |
| `table ip router` → `postrouting` | `oif end1 ip saddr 10.171.172.0/24 masquerade` |
| `table ip port_forward` → `prerouting`（dstnat） | 面板生成的端口转发 DNAT 规则（`/etc/nftables.d/port-forwards.nft`，只匹配 `iif end1`） |
| `table inet v2raya` + `table inet v2raya_dns` | v2rayA 在 TPROXY 模式下自动生成：mark `0x40` + `tproxy to 127.0.0.1:52345`、DNS trap 到 52353；同时 `ip rule fwmark 0x40/0xc0 lookup 100` |
| `/etc/nftables.conf` 末尾 | `include "/etc/nftables.d/port-forwards.nft"`，开机由 `sysinit.target.wants/nftables.service` 加载 |

### 2.3 网络服务

| 服务 | 配置文件 / 单元 | 职责 |
| --- | --- | --- |
| NetworkManager | `/etc/NetworkManager/system-connections/lan-bridge.nmconnection`、`lan-port-end0.nmconnection`、`conf.d/99-unmanaged-wlan0.conf` | 创建 `br0`（`10.171.172.1/24`）并管理 end0 桥端口；end1 走 DHCP；`wlan0` 设为 unmanaged（交给 hostapd） |
| hostapd-lan | `/etc/hostapd/lan.conf`（600） | wlan0 的 AP（SSID/密码在 `/config` → WiFi 设置 中修改；默认配置在 `/etc/luci-lite/defaults.json`） |
| dnsmasq-lan | `/etc/dnsmasq-lan.conf` | `br0` 上的 DHCP（起止/租期可在 `/config` 改）+ DNS 上游；租约 `/var/lib/misc/dnsmasq.leases` |
| v2rayA | `/etc/v2raya/*`、`v2raya.service` + drop-in `--address 0.0.0.0:2017` | 面板 :2017（订阅/代理组由用户配置）；`v2raya_core` 以 **TPROXY + 大陆白名单** 运行；DNS 模块：`geosite:private → 127.0.0.1:53`、`geosite:cn → 223.5.5.5`、其余 `tcp://8.8.8.8` 走 proxy；HTTP/SOCKS 本地端口 20170–20172；StatsService 监听 `127.0.0.1:35729` |
| luci-lite | `/usr/local/lib/luci-lite/{server.py,index.html,config.html}`、`luci-lite.service` | 只读状态页 + `/config` 管理页；Python 3 标准库实现，无第三方依赖，绑定 `0.0.0.0:2018`（由 nft 限定仅 end1/br0 访问） |
| 基础服务 | `ssh`、`cron`、`systemd-timesyncd` 等 | 其余桌面/蓝牙/upower 等服务已精简关闭；默认目标 `multi-user.target` |

### 2.4 数据采集与配置管理（2018 面板）

**只读状态页 `/api/status`**（2 秒刷新）数据来源：

- `/proc/stat`（CPU%、每核）、`/proc/meminfo`（内存）、`statvfs`（存储）
- `/sys/class/thermal/thermal_zone*/temp`、`/sys/class/hwmon/hwmon0/pwm1` + cooling_device（风扇 PWM/档位；无转速传感器）
- `/proc/net/dev`（end1/br0/wlan0/end0 实时/累计速率）
- `dnsmasq.leases`、`ip neigh`、`/proc/net/nf_conntrack`、每 15 秒一次 ICMP 探测（在线状态）
- `hostapd_cli status/all_sta/sta`（无线与关联终端）
- `v2raya_core api statsquery --server=127.0.0.1:35729`（**聚合为直连/代理两组**，不显示节点名）

**配置页 `/config`**（HTTP Basic，`admin` + `/etc/luci-lite/admin_password`，只读页无需密码）：

| 功能 | 接口 | 落盘 / 生效方式 |
| --- | --- | --- |
| LAN IPv4/子网 | `POST /api/lan`（`force_clients` 默认开） | `nmcli connection modify/up lan-bridge` → `ip link set wlan0 master br0` → dnsmasq 范围平移/router → nft masquerade 网段 → 重启 dnsmasq-lan、v2raya → 清空旧租约（跨网段）+ 踢 WiFi/重置 end0 |
| DHCP 起止/租期 | `POST /api/dhcp` | 改 `/etc/dnsmasq-lan.conf` → 重启 dnsmasq-lan |
| WiFi SSID/密码 | `POST /api/wifi` | 改 `/etc/hostapd/lan.conf`（600）→ 重启 hostapd-lan（轮询最长 15s 验证 ENABLED + SSID，失败回滚） |
| 端口转发 | `POST /api/portforwards` | 写 `/etc/luci-lite/port-forwards.json` + `/etc/nftables.d/port-forwards.nft` → `nft -c` 预检 → `nft -f`；保留端口禁止映射 |
| Factory Reset | `POST /api/factory-reset` `{confirm:"RESET"}` | 按 `/etc/luci-lite/defaults.json`（root 600，不入库）恢复 LAN/DHCP/WiFi 默认值并清空端口转发；不改 v2rayA 订阅/管理密码/SSH |

**系统精简**：默认 `multi-user.target`；停用 lightdm/Xorg/XFCE、蓝牙、rtkit、udisks2、upower、wpa_supplicant.service、systemd-networkd、NetworkManager-wait-online 等；保留 `cron` 等。

### 2.5 流量路径

**① LAN/WiFi 客户端出网（TPROXY + 分流）**

```
客户端 → br0 → nft v2raya tp_rule 标记 fwmark 0x40 → ip rule lookup 100 → tproxy :52345 → v2raya_core
  ├─ 大陆/直连（路由规则） → direct → end1（masquerade 10.171.172.0/24）
  └─ 其余 → proxy outbound（订阅节点） → 加密封装 → end1 → 上游路由器 → Internet
```

**② DNS**

```
客户端 :53 → br0 → nft dns_prerouting redirect → v2raya_core :52353
  ├─ geosite:private → 127.0.0.1:53（本机 dnsmasq）
  ├─ geosite:cn → 223.5.5.5（direct）
  └─ 默认 → tcp://8.8.8.8（经 proxy 节点）
```

**③ 端口转发（示例）**

```
外部家庭局域网主机 → end1:10028/tcp
  → table ip port_forward prerouting DNAT → 10.171.172.217:22
  → forward 链 ct status dnat accept 放行 → br0 → end0 → Lenovo sshd
  → 回程 conntrack 反向 NAT 自动还原
（当前示例规则：lenovo-ssh；如需从互联网访问，还须在上级路由器把该端口转发到 192.168.1.80）
```

**④ 管理/观测入口**

```
家庭局域网 → end1:2017（v2rayA 面板） / end1:2018（luci-lite 状态与配置）
LAN/WiFi   → br0:2017 / br0:2018
```

### 2.6 启动与持久化

- 开机顺序：`nftables.service`（sysinit）→ NetworkManager 创建 `br0` → `dnsmasq-lan`/`hostapd-lan` 等待 `br0`/`wlan0` 设备单元 → `v2raya` + `v2raya_core` 自动恢复 → `luci-lite` 启动并采样。
- 所有服务均设置 `StartLimitIntervalSec=0`（重试不放弃）；hostapd 有 `ExecStartPre ip link set wlan0 up`；v2raya 监听 `0.0.0.0:2017` 不依赖 DHCP 地址；重启验证约 21s 恢复（`docs/reboot-verification.md`）。
- 配置备份：`/usr/local/sbin/router-backup-config.sh` 打包 `/etc` 关键配置（含 nftables、NM、dnsmasq、hostapd、v2raya、luci-lite、nftables.d）到 `/root/router-backups/`（root 600，含凭据，不入库）；恢复脚本 `/usr/local/sbin/router-restore-config.sh` 支持 `--root` 演练、`--only` 单路径、`--apply`。

## 3. 组件清单（端口 / 文件）

| 端口 / 路径 | 进程 | 访问控制 |
| --- | --- | --- |
| `22/tcp` | sshd | end1 / br0 放行（用户自行加固 SSH） |
| `2017/tcp` | v2raya（面板） | end1 / br0 放行（用户决定不做 LAN-only） |
| `2018/tcp` | luci-lite | end1 / br0 放行；配置 API 需 Basic Auth |
| `52345/tcp+udp` | v2raya_core（TPROXY） | 仅 br0 + mark 0x40；input 默认 drop |
| `52353/tcp+udp` | v2raya_core（DNS） | 仅 br0（DNS redirect） |
| `20170–20172/tcp` | v2raya_core（SOCKS/HTTP） | 本机 loopback 使用；外部被 input drop |
| `67/udp`、`53/udp,tcp` | dnsmasq | br0 |
| `10028/tcp`（示例） | port_forward DNAT | end1 → 10.171.172.217:22 |
| `/etc/luci-lite/admin_password` | 管理密码 | root 600，不入库 |
| `/etc/luci-lite/defaults.json` | Factory Reset 默认值（含默认 WiFi 密码） | root 600，不入库 |
| `/etc/luci-lite/port-forwards.json` | 端口转发数据 | 644（由面板维护） |
| `/etc/nftables.d/port-forwards.nft` | 端口转发规则 | 644（由面板生成） |
| `/etc/v2raya/*` | 订阅/节点/数据库 | root 仅可读，不入库 |

## 4. 已知边界 / 后续

- **代理吞吐**：单流 TPROXY VLESS/TLS 约 36–37 Mbps（C910 无硬件加密，CPU 约 1 核忙）；NAT 单流约 540–555 Mbps；有线 L2 ~940 Mbps（详见 `docs/benchmark.md`）。
- **UDP 代理**：TPROXY 已覆盖 TCP+UDP；QUIC 走代理需节点支持（已测 UDP DNS/流量正常）。
- **端口转发**：只有一层 DNAT；从互联网访问依赖上级路由器再做端口映射。
- **NPU**：VHA 未启用/用户态 SDK 未装（`#0012` 关闭不做）。
- **WireGuard**（`#0009`）：待有公网 IP / 上级路由 UDP 映射或中继方案后再做。
- **Projects 看板**：`#0013` 已关闭；看板（可选）需在 GitHub 网页手动创建。

> AI生成
