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

- [x] LAN 侧设备可经板子上网（veth 模拟终端 `10.171.172.200` 经 NAT 直查 `223.5.5.5:53` 成功，应答 2 条）
- [x] `sysctl net.ipv4.ip_forward` 为 1，重启后仍生效（`/etc/sysctl.d/99-lichee-router.conf`）
- [x] `nft list ruleset` 输出存档；重启后规则自动加载（`/etc/nftables.conf` + `nftables.service` 已 enabled）
- [x] 配置与 `docs/network-plan.md` 的接口命名一致（`end1`=WAN，`br0`=LAN）

## 实施结果（2026-12-22）

- 网桥：NetworkManager 连接 `lan-bridge`（`br0`，`10.171.172.1/24`）+ `lan-port-end0`（`end0` 作为桥端口）。
- 防火墙/NAT：`table ip router`（input 默认 drop，仅放行 lo/established、DHCP、SSH、LAN 侧 53/67、ICMP；forward 仅 `br0→end1`；postrouting `10.171.172.0/24 oif end1 masquerade`）。
- 规则文件：`configs/nftables.conf` → `/etc/nftables.conf`；`configs/sysctl.d/99-lichee-router.conf` → `/etc/sysctl.d/`。
- 回滚：停 `nftables.service` 或 `nft delete table ip router`；恢复源配置见板子 `/root/router-backup/before-0003.txt`。
- 真实 `end0` 接树莓派后的端到端复测：待 LAN 连通后补充。

> AI生成
