# 整机重启自恢复验证（#0018）

> 日期：2026-12-22 · 设备：Lichee Pi 4A（TH1520，`192.168.1.80`）

## 重启前的加固

为了防止启动竞态，重启前做了以下调整（均已入库）：

- `dnsmasq-lan.service`：`After=NetworkManager.service sys-subsystem-net-devices-br0.device`、`Wants=` 同款设备单元，`StartLimitIntervalSec=0`（不因启动早期重试次数耗尽而放弃）。
- `hostapd-lan.service`：`After/Wants=sys-subsystem-net-devices-{br0,wlan0}.device`，`ExecStartPre=/usr/bin/ip link set dev wlan0 up`，`StartLimitIntervalSec=0`。
- `v2raya` drop-in：监听改为 `0.0.0.0:2017`，不依赖 end1 的 DHCP 地址是否就绪；访问仍由 nftables `table ip router` 限制（仅 end1/br0 的 tcp/2017 放行）。
- `v2raya.service` 已在 `multi-user.target.wants`，`nftables.service` 在 `sysinit.target.wants`，`dnsmasq-lan`/`hostapd-lan` 在 `multi-user.target.wants`；NM 连接 `lan-bridge` 与 `lan-port-end0` 均 `autoconnect=yes`。

## 重启

- 发起时间：2026-12-22 13:25:24（`sudo reboot`）
- 恢复 SSH：约 21 秒后（13:25:43 的 load 显示 up 0 min，13:26:03 可登录）
- boot_id：`0041e854-4ae5-490f-a673-04cb0a0bbdcb` → `94926c8d-8033-498f-8591-5efa23359918`
- 开机时间：`2026-12-22 13:25:20`

## 重启后检查结果（无人工介入，一次通过）

| 检查项 | 结果 |
| --- | --- |
| `br0` | UP，`10.171.172.1/24`；`wlan0` 在桥下（end0 无网线 → unavailable，NM profile `lan-port-end0` 待插线自动激活） |
| `ip_forward` | `1` |
| nftables | `table ip router`、`inet v2raya`、`inet v2raya_dns` 均自动生成 |
| dnsmasq | 运行（pid 559），`10.171.172.1:53` 可用 |
| hostapd | 运行（pid 586）：`state=ENABLED`、`freq=2437`、`channel=6`、`ssid=LicheePi-4A` |
| v2rayA | 面板 `0.0.0.0:2017` 监听；core 自动运行（pid 606）；20170/20171/20172/52345 监听正常 |
| DNS | `127.2.0.17` 与 `10.171.172.1` 均可解析 `www.google.com`（8 条应答）与 `www.baidu.com`（2 条） |
| 模拟 LAN 客户端（veth/netns） | DNS google 约 1.3s、baidu 13ms；HTTPS `google.com/generate_204` → **204**（1.7s）、`baidu.com` → **200**（0.42s） |

## 备注

- 重启后 NetworkManager 给 end1 的自动连接名显示为 `Wired connection 1`（自动生成），不影响功能。
- 无线客户端在检查瞬间尚未重新关联（`hostapd_cli all_sta` 为空），旧租约 `10.171.172.220` 仍在；AP 已 ENABLED，客户端重连即可。
- 下次接 `end0` 树莓派时需顺便确认 `lan-port-end0` 自动激活并加入 `br0`。

## 第二次重启（TPROXY 模式，2026-12-22 14:05）

切换到 TPROXY 后再次整机重启验证：

- **重启**：14:05:30 发起，约 21 秒后恢复登录；boot_id `94926c8d-…9918` → `36982107-9a32-4d30-977a-0f8e128e18bd`；开机时间 14:05:26。
- **自动恢复状态**（无手工介入）：
  - `br0` UP `10.171.172.1/24`，`wlan0` 在桥下；`ip_forward=1`
  - nftables：`table ip router`、`inet v2raya`、`inet v2raya_dns` 全部生成；`table ip router` 中含 TPROXY mark 放行规则（1 条）
  - `ip rule`：`from all fwmark 0x40/0xc0 lookup 100` 自动恢复；`ip route show table 100` → `local default dev lo scope host`
  - 进程：dnsmasq(559)、hostapd(588)、v2raya(554, `--address 0.0.0.0:2017`)、v2raya_core(607, `/etc/v2raya/config.json`)
  - 监听：`tcp 2017`、`tcp/udp 52345`、`tcp/udp 52353`、`tcp 20170/20171/20172`
  - hostapd：`state=ENABLED`、`freq=2437`、`ssid=LicheePi-4A`；NM：end1 connected、br0 lan-bridge、wlan0 unmanaged
- **veth/netns 模拟 LAN 客户端实测**：
  - DNS：`www.google.com` 957ms → 142.251.150.119；`www.baidu.com` 16ms → 183.2.172.177
  - HTTPS：`google.com/generate_204` → **204**（1342ms）；`baidu.com` → **200**（116ms）
  - UDP：直查 `8.8.8.8:53` → `rcode=0, answers=2`（890ms）→ UDP 代理在重启后仍生效
- 结论：TPROXY 模式重启自恢复验证通过。

> AI生成
