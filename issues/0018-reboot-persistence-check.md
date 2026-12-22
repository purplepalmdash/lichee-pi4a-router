---
title: 整机重启后服务自恢复验证
labels: type/task, area/system, priority/P2
milestone: M1 软路由基础平台
---

## 背景

软路由的全部配置已落地（NM 网桥、dnsmasq、nftables、hostapd、v2rayA + 透明代理），但尚未做过一次完整重启验证。需要确认掉电/重启后整套服务自动恢复，且不依赖手工操作。

## 检查清单

- [ ] `br0` 自动 UP，`10.171.172.1/24`；`end0`、`wlan0` 在桥下（`ip -br link show master br0`）
- [ ] `/proc/sys/net/ipv4/ip_forward` = 1
- [ ] `nft list tables` 含 `table ip router`（以及 v2rayA 启动后生成的 `inet v2raya*`）
- [ ] `dnsmasq-lan` 运行、监听 `10.171.172.1:53`，DHCP 正常
- [ ] `hostapd-lan` 运行：`state=ENABLED`、SSID `LicheePi-4A`、信道 6
- [ ] `v2raya` 面板（监听地址按当前配置）与 `v2raya_core` 自动运行；透明代理（redirect）生效
- [ ] WiFi 客户端（或 veth 模拟）重启后可正常解析并访问海外/国内站点
- [ ] 记录耗时与任何需要手工修复的项

## 验收标准

- [ ] 重启后全部检查项通过（无手工介入）
- [ ] 结果记录到 `docs/`，若有不自恢复项则修复并复测
- [ ] 失败项另开 Issue 跟踪

> AI生成
