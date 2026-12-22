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

- [ ] LAN 客户端能获取到 IP、网关、DNS
- [ ] `nslookup`/`dig` 经板子解析正常，租约文件 `/var/lib/misc/dnsmasq.leases` 可见
- [ ] 配置入库并记录在 `docs/network-plan.md`
- [ ] 重启后服务自恢复

> AI生成
