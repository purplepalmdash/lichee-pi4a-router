---
title: 开启 IPv4 转发并配置 nftables NAT
labels: type/task, area/network, priority/P1
milestone: M1 软路由基础平台
---

## 背景

软路由最核心的能力是把 LAN 侧流量经 WAN 口 NAT 出去。板子当前无防火墙配置（`ufw` 未安装），内核转发默认关闭。

## 目标

- 持久化开启 `net.ipv4.ip_forward = 1`（sysctl.d）。
- 用 `nftables` 编写规则：`lan → wan` 的 `masquerade`、必要的 forward 放行，默认拒绝。
- 规则文件入库（`configs/nftables.conf` 或部署脚本），可重复部署。

## 验收标准

- [ ] LAN 侧设备可经板子上网
- [ ] `sysctl net.ipv4.ip_forward` 为 1，重启后仍生效
- [ ] `nft list ruleset` 输出存档；重启后规则自动加载
- [ ] 配置与 `docs/network-plan.md` 的接口命名一致

> AI生成
