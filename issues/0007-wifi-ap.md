---
title: 评估 AIC8800 无线网卡的 AP 模式
labels: type/research, area/wifi, priority/P2
milestone: M2 外网接入与远程访问
---

## 背景

板载 AIC8800 无线网卡已安装 firmware（`aic8800-firmware`），但 `wlan0` 当前 DOWN。软路由若兼作 AP 可省一台设备，但需确认 AP 模式是否可用。

## 目标

- 确认 AIC8800 在 6.6.137-th1520 内核下的驱动状态（`lsmod`、dmesg、`iw list`）。
- 评估是否支持 AP 模式、支持频段与并发能力（2.4G/5G，AP+STA 并存？）。
- 若可行：配置 `hostapd`，SSID/加密方式，桥接到 LAN。

## 验收标准

- [ ] 结论记录到 `docs/`：可用/不可用及依据（日志、能力清单）
- [ ] 若可用：手机/电脑能连接并访问内网与外网
- [ ] 若不可用：写明阻塞点与替代方案

> AI生成
