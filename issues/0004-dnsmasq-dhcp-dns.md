---
title: 部署 dnsmasq 提供 DHCP 与 DNS
labels: type/task, area/network, priority/P1
milestone: M1 软路由基础平台
---

## 背景

软路由需要给 LAN 设备分配地址并做本地 DNS 缓存/转发。系统目前使用 NetworkManager + systemd-networkd，无 dnsmasq。

## 目标

- 安装并配置 `dnsmasq`：LAN 口监听、DHCP 地址池、静态租约（可选）、上游 DNS。
- 与 `#0003` 的 nftables 规则配合（允许 DHCP/DNS 流量）。
- 关闭/调整会冲突的 NetworkManager 或 networkd DHCP 行为。

## 验收标准

- [x] LAN 客户端能获取到 IP、网关、DNS（veth 模拟客户端经 DHCP 获得 `10.171.172.230/24`，router `10.171.172.1`，DNS `223.5.5.5`、`180.76.76.76`）
- [x] `nslookup`/`dig` 经板子解析正常，租约文件可见（向 `10.171.172.1:53` 查询 `www.baidu.com` 得到应答；`/var/lib/misc/dnsmasq.leases` 存在）
- [x] 配置入库并记录在 `docs/network-plan.md`
- [x] 重启后服务自恢复（`dnsmasq-lan.service` 已 enabled）

## 实施结果（2026-12-22）

- 新增独立 unit `dnsmasq-lan.service`（`/etc/systemd/system/`），配置 `/etc/dnsmasq-lan.conf`：
  - `interface=br0`、`bind-interfaces`
  - `dhcp-range=10.171.172.100,10.171.172.250,255.255.255.0,12h`
  - 网关 `10.171.172.1`，DNS `223.5.5.5,180.76.76.76`
  - 上游 DNS `223.5.5.5`、`180.76.76.76`
- 模板：`configs/dnsmasq-lan.conf`、`configs/systemd/dnsmasq-lan.service`。
- 测试：veth 模拟客户端在 `lan-test` netns 中完成 DNS 查询、DHCP 发现/请求、经 NAT 直查 `223.5.5.5` 全部成功。
- 待办：`#0016` 透明代理落地时，把 DHCP 下发 DNS 改为板子（`10.171.172.1`）并做 DNS 分流。
- 真实 `end0` 接树莓派后的端到端复测：待 LAN 连通后补充。

> AI生成
