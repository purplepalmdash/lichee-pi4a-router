# 2018 端口状态面板（LuCI 风格，只读）

> 日期：2026-12-22 · 对应 `#0019` · 服务名 `luci-lite.service`

## 访问

- 家庭局域网：`http://192.168.1.80:2018/`
- LAN / WiFi 侧：`http://10.171.172.1:2018/`
- 只读面板、**无登录**；nftables 仅放行 `end1` 与 `br0` 到 tcp/2018（其他接口默认 drop）。页面资源全部内嵌，无外部 CDN/网络依赖。
- 页面每 2 秒自动刷新 `/api/status`。

## 展示内容

| 区域 | 内容 |
| --- | --- |
| 系统 | 主机名、型号（Sipeed Lichee Pi 4A 16G）、架构（riscv64）、系统版本、内核、本地时间、运行时间、负载、**CPU 使用率**（总 + 每核）、**温度**（cpu-thermal / dev-thermal）、**风扇**（PWM 百分比 + 冷却档位；板子无转速传感器，故无 RPM） |
| 内存 / 存储 | 已用/总量、可用、缓存、Swap；`/` 与 `/boot` 使用率进度条 |
| 网络 | WAN(end1)、LAN(br0) 实时上下行速率；LAN 侧 conntrack 活动连接数；默认网关；接口表（角色、状态、IPv4、链路速率、实时收发、累计流量） |
| v2rayA（2017 面板） | core / 面板进程状态、PID、RSS、运行时长；**代理实时下行/上行速率（B/s 与 Mbps）**、直连实时速率、累计代流量；数据来自 `v2raya_core api statsquery`（127.0.0.1:35729），仅聚合为“直连/代理”，**不显示节点名称** |
| 客户端 | DHCP 租约表：主机名、IPv4、MAC、连接方式（WiFi/有线/未知）、信号（WiFi）、租约剩余、连接数（conntrack）、在线状态（WiFi 关联 / ICMP 探测 / 邻居表综合） |
| 无线 | 无线网卡信息卡（SSID、BSSID、信道/频率、加密 WPA2-PSK、关联数）、关联终端表（信号/噪声、RX/TX 速率、连接时长、流量）；无终端时显示空提示 |

## 数据来源

- `/proc/stat`、`/proc/meminfo`、`/proc/net/dev`、`/proc/uptime`、`/proc/loadavg`、`/proc/<pid>/status|stat`
- `/sys/class/thermal/thermal_zone*/temp`、`/sys/class/hwmon/hwmon0/pwm1`（pwmfan）、`/sys/class/thermal/cooling_device1`（pwm-fan 档位 0–3）
- `/var/lib/misc/dnsmasq.leases`（DHCP 租约）、`ip neigh`（邻居状态）、`/proc/net/nf_conntrack`（按客户端连接的条目数）
- `/usr/sbin/hostapd_cli -i wlan0 status / all_sta / sta <mac>`
- `/usr/bin/v2raya_core api statsquery --server=127.0.0.1:35729`（每 2 秒采样，增量计算速率；只返回直连/代理聚合值）
- `/usr/bin/ping -c1 -I br0 <lease_ip>`（每 15 秒对租约 IP 做一次轻量在线探测）

## 部署

- 代码：`dashboard/luci-lite/server.py`、`dashboard/luci-lite/index.html` → 板子 `/usr/local/lib/luci-lite/`
- systemd unit：`configs/systemd/luci-lite.service` → `/etc/systemd/system/luci-lite.service`，已 enable 并启动（`multi-user.target.wants`）
- nftables：`configs/nftables.conf` 增加 `end1/br0 → tcp 2018 accept`
- 接口：`GET /`（静态页面）、`GET /api/status`（JSON）
- 日志：服务不写访问日志（避免频繁写 eMMC）；采样错误输出到 journal（`luci-lite.service`）。

## 验证记录（2026-12-22）

- 页面 200，`/api/status` 返回完整 JSON：
  - 系统：`revyos-lpi4a`、`Sipeed Lichee Pi 4A 16G`、CPU ~4%、温度 ~50°C/48°C、风扇 PWM 26%（当前自动档位 1/3）
  - 内存 used ≈ 0.6 GB / 16.6 GB；存储 `/` 7.4%、`/boot` 17.9%
  - 接口表：end1/br0/end0 1000 Mb/s up、wlan0 up
  - v2rayA core 运行中、RSS 约 109 MB；代理实时速率与累计流量正常（StatsService 返回聚合值）
  - 客户端：`lenovo` 在线（ping/邻居）；`Raspberry-Pi-4` 租约仍在但当前断电/不可达（显示离线）；手机租约（未命名设备）当前未连接
- 服务重启正常；systemd unit 已启用。

## 配置页（`#0020`，`/config`）

状态页顶栏“网络设置”进入 `/config`：提供 **LAN 接口**（IPv4 地址/子网掩码）、**DHCP 服务器**（起始/结束地址、租期小时数）、**WiFi 设置**（SSID 与密码，当前默认密码明文可见）与 **端口转发**（增删改、启停、保存并应用）四个标签页，底部提供 **Factory Reset** 一键恢复默认。配置操作需要管理密码（HTTP Basic，用户名 `admin`，密码在板子 `/etc/luci-lite/admin_password`）；只读状态页仍无需密码。详见 [config-management.md](config-management.md)。

## 页面截图（2026-12-22）

### 状态页：系统 + 内存/存储

![状态页：系统、内存、存储](screenshots/status-system-memory-storage.jpg)

### 状态页：网络（WAN/LAN 实时速率与接口表）

![状态页：网络](screenshots/status-network.jpg)

### 状态页：无线（无线网卡信息与关联终端；截图中的 BSSID/MAC 已打码）

![状态页：无线](screenshots/status-wireless.jpg)

> AI生成
