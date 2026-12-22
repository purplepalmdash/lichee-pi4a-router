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

> AI生成
