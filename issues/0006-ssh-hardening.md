---
title: 系统与 SSH 安全加固
labels: type/task, area/security, priority/P2
milestone: M3 安全加固与可观测
---

## 背景

摸底发现：`debian` 用户免密 sudo、SSH 在线、无任何防火墙；板子将长期联网作为路由器，安全面暴露。

## 目标

- 统一防火墙策略（nftables）：input 默认拒绝，仅放行管理口 SSH 与必要服务。
- SSH：明确使用密钥登录，按需禁用密码登录并限制来源网段；确认免密 sudo 的保留必要性。
- 清理无用开机服务；确认系统更新策略（Debian security）。
- 管理口隔离（仅 LAN 可达）或写入 `docs/` 说明风险。

## 验收标准

- [ ] `nft list ruleset` 显示默认拒绝；失联前保留回滚路径
- [ ] SSH 管理仅来自管理网段
- [ ] 加固项形成清单与文档，重启后生效

> AI生成
