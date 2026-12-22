---
title: 配置备份与恢复脚本
labels: type/task, area/system, priority/P2
milestone: M3 安全加固与可观测
---

## 背景

软路由配置（nftables、dnsmasq、网络配置、sysctl 等）分散在 `/etc`，板子若故障需要快速恢复。

## 目标

- 编写备份脚本（`scripts/backup.sh`）：打包 `/etc` 关键配置、nftables 规则、已启用服务列表。
- 备份产物保存在仓库外或加密后外置（不含私钥/密码）。
- 编写恢复步骤与演练记录，尽量支持“一台新板子一键恢复”。

## 验收标准

- [ ] 执行一次备份并验证内容完整
- [ ] 在板子或新系统上按文档演练恢复成功
- [ ] 备份脚本、清单与恢复文档入库

> AI生成
