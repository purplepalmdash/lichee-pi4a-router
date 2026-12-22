---
title: 整机重启后服务自恢复验证
labels: type/task, area/system, priority/P2
milestone: M1 软路由基础平台
---

## 背景

软路由的全部配置已落地（NM 网桥、dnsmasq、nftables、hostapd、v2rayA + 透明代理），但尚未做过一次完整重启验证。需要确认掉电/重启后整套服务自动恢复，且不依赖手工操作。

## 检查清单

- [x] `br0` 自动 UP，`10.171.172.1/24`；`wlan0` 在桥下（`end0` 无网线 → unavailable，`lan-port-end0` 待插线）
- [x] `/proc/sys/net/ipv4/ip_forward` = 1
- [x] `nft list tables` 含 `table ip router`、`inet v2raya`、`inet v2raya_dns`
- [x] `dnsmasq-lan` 运行、监听 `10.171.172.1:53`，DHCP 正常
- [x] `hostapd-lan` 运行：`state=ENABLED`、SSID `LicheePi-4A`、信道 6
- [x] `v2raya`（`0.0.0.0:2017`）与 `v2raya_core` 自动运行；透明代理（redirect）生效
- [x] veth/netns 模拟客户端重启后可正常解析并访问海外/国内站点（google 204、baidu 200）
- [x] 耗时与任何需要手工修复的项已记录（21s 恢复，无需手工）

## 验收标准

- [x] 重启后全部检查项通过（无手工介入）
- [x] 结果记录到 `docs/reboot-verification.md`
- [x] 失败项另开 Issue 跟踪（无失败项）

## 结果（2026-12-22）

- 重启前加固了服务单元（设备单元排序、`StartLimitIntervalSec=0`、hostapd 预热 wlan0、v2raya 改为 `0.0.0.0:2017`）。
- 13:25:24 发起重启，约 21 秒后恢复 SSH。
- 重启后所有服务自动恢复，veth/netns 模拟客户端实测通过；无手工介入。
- 详见 `docs/reboot-verification.md`。

## 第二次重启（TPROXY 模式，2026-12-22 14:05）

- 14:05:30 发起重启，约 21s 恢复；boot_id → `36982107-9a32-4d30-977a-0f8e128e18bd`。
- 重启后自动恢复：`br0`/`ip_forward`/nftables 三表（含 TPROXY mark 放行）、`ip rule fwmark 0x40/0xc0 lookup 100`、table 100、dnsmasq/hostapd/v2raya/core、52345/52353 与 2017/20170-72 监听。
- veth/netns 实测：DNS google 957ms、baidu 16ms；HTTPS google **204**（1342ms）、baidu **200**（116ms）；UDP `8.8.8.8:53` 正常（890ms）。
- 结论：TPROXY 掉电后自恢复通过，无手工介入。

> AI生成
