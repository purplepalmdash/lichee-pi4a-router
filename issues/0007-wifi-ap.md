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
- [x] 客户端可连接并拿到 `10.171.172.x` 地址（已关联，租约 `10.171.172.220`）
- [x] 无线客户端经板子可访问外网（国内直连、海外经透明代理均可访问）
- [x] 吞吐/延迟数据由 `#0008`/`#0017` 跟踪（不阻塞本任务）
- [x] 配置模板入库（不含密码）

## 部署结果（2026-12-22）

- 安装 `hostapd` 2.10-24+deb13u1（riscv64，来自 Debian trixie 镜像）；2.11-10 需要 `libnl >= 3.11`，板子为 3.7.0 不兼容，故用 2.10。
- 配置文件 `/etc/hostapd/lan.conf`（chmod 600，密码仅存在板子；模板见 `configs/hostapd-lan.conf.example`）：
  - `interface=wlan0`、`driver=nl80211`、`bridge=br0`、`hw_mode=g`、`channel=6`、`country_code=CN`、`ieee80211n=1`
  - `ssid=LicheePi-4A`、`wpa=2`、`wpa_key_mgmt=WPA-PSK`、`rsn_pairwise=CCMP`
- systemd unit：`hostapd-lan.service`（模板 `configs/systemd/hostapd-lan.service`），已 enabled 并启动。
- NetworkManager：`nmcli device set wlan0 managed no` + `/etc/NetworkManager/conf.d/99-unmanaged-wlan0.conf`（模板 `configs/NetworkManager/99-unmanaged-wlan0.conf`）。
- 现场状态：`hostapd_cli status` → `state=ENABLED`、`freq=2437`、`channel=6`、`ssid[0]=LicheePi-4A`、`bssid[0]=2c:05:47:e8:15:d8`；`wlan0` UP LOWER_UP 并已在 `br0` 下；`br0` UP `10.171.172.1/24`。
- `dnsmasq-lan` 继续在 `br0` 上提供 DHCP/DNS，无线客户端加入后自动与 `end0` 同子网。
- 待办：用户用客户端连接 SSID `LicheePi-4A`（WPA2-PSK，密码见聊天记录，不入库）验证 DHCP 与上网，随后补充吞吐/延迟数据。

## 客户端实测（2026-12-22）

- 客户端成功关联：`hostapd_cli all_sta` 显示 `[AUTH][ASSOC][AUTHORIZED][WHT/WMM]`，dnsmasq 租约 `10.171.172.220` → **WiFi 链路 + DHCP 正常**。
- 国内网站可正常访问 → **br0 → NAT → end1 通道正常**，WiFi 链路验证通过。
- 国外网站（google 等）暂不可达：透明代理尚未开启（见 `#0016`），且检查时 `v2raya_core` 未在运行、无 TUN/ip rule 规则。
- 待办：待透明代理开启后复测海外访问；补吞吐/延迟数据（#0008/#0017）。

## 最终验证（2026-12-22）

- 透明代理（`#0016`）开通后，用户实机确认 WiFi 客户端海外站点可访问，国内正常。
- LAN 实接：树莓派接 `end0` 后，NetworkManager `lan-port-end0` 自动激活，`end0` 自动加入 `br0`（carrier UP）；dnsmasq 分配 `10.171.172.131`（hostname `Raspberry-Pi-4`），板子 ping 约 0.6ms。
- 吞吐/延迟测试转 `#0008`/`#0017`。本任务完成。

> AI生成
