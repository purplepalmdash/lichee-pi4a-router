---
title: 一键交付包：install.sh 与新手安装指南
labels: type/docs, area/tooling, priority/P1
milestone: M4 文档归档与发布
---

## 需求

不只自己跑通，还要让拿到同款 Lichee Pi 4A（Debian 13 revyos）的新手能够按交付包复刻整套软路由（软件包、配置、防火墙、2018 面板、备份/恢复、v2rayA 后续步骤）。

## 交付内容

- `install.sh`（仓库根目录，一键/幂等安装）：
  - 校验 riscv64 + end0/end1/wlan0；参数校验与自动推导默认 LAN/DHCP；自动生成 WiFi/管理密码（或通过参数指定）。
  - 安装依赖：nftables / dnsmasq-base / NetworkManager；hostapd 2.10（优先用 `vendor/hostapd_2.10-24+deb13u1_riscv64.deb`，内置 sha256 校验）；v2rayA 2.5.18（GitHub release 下载 + sha256 校验，可 `--v2raya-deb` 离线指定）。
  - 生成/写入：sysctl、`/etc/nftables.conf`（按 LAN 网段替换）、`/etc/nftables.d/port-forwards.nft`、`/etc/dnsmasq-lan.conf`、`/etc/hostapd/lan.conf`（600）、`/etc/luci-lite/{admin_password,defaults.json}`（600）、systemd units、v2rayA drop-in、luci-lite 三文件、备份/恢复脚本。
  - 配置 NetworkManager `lan-bridge` + `lan-port-end0`（清理 end0 旧连接；wlan0 设 unmanaged）；默认精简桌面；启用并启动 nftables/dnsmasq-lan/hostapd-lan/v2raya/luci-lite。
  - 安装后打印并写入 `/root/router-install-info.txt`（600）：地址、WiFi SSID/密码、2018 管理密码、v2rayA 后续步骤。
- `vendor/hostapd_2.10-24+deb13u1_riscv64.deb`（离线包，sha256 `cb66b844…`）。
- `docs/install.md`：硬件/系统前提、获取包、一键安装参数、首次验证 5 分钟清单、v2rayA 手工配置步骤（订阅/大陆白名单/TPROXY/DNS 规则）、`/config` 常用配置、备份/排障/安全提醒/已知边界。
- `scripts/build-release.sh`：打包 `dist/lichee-pi4a-router-v0.2.0.tar.gz`（含 README/ROADMAP/CHANGELOG/install.sh/docs/configs/dashboard/scripts/vendor）与 `.sha256`。
- README 增加“快速开始 / 交付包”入口。

## 验收标准

- [x] `install.sh` 语法检查通过（`bash -n`），`--help` 正常；参数推导与密码生成实现
- [x] 交付包 tar.gz 可构建并生成 sha256
- [x] 新手指南 `docs/install.md` 完整（含 v2rayA 手工步骤与验证清单）
- [x] README / ROADMAP / CHANGELOG 更新

## 备注

- 安装脚本的核心操作（NM 网桥、hostapd/v2rayA 安装、nftables、服务、面板、密码文件）均已在当前板子上逐项实测；脚本未在全新板子上做整机重装验证（需第二块板/重刷镜像）。
- 仓库已包含所有脱敏模板/代码；真实默认 WiFi 密码与管理密码仅在安装时生成并写入板子本地 600 文件，不入库。

> AI生成
