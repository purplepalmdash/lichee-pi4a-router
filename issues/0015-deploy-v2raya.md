---
title: 部署 v2rayA 与订阅管理
labels: type/task, area/network, priority/P2
milestone: M5 透明代理与智能分流（Passwall 类）
---

## 目标

- 下载并安装官方 `installer_debian_riscv64_2.5.18.deb`（自带同版本 core 与 geoip/geosite）。
- 服务仅监听 LAN 地址 `10.171.172.1:2017`（或先 `--address 127.0.0.1:2017` 后改），启用 `v2raya.service`。
- 首次启动立即注册管理员；导入订阅链接并设置自动更新间隔；节点测速与分组。
- 订阅 URL、节点信息、管理员密码本地保存（chmod 600），**不入库**。

## 验收标准

- [ ] 面板可从 LAN 访问，WAN 侧不可达
- [ ] 订阅导入成功，节点可测速、可选优
- [ ] 订阅按设定间隔自动更新
- [ ] 重启后服务与节点自动恢复
- [ ] 停止/卸载步骤与回滚说明记录到 `docs/`

> AI生成
