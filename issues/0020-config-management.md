---
title: 2018 面板：LAN/DHCP/端口转发配置
labels: type/task, area/network, area/system, priority/P2
milestone: M3 安全加固与可观测
---

## 需求

在 2018 状态面板上实现类似 OpenWrt LuCI 的三项配置能力：

1. 修改 LAN 的 IPv4 地址/网段范围；
2. 修改 DHCP 起始/结束地址与租期（lease time）；
3. 端口转发（Port Forwarding），例如 `ssh -p 10022 test@192.168.1.80` 转发到 LAN 内某台机器的 22 端口。

## 实现

- 新增 `/config` 页面（LAN 接口 / DHCP 服务器 / 端口转发 三个标签）与 HTTP Basic 管理密码（`/etc/luci-lite/admin_password`，root 600；只读状态页不需要密码）。
- `GET /api/config`、`POST /api/lan`、`POST /api/dhcp`、`POST /api/portforwards` 均需鉴权。
- LAN 修改：nmcli 修改 `lan-bridge` 地址并重新激活（随后把 wlan0 重新加入 br0）；平移 dnsmasq DHCP 范围与 router 选项；替换 nft masquerade 源网段；重启 dnsmasq-lan 与 v2raya；失败自动回滚 NM。
- DHCP 修改：校验后更新 `/etc/dnsmasq-lan.conf` 的 `dhcp-range` 并重启 `dnsmasq-lan`。
- 端口转发：规则存 `/etc/luci-lite/port-forwards.json`，生成 `/etc/nftables.d/port-forwards.nft`（表 `ip port_forward`，prerouting DNAT，仅 `iifname end1`）；base 配置加 `include` 与 forward 链 `ct status dnat accept`；保留端口（22/53/2017/2018/52345/52353/20170-20172）禁止映射，保存前 `nft -c -f` 预检。

## 验收标准

- [x] LAN 地址/子网可改并生效，切回正常（实测 `.1 → .252 → .1` 与 `.172.1/24 → .173.1/24 → 回退`）
- [x] DHCP 起始/结束/租期可改并生效（实测 12h→13h→12h；非法输入返回 400）
- [x] 端口转发可增删改/启停，示例规则 `lenovo-ssh`（tcp 10022 → 10.171.172.217:22）实测 `ssh -p 10022 test@192.168.1.80` 到达 lenovo
- [x] 保留端口禁止映射；nft 预检失败不改线上；配置接口需管理密码
- [x] 文档 `docs/config-management.md`；备份脚本纳入 `/etc/luci-lite` 与 `/etc/nftables.d`

## 补充：更改 LAN 时强制客户端续租（2026-12-22）

- 需求：更改 LAN 网段/地址时，强制已连接机器重新走 DHCP，避免旧租约/旧网关长时间不更新。
- 实现：LAN API 新增 `force_clients`（UI 勾选项，默认开）：
  - 跨网段（network 改变）时清空 `/var/lib/misc/dnsmasq.leases` 再重启 dnsmasq；
  - WiFi 关联终端逐个 `hostapd_cli -i wlan0 deauthenticate <mac>`（掉线重连 → 自动 DHCP DISCOVER）；
  - 有线侧 `end0` down 1 秒再 up（触发下游设备重新 DHCP），并确认 wlan0 仍在 br0；
  - 同网段只改网关 IP 时保留租约，续租后获得新 router/gateway 选项；响应 messages 给出重认证/重置提示。
- 实测（`10.171.172.1 → .252 → .1`，force_clients=true）：接口耗时约 3.5s；dnsmasq 日志 lenovo 重新 `DISCOVER/OFFER/REQUEST/ACK 10.171.172.217`；end0 仍为 br0 成员，lenovo 恢复 ping/204；端口转发与回退后状态正常。WiFi 侧当时无关联终端，deauth 命令未实机触发（已确认 hostapd_cli 支持）。
- 文档：`docs/config-management.md` 增补“强制客户端重新获取 DHCP”章节。

## 备注

- 修复了 `nmcli connection up lan-bridge` 会把 wlan0 移出 br0 的问题（后端自动 `ip link set wlan0 master br0`）。
- 端口转发示例规则已保留（可在面板删除/编辑）。
- 修改 LAN 地址后，LAN/WiFi 客户端需重新获取地址；面板在旧 LAN 地址上的访问会失效，WAN 侧 `192.168.1.80:2018` 不变。

> AI生成
