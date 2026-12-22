---
title: 服务精简与防火墙规则核对
labels: type/task, area/security, priority/P2
milestone: M3 安全加固与可观测
---

## 范围调整

按用户要求，SSH 登录方式、免密 sudo、系统更新策略等**安全加固由用户自行处理**；本任务只覆盖**服务精简**与**防火墙规则核对**。

## 验收标准

- [x] 防火墙规则核对：input/forward 默认 drop，仅保留必要白名单；规则收紧并热加载，回滚配置在 `configs/nftables.conf`
- [x] 服务精简完成并记录（`docs/service-trim-and-firewall-audit.md`）
- [x] 文档包含规则对照、监听端口开放面与回退说明
- SSH / 免密 sudo 等安全加固：由用户自行处理（不在本任务范围）

## 结果（2026-12-22）

- **服务精简**：
  - 默认目标切到 `multi-user.target`，移除 `display-manager.service`（lightdm），停止 Xorg/XFCE/桌面会话；
  - 停用并取消自启：`rtkit-daemon`、`udisks2`、`upower`、`blueman-mechanism`、`auto-hciattach`、`wpa_supplicant.service`、`systemd-networkd(.service/.socket/-wait-online)`、`NetworkManager-wait-online`；清理 masked 的 `hostapd.service` wants 链接；
  - 精简后保留：`NetworkManager`、`cron`、`dnsmasq-lan`、`e2scrub_reap`、`hostapd-lan`、`networking`、`pvrsrvkm`、`remote-fs.target`、`ssh`、`v2raya`、`nftables`（sysinit）。
  - 效果：内存 used ≈ 581 MB / available 15.2 GB，进程 ≈ 163；精简前 systemd 链接备份 `/root/router-backup/systemd-links-before-trim-1449.tar.gz`。
- **防火墙核对**：
  - DHCP 客户端回包规则加 `iifname "end1"`；移除 redirect 遗留的 `br0 → tcp 52345`；保留 DNS redirect `52353` 与 TPROXY mark `0x40` 规则；2017 面板按用户决定保留 end1/br0 放行。
  - 规则表/监听端口对照见 `docs/service-trim-and-firewall-audit.md`。
  - 变更后用真实 LAN 客户端验证：google 204（约 1.3s）、baidu 200（约 47ms）。
- 详见 `docs/service-trim-and-firewall-audit.md`。

> AI生成
