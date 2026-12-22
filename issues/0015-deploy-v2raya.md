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

## 进展（2026-12-22）

- 已从官方 release 下载 `installer_debian_riscv64_2.5.18.deb` 并校验 sha256（`b7f2cea9…562e`，与 GitHub API asset digest 一致）。
- `sudo dpkg -i` 安装成功：`/usr/bin/v2raya`（2.5.18）、`/usr/bin/v2raya_core`（2.5.18，基于 xray-core 26.10.31），`/usr/share/v2raya/{geoip.dat,geosite.dat}` 已就位。
- 已写入 systemd drop-in 并启用服务，**临时监听 `192.168.1.80:2017`**（HTTP 200）；LAN 就绪后需改为 `10.171.172.1:2017`。
- 待办：LAN 连通后把面板监听从 `192.168.1.80:2017` 改为 `10.171.172.1:2017`；透明代理与 DNS 分流见 `#0016`。
- 2026-12-22 用户反馈：已完成管理员注册、订阅与代理组配置；现场确认 `v2raya`（panel 2017）与 `v2raya_core`（`/etc/v2raya/config.js`）均在运行，核心监听 `127.0.0.1:20170/20171/20172` 及 `127.2.0.17:53`。
- 详见 `docs/v2raya-deploy.md`，模板见 `configs/v2raya.service.d/override.conf`。

> AI生成
