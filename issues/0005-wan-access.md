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

- [x] 板子本身可稳定访问外网（DNS+HTTP）
- [x] 重启后 WAN 自动恢复
- [x] 配置入库，WAN 参数与凭据不入库

## 结果（2026-12-22）

- `end1` 由 NetworkManager 配为 DHCP 客户端（重启后连接名为自动生成的 `Wired connection 1`），当前获得 `192.168.1.80/24`，网关 `192.168.1.33`。
- 经历多次整机重启（含 TPROXY 切换后的重启），WAN 均自动恢复；下游客户端与板子自身均可访问外网。
- 无硬编码 WAN 凭据；后续换网络继续沿用 DHCP。本任务完成。

> AI生成
