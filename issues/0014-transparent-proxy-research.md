---
title: 评估 Passwall 类透明代理方案（订阅 + 透明代理 + 分流）
labels: type/research, area/network, priority/P2
milestone: M5 透明代理与智能分流（Passwall 类）
---

## 背景

用户希望实现类似 OpenWrt Passwall 的效果：节点订阅与自动更新、节点测速选优、规则分流、LAN 透明代理、DNS 防污染。

## 结论

**可行**。Passwall 是 OpenWrt 专用组件，无法直接装在 Debian 上；Debian + RISC-V 上推荐 **v2rayA 2.5.18**（官方提供 `installer_debian_riscv64_2.5.18.deb`，自带 core 与 geoip/geosite）：

- Web 面板 `:2017`，订阅导入与自动更新，多协议（VMess/VLESS/SS/Trojan/Hy2/TUIC/Juicity/AnyTLS/WG 等），节点延迟选优，RoutingA 规则分流
- 透明代理支持 `redirect` / `tproxy` / `tun`（需 root、iptables 或 nftables、`/dev/net/tun`、iproute2）
- 备选：sing-box 1.14.10（riscv64 deb 可用，无原生订阅/面板）、mihomo 1.19.35（riscv64 可用，支持 Clash 订阅）

## 本机条件

- 内核：`CONFIG_TUN=m`、`CONFIG_NFT_TPROXY=m`、`CONFIG_NETFILTER_XT_TARGET_TPROXY=m`、`CONFIG_IP_NF_TARGET_REDIRECT=m` 等均在
- `/dev/net/tun` 存在；iptables、iproute2、nftables 已安装
- riscv64 构建：v2rayA 2.5.18、Xray-core 26.11.9、sing-box 1.14.10、mihomo 1.19.35 均有官方包
- 4×C910 + 16GB，根分区空闲 103G；无硬件加密加速，代理吞吐需实测

## 风险/待设计

- 透明代理规则与 `#0003` nftables 共存与回滚
- DNS 防污染与分流需要修订 `#0002` 的 DNS 方案
- 面板 `:2017` 仅 LAN 监听；订阅/节点凭据不入库

## 验收标准

- [x] 方案对比、条件核对与可行性结论记录到 `docs/transparent-proxy.md`
- [x] 用户确认采用 v2rayA 方案后关闭本 Issue

## 决定（2026-12-22）

用户确认采用 **v2rayA**。本 Issue 关闭，进入 `#0015` 部署与订阅管理。

详见 `docs/transparent-proxy.md`。

> AI生成
