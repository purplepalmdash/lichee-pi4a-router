---
title: 2018 面板：WiFi SSID/密码修改与 Factory Reset
labels: type/task, area/wifi, area/system, priority/P2
milestone: M3 安全加固与可观测
---

## 需求

1. 在 `/config` 页面修改 WiFi 的 SSID 与密码；默认 WiFi 密码在 `/config` 页面可见。
2. 在 `/config` 页面增加 Factory Reset 按钮，一键清除相关配置到原始状态。

## 实现

- `/config` 新增 **WiFi 设置** 标签页：显示当前 SSID、当前密码（明文，仅管理员解锁后可见）与加密方式；可修改 SSID（≤32 UTF-8 字节）与密码（8–63 可打印 ASCII），校验后改写 `/etc/hostapd/lan.conf`（600）并重启 `hostapd-lan`；等待最多 15 秒确认 `hostapd_cli status` 为 ENABLED 且 SSID 匹配（rtw88 COUNTRY_UPDATE 约 6 秒），失败自动回滚；成功后确保 wlan0 仍在 br0。
- 默认配置存板子 `/etc/luci-lite/defaults.json`（root 600，含默认 WiFi 密码，不入库；仓库有模板 `configs/luci-lite-defaults.example.json`）。
- `/config` 底部新增 **Factory Reset** 按钮，二次确认后调用 `POST /api/factory-reset`（需管理密码 + `confirm:"RESET"`）：
  - LAN → `10.171.172.1/24`；DHCP → `10.171.172.100–250` / `12h`；WiFi → 默认 SSID/密码；端口转发 → 清空全部规则；
  - 不改 v2rayA 订阅/节点、管理密码、SSH、系统/软件包、透明代理设置；
  - LAN/DHCP 有变化时强制客户端重新 DHCP。

## 验收标准

- [x] `/config` 可看到当前 WiFi 密码并修改 SSID/密码（实测修改为测试 SSID 5.9s 成功，hostapd ENABLED，wlan0 仍在 br0）
- [x] Factory Reset 一键恢复 LAN/DHCP/WiFi/端口转发默认（实测 24h→12h、WiFi 恢复默认、端口转发清空，约 6.1s）
- [x] 默认 WiFi 密码不出现在 Git 仓库（存 `/etc/luci-lite/defaults.json` 600；仓库为占位模板）
- [x] 文档 `docs/config-management.md` 增补 WiFi 与 Factory Reset 章节

## 备注

- 修复了 hostapd 重启校验等待过短（1.5s）导致误判失败的问题，现最多轮询 15s。
- 测试完成并恢复原有端口转发规则（`lenovo-ssh`）。

> AI生成
