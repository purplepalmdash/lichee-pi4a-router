---
title: 配置透明代理与 DNS 分流（TUN/TPROXY）
labels: type/task, area/network, priority/P2
milestone: M5 透明代理与智能分流（Passwall 类）
---

## 目标

- 选择透明代理模式（优先 `tun` auto-route，或 `tproxy`/`redirect`），与 `#0003` 的 nftables NAT 规则明确分工、避免冲突。
- 用 RoutingA 配置分流规则（国内直连、海外代理、广告拦截等）。
- DNS 防污染与分流：LAN 客户端 DNS 指向板子 dnsmasq，再按域名分流到 223.5.5.5 或代理解析（/fake-ip）；同步修订 `docs/network-plan.md`。
- 确保停用 v2rayA 后 LAN 直连立即恢复。

## 验收标准

- [x] LAN 客户端无需任何配置：国内直连、海外走代理，TCP 正常（redirect 模式下 UDP 仅 DNS 代理）
- [x] GFW 域名解析正确，无 DNS 泄漏
- [x] 规则与配置入库（不含凭据）
- [x] 更新 `docs/network-plan.md` 中 DNS 方案
- 重启后自恢复 / 停服后恢复直连：拆到 `#0018` 验证

## 实机确认（2026-12-22）

- 用户确认：手机/电脑连接 WiFi 后**海外站点可访问**。`#0016` 功能目标达成，关闭。

## 补充：切换 TPROXY 模式（2026-12-22 晚，关闭后）

- 用户在面板把实现方式从 `redirect` 改为 `tproxy`；v2rayA 生成 `ip rule fwmark 0x40/0xc0 lookup 100` 与 tproxy 规则（TCP/UDP 均接管），监听 `52345/52353`。
- 由于 TPROXY 保留原始 dport，原 `dport 52345` 放行不匹配，TCP 全被本机 input drop 丢弃；已在 `configs/nftables.conf` 增加 `iifname "br0" meta mark & 0x000000c0 == 0x00000040 accept` 并加载到 `/etc/nftables.conf`。
- veth/netns 模拟客户端验证：DNS google 745ms、baidu 4ms；HTTPS google 204（579ms）、baidu 200（237ms）；UDP DNS `8.8.8.8:53` 461ms。
- 注：若日后回切 `redirect`，原端口放行规则仍保留；若切 `tun`，还需 forward 放行 `br0 → tun`。

## 当前状态（2026-12-22）

- 基础网络已通：LAN `10.171.172.1/24`、dnsmasq、NAT 已验证；无线客户端可上国内站点。
- **阻塞点 A**：透明代理尚未在 v2rayA 面板中开启；检查时 `v2raya_core` 未运行（无 20170–20172 监听、无 TUN 设备、`ip rule` 仅默认规则、nft 无代理表）。需用户在面板里启动 core 并开启透明代理（优先 `tun`）。
- **阻塞点 B（待处理）**：我们的 `table ip router` forward 链目前只允许 `br0 → end1`；若启用 TUN，需要放行 `br0 → TUN` 的转发（具体 tun 接口名待开启后确认），否则无线/有线客户端流量会被我们的防火墙丢弃。
- DNS：当前 DHCP 下发 `223.5.5.5`/`180.76.76.76`；启用透明代理后按实测结果决定是否改为下发 `10.171.172.1` 并做分流/防污染。

## 进展（2026-12-22 下午）

- 用户在 v2rayA 面板启用透明代理：**redirect 模式 + 大陆白名单模式**，core 运行；生成 `inet v2raya`（prerouting TCP redirect→52345；DNS 53 redirect→52353）与 `inet v2raya_dns` 表。
- **已修复一个问题**：我们的 `table ip router` input 默认 drop 会丢弃被 redirect 到本机的 52345/52353 端口，导致 LAN 客户端 DNS 超时；已在 `configs/nftables.conf` 放行 `br0 → tcp 52345/52353`、`udp 52353` 并热加载到 `/etc/nftables.conf`。
- 修复后 veth/netns 模拟客户端实测：`www.baidu.com` 解析成功（约 13ms）、HTTPS 200（约 213ms）；`www.google.com`/`www.youtube.com`/`github.com` 解析返回 **SERVFAIL**。
- 定位：v2rayA DNS 模块的默认上游 `1.0.0.1:53 via proxy` 报错 `dns read data via dispatcher: unexpected EOF`；手工经 socks5（20170）UDP 查 `1.0.0.1`/`8.8.8.8` 均成功，TCP 查 `8.8.8.8` 也成功。→ 需把默认上游改为 `tcp://8.8.8.8`（或 `https://1.1.1.1/dns-query`）且出站走 proxy。
- 备注：`redirect` 模式只代理 TCP（UDP 除 DNS 外不走代理）；如需 UDP 全代理后续可改 `tun`（需同时在 nft forward 放行 `br0 → TUN`）。

## 验证结果（2026-12-22 下午，DNS 上游修改后）

用户将 v2rayA DNS 设置改为：规则 3（空域名列表 = 默认）→ `tcp://8.8.8.8`，出口 `proxy`；规则 1 `geosite:private → localhost direct`、规则 2 `geosite:cn → 223.5.5.5 direct` 保持不变。板子 `config.json` 已确认 `upstream-2 = 8.8.8.8:53 protocol=tcp proxy_tag=proxy`。

- v2rayA DNS（127.2.0.17）：`www.google.com → 142.251.x`、`www.youtube.com → 142.251.x`、`github.com → 140.82.114.4` 均解析成功；`www.baidu.com → 183.2.172.177` 约 11ms。
- 经 `10.171.172.1`（被 redirect 到 v2rayA DNS）查询 google 成功且 16ms（缓存）。
- **veth/netns 模拟 LAN 客户端实测**：
  - DNS：google 约 800ms 首次解析成功；baidu 13ms
  - HTTPS `google.com/generate_204` → **204**（656ms）；`google.com` → **200**（593ms）；`youtube.com` → **200**（788ms）；`baidu.com` → 200（108ms）
- 结论：LAN 透明代理链路（redirect + 大陆白名单 + DNS 分流）已打通；`redirect` 仅代理 TCP（UDP 除 DNS 外直连），如需 QUIC/UDP 全代理后续可切 `tun`。
- 待办：用户手机/PC 实机复测 google；重启后自动恢复验证。

> AI生成
