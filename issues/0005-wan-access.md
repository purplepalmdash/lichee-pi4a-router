---
title: 配置 WAN 接入（DHCP/PPPoE）
labels: type/task, area/network, priority/P1
milestone: M2 外网接入与远程访问
---

## 背景

按 `#0002` 确定的拓扑，板子 WAN 口需要稳定接入上级网络（上级路由 DHCP、静态 IP 或 PPPoE 拨号）。

## 目标

- 按规划落地 WAN 口配置（优先 DHCP；如需要 PPPoE 则配置 `pppoe`/`pppd` 与持久化）。
- 保证直连上级路由与经过板子两级 NAT 两种模式下都能上网。
- 断线重拨/重启后自恢复。

## 验收标准

- [ ] 板子本身可稳定访问外网（DNS+HTTP）
- [ ] 重启后 WAN 自动恢复
- [ ] 配置入库，WAN 参数与凭据不入库

> AI生成
