---
title: 配置备份与恢复脚本
labels: type/task, area/system, priority/P2
milestone: M3 安全加固与可观测
---

## 背景

软路由配置（nftables、dnsmasq、网络配置、sysctl、systemd、v2rayA 等）分散在 `/etc`，板子若故障需要快速恢复。

## 验收标准

- [x] 执行一次备份并验证内容完整
- [x] 在板子或新系统上按文档演练恢复成功
- [x] 备份脚本、清单与恢复文档入库

## 结果（2026-12-22）

- 新增并部署脚本：`scripts/backup-config.sh`（板子 `/usr/local/sbin/router-backup-config.sh`）、`scripts/restore-config.sh`（`/usr/local/sbin/router-restore-config.sh`），支持 `--root DIR`、`--only PATH`、`--apply`，恢复前自动校验 `.sha256`。
- 备份产物：`/root/router-backups/router-config-20261222-150145.tar.gz`（25 条目，权限 600，含 WiFi PSK 与 v2rayA 订阅数据 — 禁止入库；sha256 `703fce3505094cecd9da15f932e2582135523d8b68863b40f8f6c37655631c69`）。
- **演练 1（临时根）**：`--root /tmp/restore-drill` 恢复，sha256 OK，与线上逐一比对 24/24 一致。
- **演练 2（真实单文件恢复）**：移走 `/etc/dnsmasq-lan.conf` 并停 `dnsmasq-lan` → `--only etc/dnsmasq-lan.conf` 恢复 → hash 与原文件一致 → 启动服务，端口 53 恢复；基准机实测 google 204（0.73s）、baidu 200（0.05s）。
- 详见 `docs/backup-restore.md`。

> AI生成
