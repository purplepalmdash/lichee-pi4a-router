# 网口验证记录（#0001）

> 采集时间：2026-12-22 · 设备：Lichee Pi 4A（TH1520，内核 6.6.137-th1520）· 方式：SSH 只读采集

## 结论

- **两口硬件规格相同**：均为 TH1520 内置 GMAC（Synopsys **DWMAC1000**，User ID 0x10 / Synopsys ID 0x37），内核驱动 `st_gmac`（内建，版本 6.6.137-th1520）。
- **PHY 相同**：均为 Realtek **RTL8211F Gigabit Ethernet**（`phy_id 0x001cc916`），支持 10/100/1000BASE-T、自协商。
- **两口都是千兆口**，当前 `end1` 已协商为 **1000Mb/s 全双工**；`end0` 未接线（NO-CARRIER），无法测链路但对端能力相同。
- **角色规划**：`end0` → **LAN**（将来接内网交换机/设备）；`end1` → 接上游（当前接在 `192.168.1.0/24`，网关 `192.168.1.33`）。

## 基本信息

| 项目 | end0 | end1 |
| --- | --- | --- |
| 平台设备 | `ffe7070000.ethernet` | `ffe7060000.ethernet` |
| MAC | `be:6c:e2:b0:4d:27` | `be:6c:e2:b0:4d:28` |
| altname | `enxbe6ce2b04d27` | `enxbe6ce2b04d28` |
| PHYAD | 1（`stmmac-0:01`） | 2（`stmmac-0:02`） |
| 驱动 | `st_gmac` 6.6.137-th1520 | 同左 |
| 链路 | NO-CARRIER / DOWN（未接线） | UP，**1000Mb/s Full**，自协商 on，master-slave slave |
| 队列 | 8 tx / 8 rx | 8 tx / 8 rx |
| MTU | 1500（min 46，max 9000） | 1500（min 46，max 9000） |

## 关键输出

```
# ethtool -i end0 / end1
driver: st_gmac
version: 6.6.137-th1520
bus-info: ffe7070000.ethernet   (end0)
bus-info: ffe7060000.ethernet   (end1)

# ethtool end0 / end1 能力（两者一致）
Supported ports: [ TP MII ]
Supported link modes: 10baseT/Half 10baseT/Full
                      100baseT/Half 100baseT/Full
                      1000baseT/Full
Supported pause frame use: Symmetric Receive-only
Supports auto-negotiation: Yes
Port: Twisted Pair
PHYAD: 1 (end0) / 2 (end1)
```

```
# dmesg（th1520-dwmac）
th1520-dwmac ffe7070000.ethernet: User ID: 0x10, Synopsys ID: 0x37
th1520-dwmac ffe7070000.ethernet: DWMAC1000
th1520-dwmac ffe7070000.ethernet: DMA HW capability register supported
th1520-dwmac ffe7070000.ethernet: RX Checksum Offload Engine supported
th1520-dwmac ffe7070000.ethernet: TX Checksum insertion supported
th1520-dwmac ffe7070000.ethernet: Enhanced/Alternate descriptors
th1520-dwmac ffe7070000.ethernet: Enable RX Mitigation via HW Watchdog Timer
（ffe7060000.ethernet 同样一套日志）
```

- `cat /sys/class/net/end*/phydev/phy_id` → `0x001cc916`；PHY 驱动 → `RTL8211F Gigabit Ethernet`。
- 内核配置：`CONFIG_STMMAC_ETH=y`、`CONFIG_STMMAC_PLATFORM=y`（驱动内建，不依赖模块）。
- `ethtool` 已安装于 `/usr/sbin/ethtool`（普通用户 PATH 中不可见，需用绝对路径或 sudo）。

## 备注

- `end0` 无链路时的 `Speed: Unknown / Duplex: Unknown` 属正常，接上线后与 `end1` 对称。
- 两口 MAC 连续（`…4d:27` / `…4d:28`），由同一控制器 IP 生成。
- 后续 LAN/WAN 角色按上述规划写入 `docs/network-plan.md`（#0002）。

## 实际接树莓派验证（2026-12-22）

- `end0` 接入 Raspberry Pi 后 carrier 变为 1、operstate `up`，LOWER_UP。
- NetworkManager 连接 `lan-port-end0` 自动激活（`nmcli device status` → end0 connected / lan-port-end0），`end0` 自动加入 `br0`（`ip -br link show master br0` 同时列出 `end0` 与 `wlan0`）。
- dnsmasq 为树莓派分配 `10.171.172.131`（hostname `Raspberry-Pi-4`）；`ip neigh` 显示 REACHABLE，板子 ping 约 0.6ms。
- 结论：确认 `end0` 自动入桥正常，LAN 链路可用。

> AI生成
