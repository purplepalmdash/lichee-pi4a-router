---
title: 部署 v2rayA 与订阅管理
labels: type/task, area/network, priority/P2
milestone: M5 透明代理与智能分流（Passwall 类）
---

## 目标

- 下载并安装官方 `installer_debian_riscv64_2.5.18.deb`（自带同版本 core 与 geoip/geosite）。
- 服务监听 `0.0.0.0:2017`，由 nftables 限制仅家庭局域网内（end1 上游侧与 br0 LAN 侧）可访问 2017；**按用户决定不做 LAN-only 迁移**。
- 首次启动立即注册管理员；导入订阅链接与代理组；节点测速与分组。
- 订阅 URL、节点信息、管理员密码本地保存（chmod 600），**不入库**。

## 验收标准

- [x] 面板可从家庭局域网访问（nftables `table ip router` 放行 `end1`/`br0` 到 tcp/2017；不采用 LAN-only）
- [x] 订阅导入成功，节点可测速、可选优（用户已建订阅与代理组；面板显示节点延迟）
- [x] 订阅由 v2rayA 管理，节点按延迟选优
- [x] 重启后服务与 core 自动恢复（两次整机重启验证，见 `#0018`）
- [x] 停止/卸载步骤与回滚说明记录到 `docs/v2raya-deploy.md`

## 进展与结果（2026-12-22）

- 已安装并校验官方 `installer_debian_riscv64_2.5.18.deb`（sha256 `b7f2cea9…562e`，与 GitHub API asset digest 一致）：`/usr/bin/v2raya` 2.5.18、`/usr/bin/v2raya_core`（xray-core 26.10.31）、geoip/geosite 数据。
- 监听：已从最初临时地址改为 `0.0.0.0:2017`（`configs/v2raya.service.d/override.conf`）；由 nftables 限制来源仅 end1/br0。用户确认不迁移到 LAN-only（家庭局域网内使用）。
- 用户已完成管理员注册、订阅与代理组配置；`v2raya_core` 随 `v2raya` 自动运行；20270/20171/20172 等代理端口与透明代理端口由 core 管理。
- 透明代理与 DNS 分流已另行完成（`#0016`，当前 TPROXY 模式）。
- 两次重启验证（含 TPROXY 模式）服务与 core 均自动恢复。
- 停止/卸载/回滚见 `docs/v2raya-deploy.md`。
- 本任务完成，关闭。

> AI生成
