---
title: 验证板载网口（end0/end1）驱动与链路能力
labels: type/task, area/network, priority/P1
milestone: M1 软路由基础平台
---

## 背景

板子有 `end0`、`end1` 两个以太网口。当前 `end1` UP（192.168.1.80/24，DHCP），`end0` DOWN。尚未确认控制器型号、驱动、PHY 状态与支持的最高速率。

## 目标

- 确认 `end0` / `end1` 对应的 SoC MAC 控制器与内核驱动（内核配置含 `CONFIG_DWMAC_XUANTIE=m`）。
- 确认两口支持的速率/双工（100M / 1000M）。
- 明确两口角色：`end1` → WAN / LAN，`end0` 插上对端后的表现。

## 验收标准

- [x] `ethtool end0`、`ethtool end1`、`ip -d link` 输出存档到 `docs/`（见 `docs/nic-verification.md`）
- [x] `dmesg | grep -iE "eth|dwmac|phy"` 关键日志已记录
- [x] README/文档中写明两口角色规划：`end0` → LAN，`end1` → 上游/WAN（当前 DHCP 192.168.1.80）

## 备注

`end0` 当前无链路，需接网线到对端后复测。配置变更注意保留串口/本地回退手段。

## 验证结果（2026-12-22）

- 两口同为 TH1520 GMAC（Synopsys DWMAC1000，驱动 `st_gmac` 内建），同款 Realtek RTL8211F 千兆 PHY（`phy_id 0x001cc916`）。
- `end0`：`ffe7070000.ethernet`，MAC `be:6c:e2:b0:4d:27`，PHYAD 1，未接线（NO-CARRIER）。
- `end1`：`ffe7060000.ethernet`，MAC `be:6c:e2:b0:4d:28`，PHYAD 2，当前 **1000Mb/s 全双工**、自协商 on。
- 两口均支持 10/100/1000BASE-T，8 tx/rx 队列，MTU 最大 9000。
- 用户确认：`end0` 将来做 **LAN 口**，硬件规格与 `end1` 一致。

详细记录：`docs/nic-verification.md`。

> AI生成
