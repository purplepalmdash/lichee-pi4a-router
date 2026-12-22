---
title: 配置 WireGuard 远程接入
labels: type/task, area/network, priority/P2
milestone: M2 外网接入与远程访问
---

## 背景

软路由上线后，需要在外网安全回连内网（远程管理、访问内网服务）。

## 目标

- 安装 `wireguard-tools`，生成服务端密钥与接口配置。
- 规划隧道网段、路由（AllowedIPs）、是否全隧道。
- 使用 nftables 只开放 WireGuard 监听端口。
- 客户端配置模板与一键生成脚本（私钥不入库）。

## 验收标准

- [ ] 外网客户端握手成功并能访问内网指定资源
- [ ] 重启后接口自动拉起
- [ ] 密钥、私钥、真实 endpoint 不进入 Git
- [ ] 文档记录端口、网段与客户端接入步骤

## 决定（2026-12-22）

按用户要求**关闭本 Issue，暂缓（not planned）**，不作为当前交付的阻塞项。

原因 / 前置条件：
- 板子 WAN 位于上级路由器后（私网 `192.168.1.80`，无公网 IPv4/全局 IPv6）；WireGuard 回连需要在上级路由器做 UDP 端口映射 + 公网 IP，或改用中继方案（如 Tailscale/ZeroTier），目前不具备该前提。
- 内核 `CONFIG_WIREGUARD=m` 可用，但 `wireguard-tools` 尚未安装（riscv64 需另行装包）。
- 待后续有明确外网回连需求且具备公网入口/中继条件时再重开实施。

> AI生成
