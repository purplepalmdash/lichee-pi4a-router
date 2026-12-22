# Lichee Pi 4A 软路由改造

把一块 **Sipeed Lichee Pi 4A（TH1520，RISC-V）** 改造成一台可用的软路由。

> **新用户请先阅读：[docs/install.md](docs/install.md)**
> 里面包含**完整的详细命令与逐步说明**：刷机准备、一键安装脚本全部参数、首次验证检查命令、v2rayA 手工配置、`/config` 各项设置、备份恢复与故障排查。本 README 只提供概览与一键入口。

- **设备**：Sipeed Lichee Pi 4A · TH1520 · 4×C910 @1.85GHz · 16GB RAM · 128GB eMMC
- **系统**：Debian 13 (trixie) revyos · 内核 6.6.137-th1520
- **地址**：`192.168.1.80`（end1，当前 DHCP）
- **当前阶段**：核心功能与一键交付包已完成；已在新刷的板子上完成整机安装验证（2026-12-22）

## 给新用户：一键安装 / 交付包

想在自己的 Lichee Pi 4A（Debian 13 revyos）上复刻同款软路由：

**详细命令、参数说明与验证步骤全部在 [docs/install.md](docs/install.md)（必读）。**

```bash
git clone https://github.com/purplepalmdash/lichee-pi4a-router.git
cd lichee-pi4a-router
sudo bash install.sh        # 自动装依赖/写配置/起服务；完成后输出 WiFi 密码、2018 管理密码与后续步骤
```

- 完整命令手册：[docs/install.md](docs/install.md)（安装参数、首次验证、v2rayA 订阅/TPROXY/DNS 配置、`/config`、备份/排障）
- 完整交付包：`scripts/build-release.sh` 生成 `dist/lichee-pi4a-router-v0.2.0.tar.gz`（含 install.sh、vendor hostapd deb、configs、dashboard、scripts、docs）。
- 安装后仍需手工完成 v2rayA 面板的订阅导入 / TPROXY / DNS 分流（步骤与截图见 [docs/install.md](docs/install.md) 第 4 节）。

## 项目目标

1. 以这块板子替代/补充现有家用或实验室路由器，承担 **LAN 网关、NAT 转发、DHCP/DNS** 等基础职责。
2. 在此基础上按需叠加 **远程接入（WireGuard）、无线 AP、流量监控、配置备份** 等能力。
3. 所有配置、脚本、决策记录全部进入 Git 仓库，最终 **同步到 GitHub**，做到可复现、可回滚、可协作。

### 非目标

- 不在首版追求 10G/2.5G 线速转发或专业级防火墙功能（C910 四核的性能边界需实测）。
- 不默认启用容器/虚拟机等重负载。
- 不把 NPU（VHA）作为软路由的前置依赖，仅作可选评估。

## 硬件与系统现状

| 项目 | 现状 |
| --- | --- |
| 型号 | Sipeed Lichee Pi 4A（`sipeed,lichee-pi-4a` / `thead,th1520`） |
| CPU | 4 × T-Head C910，RV64GC，最高 1.85GHz；`xtheadvector` 因 Ghostwrite 被内核禁用 |
| 内存 | 16GB 物理（`free -m` total 15815 MB，`MemTotal` 16194568 kB），CMA 预留 768MiB；另有 4GB swap |
| 存储 | eMMC Y2P128 116.5GiB：`/boot` 500M，`swap` 4G，`/` 112G（已用 3.6G） |
| GPU | PowerVR / etnaviv GC620，`pvrsrvkm.service` 已启用，`/dev/dri` 齐全 |
| NPU | VHA（`img,ax3386-nna`），驱动为模块 `vha`，默认未加载；手动 `modprobe vha` 后出现 `/dev/vha0`，用户态运行时未装 |
| 网络 | `end1` UP（192.168.1.80/24，1000Mb/s 全双工，网关 192.168.1.33）；`end0` DOWN（未接线，规划为 LAN 口，硬件同 end1）；`wlan0`（RTL8723DS，2.4GHz，支持 AP）DOWN |
| 桌面 | XFCE + lightdm，Chromium 109，Python 3.11（无 pip），OpenJDK 17 |
| 工具链 | **未安装** gcc/g++/make/cmake/git/curl/wget/docker/podman |

详细摸底见 [docs/hardware-survey.md](docs/hardware-survey.md)，网口验证见 [docs/nic-verification.md](docs/nic-verification.md)，网络规划见 [docs/network-plan.md](docs/network-plan.md)，透明代理评估见 [docs/transparent-proxy.md](docs/transparent-proxy.md)，架构说明见 [docs/architecture.md](docs/architecture.md)，无线 AP 见 [docs/wifi-ap.md](docs/wifi-ap.md)，NPU 排查见 [docs/npu-vha.md](docs/npu-vha.md)。

## 里程碑

| 里程碑 | 目标 | 状态 |
| --- | --- | --- |
| M0 硬件与基线摸底 | 摸清硬件、系统、网络与外设，形成基线文档 | 已完成 |
| M1 软路由基础平台 | 双网口规划、内核转发与 nftables NAT、dnsmasq（DHCP/DNS）、吞吐基线 | 进行中 |
| M2 外网接入与远程访问 | WAN 接入（DHCP/PPPoE）、WireGuard、无线 AP 评估 | 待开始 |
| M3 安全加固与可观测 | 服务精简、监控（2018 状态面板）、配置备份 | 已完成（SSH 等由用户自管） |
| M4 文档归档与发布 | GitHub 仓库发布、看板、CI 与文档归档 | 已完成（Projects 看板可选） |
| M5 透明代理与智能分流（Passwall 类） | 节点订阅与自动更新、规则分流、LAN 透明代理与 DNS 防污染 | 评估完成，待确认 |

完整拆解、范围与风险见 [ROADMAP.md](ROADMAP.md)。

## 任务看板（仓库内视图）

GitHub 上的 Issues / Projects 看板由本仓库 `issues/` 与 `pm/` 目录同步而来，**仓库是任务数据的唯一事实来源**。

| 编号 | 任务 | 优先级 | 里程碑 | 状态 |
| --- | --- | --- | --- | --- |
| [#0001](issues/0001-verify-nic-ports.md) | 验证板载网口（end0/end1）驱动与链路能力 | P1 | M1 | 已完成 |
| [#0002](issues/0002-network-topology.md) | 确定软路由网络拓扑与地址规划 | P1 | M1 | 已完成 |
| [#0003](issues/0003-enable-forwarding-nftables.md) | 开启 IPv4 转发并配置 nftables NAT | P1 | M1 | 已完成 |
| [#0004](issues/0004-dnsmasq-dhcp-dns.md) | 部署 dnsmasq 提供 DHCP 与 DNS | P1 | M1 | 已完成 |
| [#0008](issues/0008-throughput-benchmark.md) | 转发吞吐与性能基线测试 | P1 | M1 | 已完成 |
| [#0005](issues/0005-wan-access.md) | 配置 WAN 接入（DHCP/PPPoE） | P1 | M2 | 已完成 |
| [#0007](issues/0007-wifi-ap.md) | 评估并设计板载无线网卡（RTL8723DS）的 AP 模式 | P2 | M2 | 已完成 |
| [#0009](issues/0009-wireguard.md) | 配置 WireGuard 远程接入 | P2 | M2 | 已关闭（暂缓，待公网入口） |
| [#0006](issues/0006-ssh-hardening.md) | 服务精简与防火墙规则核对（SSH 等由用户自管） | P2 | M3 | 已完成 |
| [#0010](issues/0010-monitoring.md) | 资源与流量监控 | P3 | M3 | 已完成（2018 状态面板） |
| [#0011](issues/0011-backup-config.md) | 配置备份与恢复脚本 | P2 | M3 | 已完成 |
| [#0019](issues/0019-status-dashboard.md) | 部署 2018 端口 LuCI 风格状态面板 | P2 | M3 | 已完成 |
| [#0020](issues/0020-config-management.md) | 2018 面板：LAN/DHCP/端口转发配置 | P2 | M3 | 已完成 |
| [#0021](issues/0021-wifi-config-factory-reset.md) | 2018 面板：WiFi SSID/密码修改与 Factory Reset | P2 | M3 | 已完成 |
| [#0022](issues/0022-delivery-package.md) | 一键交付包：install.sh 与新手安装指南 | P1 | M4 | 已完成 |
| [#0013](issues/0013-github-publish.md) | 发布项目到 GitHub（仓库、看板、CI） | P1 | M4 | 已完成 |
| [#0014](issues/0014-transparent-proxy-research.md) | 评估 Passwall 类透明代理方案（订阅 + 透明代理 + 分流） | P2 | M5 | 已完成（采用 v2rayA） |
| [#0015](issues/0015-deploy-v2raya.md) | 部署 v2rayA 与订阅管理 | P2 | M5 | 已完成 |
| [#0016](issues/0016-transparent-proxy-dns.md) | 配置透明代理与 DNS 分流（TUN/TPROXY） | P2 | M5 | 已完成（海外已通） |
| [#0018](issues/0018-reboot-persistence-check.md) | 整机重启后服务自恢复验证 | P2 | M1 | 已完成 |
| [#0017](issues/0017-proxy-benchmark.md) | 透明代理性能与稳定性基线 | P3 | M5 | 已完成（长稳提前结束：31min 部分结果） |
| [#0012](issues/0012-npu-evaluation.md) | 评估 VHA NPU 在软路由上的可用性 | P3 | 待定 | 已关闭（不做） |

## 目录结构

```
.
├── README.md                 # 项目总览（本文件）
├── ROADMAP.md                # 里程碑、范围、WBS、风险
├── CHANGELOG.md              # 变更记录
├── docs/                     # 技术文档与调研记录
│   ├── hardware-survey.md    # 硬件/系统/网络摸底
│   ├── npu-vha.md            # NPU(VHA) 设备节点排查
│   └── project-management.md # 项目管理规范与 GitHub 同步步骤
├── pm/                       # 项目管理元数据（可被脚本同步到 GitHub）
│   ├── labels.json           # 标签定义
│   └── milestones.json       # 里程碑定义
├── issues/                   # 任务/Issue 草案（唯一事实来源）
├── scripts/
│   └── github_sync.py        # 把 pm/ 与 issues/ 同步到 GitHub 的脚本
└── .github/                  # Issue/PR 模板与 CI 校验
```

## 项目管理

采用 **GitHub 原生项目管理**（Issues + Milestones + Projects 看板），并由仓库内文件驱动：

- 新增/修改任务：编辑 `issues/` 下的 Markdown，**不要直接只在网页上改**，避免下一次同步被覆盖。
- 校验：`python3 scripts/github_sync.py --dry-run`（CI 也会执行）。
- 同步到 GitHub：见 [docs/project-management.md](docs/project-management.md)。
- 约定：分支 `issue/<编号>-<slug>`，提交遵循 `feat/fix/docs/chore` 前缀，PR 关联对应 Issue。

## 快速开始（维护者）

```bash
python3 scripts/github_sync.py --dry-run          # 本地校验任务数据
git switch -c issue/0003-enable-forwarding        # 开工
```

> AI生成
