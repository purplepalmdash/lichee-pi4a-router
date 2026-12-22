# 网络拓扑与地址规划（#0002）

> 已与用户确认：2026-12-22 · 状态：定稿，待实施（#0003 / #0004 / #0007 / #0008）

## 拓扑（目标态）

```mermaid
flowchart LR
    I[Internet] --> R["上级路由器<br/>LAN 192.168.1.0/24 · 网关 192.168.1.33"]
    R -- "end1 · WAN · DHCP 客户端" --> P["Lichee Pi 4A 软路由<br/>LAN 网关 10.171.172.1"]
    P -- "end0 · LAN" --> S[交换机]
    S --> C1[有线终端]
    P -. "wlan0 · 2.4GHz AP（#0007，可选）" .-> W[无线终端]
```

- 板子**挂在现有路由器后面**：上级路由 LAN → 板子 `end1`；`end0` 接交换机，承载新的 LAN 子网。
- WAN 由上级路由器直接分配 **DHCP** 地址（后续更换网络也沿用 DHCP 方式）。
- 现有网络与上级路由器不做任何改动，板子故障时下游设备可直接改接回上级路由，回退成本低。

## 接口角色

| 接口 | 角色 | 地址 / 配置 | 现状 |
| --- | --- | --- | --- |
| `end1` | **WAN（上游）** | DHCP 客户端；当前 `192.168.1.80/24`，网关 `192.168.1.33` | UP，1000Mb/s 全双工 |
| `end0` | **LAN** | 计划加入网桥 `br0`；`br0` 固定 `10.171.172.1/24` | 未接线（NO-CARRIER） |
| `wlan0` | **无线 AP（可选）** | 计划 AP 模式并桥接进 `br0` | DOWN；芯片 RTL8723DS，仅 2.4GHz，支持 AP（见 [wifi-ap.md](wifi-ap.md)） |

## 地址规划

| 项 | 值 |
| --- | --- |
| LAN 网段 | **10.171.172.0/24**（固定） |
| 网关 / 板子 LAN 地址 | **10.171.172.1** |
| 静态地址预留 | `10.171.172.2` – `10.171.172.99` |
| DHCP 地址池 | `10.171.172.100` – `10.171.172.250` |
| DHCP 租期 | 12h（实施时可调） |
| 下发给客户端的 DNS | **223.5.5.5、180.76.76.76** |
| dnsmasq 上游 DNS | 同上（223.5.5.5、180.76.76.76） |
| WAN 地址 | DHCP 动态获取（当前 192.168.1.80） |

> 注：用户原文 DNS 写作 `223.5.5.5/180.76.7676`，这里按百度公共 DNS `180.76.76.76` 理解；如有出入实施前可改。

## 服务设计

1. **转发与 NAT（#0003）**
   - `net.ipv4.ip_forward=1`（`/etc/sysctl.d/` 持久化）。
   - `nftables`：`input` 默认 reject/drop，放行 `lo`、已建立连接、ICMP、LAN 侧 DHCP/DNS/SSH；`forward` 放行 `br0 → end1`；`postrouting oif end1 masquerade`。
   - 规则文件保存在仓库 `configs/`，可一键加载。
2. **DHCP / DNS（#0004）**
   - `dnsmasq` 绑定 `br0`（只服务 LAN 侧）：地址池、网关 `10.171.172.1`、DNS `223.5.5.5, 180.76.76.76`，上游同地址。
   - 可按需加入静态租约。
3. **无线 AP（#0007）**
   - `wlan0`（RTL8723DS）以 AP 模式桥接进 `br0`，与有线终端同一个 `10.171.172.0/24` 子网，由同一份 dnsmasq 发地址。
   - 仅 2.4GHz / 150Mbps 级，定位为低速终端/访客接入，不作主力高速 Wi-Fi。
4. **WAN**
   - 继续由 NetworkManager 管 `end1`（现有连接 `Wired connection 2`，DHCP）。规划把 `end0`、`wlan0` 从 NetworkManager 中解除管理（unmanaged），交给 `br0` + hostapd + dnsmasq。

## 实施顺序

1. 备份 `/etc` 与当前 `nft list ruleset`、`ip addr`。
2. 创建 `br0`（`end0` + `wlan0`），给 `br0` 配 `10.171.172.1/24`。
3. #0003：sysctl + nftables（先 `nft -c -f` 校验；用定时器/自动回滚防止失联）。
4. #0004：dnsmasq 绑定 `br0`。
5. #0007：hostapd 起 AP（可选）。
6. #0008：LAN → WAN 转发吞吐测试。

## 回滚方案

- 板子位于现有路由器之后，**上级网络不受影响**；出问题时可把下游设备直接接回上级路由。
- 配置变更前保留：
  - 串口 `ttyS0`（115200）可登录；
  - 管理口 `end1` 上 SSH 持续可达（建议在 WAN 侧保留管理访问直到稳定）；
  - 变更前备份 `/etc`，并准备 5 分钟内自动撤销的机制（`systemd-run --on-active=300 ...`）。
- 单步回滚：停用 `dnsmasq` / 删除 `br0`/恢复 `end0` 由 NM 管理 / `nft flush ruleset`。

## 实施状态（2026-12-22）

### 已完成

- **网桥**：NetworkManager 连接 `lan-bridge`（`br0`，`10.171.172.1/24`，`ipv4.never-default`）与 `lan-port-end0`（`end0` 桥端口，slave-type bridge）；原 `Wired connection 1`（end0 DHCP）已删除。`end0` 无网线时 `br0` 为 NO-CARRIER，插线后自动 up。
- **转发**：`/etc/sysctl.d/99-lichee-router.conf` 设置 `net.ipv4.ip_forward=1`，已生效（`/proc/sys/net/ipv4/ip_forward=1`）。
- **NAT/防火墙**：`/etc/nftables.conf`（模板 `configs/nftables.conf`）加载 `table ip router`：
  - input 默认 drop，放行 lo/established、DHCP、SSH（end1 与 br0）、LAN 侧 53/67、ICMP；**临时放行 end1 的 tcp/2017**（v2rayA 面板，迁移到 LAN 后删除）
  - forward 仅 `br0 → end1`
  - postrouting `10.171.172.0/24 oif end1 masquerade`
  - `nftables.service` 已 enabled（`sysinit.target.wants`）
- **DHCP/DNS**：`dnsmasq-lan.service`（`/etc/systemd/system/`，模板 `configs/systemd/dnsmasq-lan.service`）+ `/etc/dnsmasq-lan.conf`（模板 `configs/dnsmasq-lan.conf`）：
  - 监听 `br0`（`10.171.172.1:53`），DHCP 池 `10.171.172.100–250`，租期 12h
  - 网关 `10.171.172.1`，下发 DNS `223.5.5.5`、`180.76.76.76`
- **测试（veth + netns 模拟 LAN 客户端）**：
  - DHCP：获得 `10.171.172.230/24`，router `10.171.172.1`，DNS `223.5.5.5`、`180.76.76.76`，租期 43200s
  - DNS：查询 `10.171.172.1:53`（dnsmasq）与 `223.5.5.5:53` 均返回应答
  - NAT：客户端直查 `223.5.5.5:53` 成功 → 转发 + masquerade 生效
- 变更前备份：板子 `/root/router-backup/before-0003.txt`。

### 待办

- [ ] 用户接通 `end0` 到树莓派后，做真实 LAN 客户端端到端复测（DHCP/DNS/NAT）。
- [ ] LAN 连通后：v2rayA 面板监听改到 `10.171.172.1:2017`。

### 透明代理与 DNS 实际方案（#0016，2026-12-22）

- **透明代理**：v2rayA `redirect` 模式 + 大陆白名单模式（core 运行中）。v2rayA 自动生成 `table inet v2raya`（prerouting 将 LAN 的 TCP 重定向到本机 52345，DNS 53 重定向到 52353）与 `table inet v2raya_dns`（output 53 重定向到 52353）。
- **本机防火墙配合**：`table ip router` input 额外放行 `br0 → tcp 52345/52353、udp 52353`，否则重定向流量会被默认 drop。
- **DNS**：DHCP 仍下发 `223.5.5.5`、`180.76.76.76`；LAN 的 :53 查询在 prerouting 被 v2rayA 截获交由其内置 DNS 模块解析：
  - `geosite:private` → `127.0.0.1:53`（direct）
  - `geosite:cn` → `223.5.5.5`（direct）
  - 其余默认 → `tcp://8.8.8.8`（经 proxy）；原默认 `1.0.0.1:53 via proxy` 的 UDP 方式报 `unexpected EOF`，改用 TCP 后正常
- **验证**（veth/netns 模拟 LAN 客户端）：google/youtube 解析成功；HTTPS google 204（656ms）、google 200（593ms）、youtube 200（788ms）、baidu 200（108ms）。
- **限制**：redirect 只代理 TCP；UDP（除 DNS）直连，浏览器 QUIC 会回退 TCP。如需 UDP 全代理可改 `tun`，同时要在 `table ip router` forward 放行 `br0 → TUN`。

### 切换为 TPROXY 模式（2026-12-22 晚）

用户将 v2rayA 透明代理实现方式由 `redirect` 改为 **`tproxy`**（大陆白名单模式不变）：

- 生成 `ip rule`：`from all fwmark 0x40/0xc0 lookup 100`；`ip route show table 100` → `local default dev lo scope host`。
- `table inet v2raya` 改为 prerouting 标记（`0x40`）+ `tproxy ip to 127.0.0.1:52345`，TCP/UDP 均接管；DNS 仍经 `redirect to :52353`。
- 监听：`*:52345`、`*:52353`（udp）、`*:52353`（tcp）。
- **nft 配合**：TPROXY 保留原始端口，`dport 52345` 匹配不到，需要额外放行 mark：
  `iifname "br0" meta mark & 0x000000c0 == 0x00000040 accept`（已加入 `configs/nftables.conf` 并加载；原 redirect 端口放行规则保留兼容）。
- **验证**（veth/netns 模拟 LAN 客户端）：DNS google 745ms、baidu 4ms；HTTPS google 204（579ms）、baidu 200（237ms）；UDP DNS 直查 `8.8.8.8:53` 461ms。TCP/UDP 均可经代理。

> AI生成
