---
title: 部署 2018 端口 LuCI 风格状态面板
labels: type/task, area/system, priority/P2
milestone: M3 安全加固与可观测
---

## 需求

在 2018 端口启动一个类似 OpenWrt LuCI 的只读状态页：展示当前连接的客户端、CPU/内存占用、风扇、温度，并聚合 v2rayA（2017 面板）的统计（当前连接速度等）。

## 实现

- Python 3 标准库 HTTP 服务 `dashboard/luci-lite/server.py` + 内嵌静态页 `index.html`，部署到板子 `/usr/local/lib/luci-lite/`；systemd unit `luci-lite.service` 已 enabled/运行。
- 数据在本机采集：`/proc`、sysfs 温度与 pwmfan、dnsmasq 租约、hostapd_cli、ip neigh、conntrack、`v2raya_core api statsquery`（聚合为直连/代理，不展示节点名）。
- 页面：系统/CPU/温度/PWM 风扇；内存/存储条；网络实时速率与接口表；v2rayA 代理/直连实时速率、累计、core/面板状态；DHCP 客户端租约（在线探测、信号、连接数）；无线网卡信息与关联终端表。
- 安全：只读、无外部资源、无访问日志；nftables 仅放行家庭局域网 `end1`/`br0` 到 tcp/2018。

## 验收标准

- [x] `http://192.168.1.80:2018/` 可访问，`/api/status` JSON 正常
- [x] 展示客户端、CPU/内存、温度、风扇（PWM）、v2rayA 代理/直连速率
- [x] 开机自启（unit enabled），nftables 规则已入库并加载
- [x] 文档 `docs/dashboard.md`

## 备注

- 面板不提供“断开客户端 / 改配置”等操作（纯只读监控）。
- 板子无风扇转速传感器，显示 PWM 百分比与冷却档位。

> AI生成
