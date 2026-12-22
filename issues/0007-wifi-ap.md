---
title: 评估并设计板载无线网卡（RTL8723DS）的 AP 模式
labels: type/task, area/wifi, priority/P2
milestone: M2 外网接入与远程访问
---

## 背景

复核发现板载 `wlan0` 实际绑定的是 **Realtek RTL8723DS**（SDIO_ID `024C:D723`，驱动 `rtw_8723ds`），而不是此前记录的 AIC8800（`aic8800_bsp` 虽加载但无 netdev）。`nmcli` 报告 `WIFI-PROPERTIES.AP: yes`、WPA/WPA2: yes、仅 2GHz。软路由若兼作 AP 可省一台设备。

## 目标

- 用 `hostapd` 把 `wlan0` 配成 AP，并桥接进 LAN 网桥 `br0`（与 `end0` 共 `10.171.172.0/24` 子网）。
- 由 LAN 的 `dnsmasq` 统一给无线客户端发地址。
- SSID/密码本地保存，不入库；配置模板入库。

## 验收标准

- [x] 可行性结论与证据记录到 `docs/wifi-ap.md`
- [ ] 客户端可连接并拿到 `10.171.172.x` 地址
- [ ] 无线客户端经板子可访问内网与外网
- [ ] 吞吐/延迟数据记录到 `docs/benchmark.md`
- [ ] 配置模板入库（不含密码）

## 调研结论（2026-12-22）

- **可行**：`wlan0` 驱动 `rtw_8723ds`，NetworkManager 报告支持 AP/WPA2，仅 2.4GHz（无 5G/6G），802.11n 1T1R 理论上限 150Mbps，实际预计数十 Mbps，适合低速终端/访客，不作主力高速 Wi-Fi。
- 缺少 `hostapd`、`iw`；已有 `wpa_supplicant`、`dnsmasq`。
- 推荐方案 A：`hostapd` + `br0`（`end0` + `wlan0`），NetworkManager 仅保留 `end1`（WAN）并解除对 `end0`/`wlan0` 的管理。
- 备选方案 B：NetworkManager 的 AP/共享模式（自定义网段与桥接较绕）。
- 详见 `docs/wifi-ap.md`。

> AI生成
