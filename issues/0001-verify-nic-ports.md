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

- [ ] `ethtool end0`、`ethtool end1`、`ip -d link` 输出存档到 `docs/`
- [ ] `dmesg | grep -iE "eth|dwmac|phy"` 关键日志已记录
- [ ] README/文档中写明两口角色规划

## 备注

`end0` 当前无链路，需接网线到对端后复测。配置变更注意保留串口/本地回退手段。

> AI生成
