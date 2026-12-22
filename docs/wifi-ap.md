# 板载无线网卡 AP 模式可行性（#0007）

> 调研日期：2026-12-22 · 方式：SSH 只读采集
> 结论：**可以开 AP**，但硬件是 RTL8723DS，仅 2.4GHz / 802.11n，适合低速终端与访客网络。

## 结论摘要

- `wlan0` 实际由 **Realtek RTL8723DS** 驱动（`rtw_8723ds`，SDIO_ID `024C:D723`），**不是 AIC8800**。
- NetworkManager 报告 `WIFI-PROPERTIES.AP: yes`、`WPA/WPA2: yes`、`2GHZ: yes`、`5GHZ: no`、`6GHZ: no`、`MESH: yes`。
- `hostapd`、`iw` 未安装；`/usr/sbin/wpa_supplicant`、`/usr/sbin/dnsmasq` 已存在。
- 可行方案：`hostapd` 把 `wlan0` 做成 AP 并桥接进 LAN 网桥 `br0`（与 `end0` 同一 `10.171.172.0/24` 子网）。

## 实测证据

```
# nmcli -f GENERAL.DRIVER,GENERAL.STATE,WIFI-PROPERTIES device show wlan0
GENERAL.DRIVER:        rtw_8723ds
GENERAL.STATE:         30 (disconnected)
WIFI-PROPERTIES.WPA:   yes
WIFI-PROPERTIES.WPA2:  yes
WIFI-PROPERTIES.AP:    yes
WIFI-PROPERTIES.2GHZ:  yes
WIFI-PROPERTIES.5GHZ:  no
WIFI-PROPERTIES.6GHZ:  no
WIFI-PROPERTIES.MESH:  yes

# NetworkManager 日志
device (wlan0): driver supports Access Point (AP) mode

# SDIO
/sys/bus/sdio/devices/mmc2:0001:1 -> DRIVER=rtw_8723ds SDIO_ID=024C:D723
```

补充：系统加载了 `aic8800_bsp` 并装有 `aic8800` 固件，但没有任何 netdev 绑定到 it；实际无线接口只有 `wlan0`（RTL8723DS）。此前“AIC8800 无线”的记录有误，以此为准。

## 能力与限制

| 项 | 说明 |
| --- | --- |
| 频段 | 仅 2.4GHz（不支持 5GHz/6GHz） |
| 速率 | 802.11n 1T1R，理论 72/150Mbps，真实吞吐预计数十 Mbps 级 |
| 加密 | WPA/WPA2-PSK（CCMP）支持 |
| 工作模式 | AP、MESH、Ad-Hoc 均报告支持 |
| 驱动 | 内核 6.6.137-th1520 内建 `rtw88_8723ds`（mac80211/cfg80211 栈） |
| 缺的软件 | `hostapd`、`iw`（需 apt 安装） |

## 推荐方案

**方案 A（推荐）：hostapd + Linux bridge `br0`**

- `br0` 成员：`end0`（有线 LAN）+ `wlan0`（AP 模式）；`br0` 地址 `10.171.172.1/24`。
- `hostapd`：`interface=wlan0`、`bridge=br0`、`hw_mode=g`、`channel=6`、`country_code=CN`、`wpa=2`、`wpa_key_mgmt=WPA-PSK`、`rsn_pairwise=CCMP`、SSID 暂定 `LicheePi-AP`。密码不入库（模板/占位符，部署时由本地文件提供）。
- `dnsmasq` 绑定 `br0` 统一给有线/无线客户端发 `10.171.172.100–250`。
- NetworkManager 只继续管理 `end1`（WAN）；将 `end0`、`wlan0` 设为 unmanaged，避免冲突。

**方案 B（备选）：NetworkManager AP 模式**

- `nmcli connection add type wifi ifname wlan0 con-name ... 802-11-wireless.mode ap ...` 可快速起热点。
- 但默认会启 `shared` IPv4（自带 `10.42.0.1/24` 与内置 dnsmasq），要改成 `10.171.172.0/24` 并桥接 `end0` 较绕，不优先。

## 实施步骤（待执行）

1. `sudo apt install hostapd iw`
2. 配置 `br0` + `hostapd.conf`（模板入库）
3. 启动 AP，验证：客户端关联成功、拿到 `10.171.172.x` 地址、能经板子上网
4. 测吞吐/延迟，记录到 `docs/benchmark.md`
5. 结果更新到本文件与 Issue `#0007`

## 注意事项

- 2.4GHz 与蓝牙共用射频，开启蓝牙时吞吐可能受影响。
- NetworkManager 默认会随机化 MAC，AP 场景需固定为 permanent/stable。
- 单射频 1x1，不要期望 AP + STA 中继同时高性能。
- 安全：AP 仅放在 LAN 侧（`br0`），不要桥到 WAN `end1`。

## 实施记录（2026-12-22）

- **hostapd**：从 Debian trixie riscv64 镜像安装 `hostapd_2.10-24+deb13u1`（2.11-10 需要 `libnl>=3.11`，板子 libnl 3.7.0 不兼容）。
- **配置** `/etc/hostapd/lan.conf`（chmod 600，密码不入库；模板 `configs/hostapd-lan.conf.example`）：
  `interface=wlan0`、`driver=nl80211`、`bridge=br0`、`hw_mode=g`、`channel=6`、`country_code=CN`、`ieee80211n=1`、`ssid=LicheePi-4A`、`wpa=2`、`wpa_key_mgmt=WPA-PSK`、`rsn_pairwise=CCMP`。
- **服务**：`hostapd-lan.service`（模板 `configs/systemd/hostapd-lan.service`）已 enabled 并运行。
- **NetworkManager**：`wlan0` 设为 unmanaged（运行时 `nmcli device set wlan0 managed no` + `/etc/NetworkManager/conf.d/99-unmanaged-wlan0.conf`）。
- **运行状态**：
  - `hostapd_cli status` → `state=ENABLED`、`freq=2437`、`channel=6`、`ssid[0]=LicheePi-4A`、`bssid[0]=2c:05:47:e8:15:d8`
  - `wlan0`：UP、LOWER_UP，`ip link show master br0` 可见 `wlan0` 与 `end0`
  - `br0`：UP，`10.171.172.1/24`
  - `dnsmasq-lan`（Dnsmasq 2.90）继续在 `br0` 上服务 DHCP/DNS
- **待验证**：手机/笔记本连接 `LicheePi-4A`（WPA2-PSK）获取 `10.171.172.x` 并上网；补测吞吐/延迟。

## 客户端实测（2026-12-22）

- 关联成功（`hostapd_cli all_sta` → AUTH/ASSOC/AUTHORIZED/WMM/HT），租约 `10.171.172.220`，网关 `10.171.172.1`。
- 国内站点访问正常 → WiFi + 桥接 + NAT 链路 OK。
- 海外站点不可达：透明代理未启用（且当时 `v2raya_core` 未运行、无 TUN/ip rule 规则），属 `#0016` 范畴。

> AI生成
