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

- [ ] LAN 客户端无需任何配置：国内直连、海外走代理，TCP/UDP 正常
- [ ] GFW 域名解析正确，无 DNS 泄漏
- [ ] 重启后自动生效；停止服务后恢复直连
- [ ] 规则与配置入库（不含凭据）
- [ ] 更新 `docs/network-plan.md` 中 DNS 方案

## 当前状态（2026-12-22）

- 基础网络已通：LAN `10.171.172.1/24`、dnsmasq、NAT 已验证；无线客户端可上国内站点。
- **阻塞点 A**：透明代理尚未在 v2rayA 面板中开启；检查时 `v2raya_core` 未运行（无 20170–20172 监听、无 TUN 设备、`ip rule` 仅默认规则、nft 无代理表）。需用户在面板里启动 core 并开启透明代理（优先 `tun`）。
- **阻塞点 B（待处理）**：我们的 `table ip router` forward 链目前只允许 `br0 → end1`；若启用 TUN，需要放行 `br0 → TUN` 的转发（具体 tun 接口名待开启后确认），否则无线/有线客户端流量会被我们的防火墙丢弃。
- DNS：当前 DHCP 下发 `223.5.5.5`/`180.76.76.76`；启用透明代理后按实测结果决定是否改为下发 `10.171.172.1` 并做分流/防污染。

> AI生成
