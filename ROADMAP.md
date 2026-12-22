# 路线图与范围

> 状态：`M0` 已完成，`M1` 进行中 · 最后更新：2026-12-22

## 范围

### 做

- 双网口软路由基础能力：LAN/WAN 划分、IPv4 转发、NAT、DHCP、DNS。
- 可选的远程接入、无线 AP、监控、备份与安全加固。
- 所有配置进 Git，有部署/回滚步骤和验收记录。

### 暂时不做

- 高可用（双机热备）、复杂多 WAN 策略路由。
- 容器/虚拟机平台化（Docker、LXC 等）。
- 以 NPU 为核心的功能（仅在 `#0012` 中评估）。

## 里程碑

### M0 硬件与基线摸底 — 已完成

- [x] 硬件规格、外设、系统、软件清单、网络现状摸底
- [x] NPU（VHA）设备节点缺失原因排查
- [x] 输出 `docs/hardware-survey.md`、`docs/npu-vha.md`

### M1 软路由基础平台 — 进行中

目标：让板子作为 LAN 网关跑起来，内网设备能通过它上网。

- [x] `#0001` 验证板载网口（end0/end1）驱动与链路能力 → [docs/nic-verification.md](docs/nic-verification.md)
- [x] `#0002` 确定软路由网络拓扑与地址规划 → [docs/network-plan.md](docs/network-plan.md)
- [x] `#0003` 开启 IPv4 转发并配置 nftables NAT（veth 模拟客户端验证通过，真实 end0 待复测）
- [x] `#0004` 部署 dnsmasq 提供 DHCP 与 DNS（veth 模拟客户端验证通过，真实 end0 待复测）
- [x] `#0008` 转发吞吐与性能基线测试 → [docs/benchmark.md](docs/benchmark.md)

**退出标准**：LAN 侧设备经板子可稳定访问外网；重启后配置自动恢复；有吞吐数据支撑。

### M2 外网接入与远程访问 — 待开始

- [x] `#0005` 配置 WAN 接入（DHCP，重启自动恢复）
- [x] `#0007` 评估并设计板载无线网卡（RTL8723DS）的 AP 模式 → 已实施，WiFi 与 LAN（end0 接树莓派）均验证通过
- [x] `#0009` 配置 WireGuard 远程接入 → 已关闭（暂缓：待上级路由端口映射/公网 IP 或中继方案）

**退出标准**：外网侧接入方式可持续在线；远程接入可用；无线 AP 有明确结论（可用/不可用及原因）。

### M3 安全加固与可观测 — 已完成（SSH 等安全加固由用户自管）

- [x] `#0006` 服务精简与防火墙规则核对（安全加固部分由用户自行处理） → [docs/service-trim-and-firewall-audit.md](docs/service-trim-and-firewall-audit.md)
- [x] `#0010` 资源与流量监控 → 2018 状态面板（[docs/dashboard.md](docs/dashboard.md)）
- [x] `#0011` 配置备份与恢复脚本 → [docs/backup-restore.md](docs/backup-restore.md)
- [x] `#0019` 部署 2018 端口 LuCI 风格状态面板 → [docs/dashboard.md](docs/dashboard.md)
- [x] `#0020` 2018 面板：LAN/DHCP/端口转发配置 → [docs/config-management.md](docs/config-management.md)
- [x] `#0021` 2018 面板：WiFi SSID/密码修改与 Factory Reset → [docs/config-management.md](docs/config-management.md)

**退出标准**：默认拒绝的防火墙策略生效；SSH 仅管理口可达；监控能看资源与接口流量；备份可恢复。

### M4 文档归档与发布 — 已完成（Projects 看板可选）

- [x] `#0013` 发布项目到 GitHub（仓库、看板、CI）→ 仓库/CI/Issue 同步完成；Projects 看板为可选手动步骤
- [x] `#0022` 一键交付包：install.sh 与新手安装指南 → [docs/install.md](docs/install.md)

**退出标准**：GitHub 仓库可访问、Issues/看板同步完成、CI 通过、README 可独立交接。

### M5 透明代理与智能分流（Passwall 类）— 评估完成，待确认

目标：实现类似 OpenWrt Passwall 的体验——节点订阅自动更新、规则分流、LAN 透明代理、DNS 防污染。推荐方案 **v2rayA 2.5.18**（riscv64 deb，自带 core/geo 数据），详见 [docs/transparent-proxy.md](docs/transparent-proxy.md)。

- [x] `#0014` 评估 Passwall 类透明代理方案（订阅 + 透明代理 + 分流）→ 采用 v2rayA
- [x] `#0015` 部署 v2rayA 与订阅管理（面板 0.0.0.0:2017 仅家庭局域网放行；订阅/代理组就绪；重启自恢复）
- [x] `#0016` 配置透明代理与 DNS 分流（redirect + 大陆白名单，DNS 默认上游 tcp://8.8.8.8 via proxy；实机确认海外可访问）
- [x] `#0018` 整机重启后服务自恢复验证 → 通过（[docs/reboot-verification.md](docs/reboot-verification.md)）
- [x] `#0017` 透明代理性能与稳定性基线 → 吞吐基线完成；长稳 31 分钟部分结果（按用户要求提前结束，重刷前）记录于 [docs/benchmark.md](docs/benchmark.md)

**退出标准**：LAN 客户端零配置透明代理生效；订阅可自动更新；DNS 无泄漏；有吞吐与稳定性数据；停用服务即恢复直连。

## 待定 / 可选

- [x] `#0012` 评估 VHA NPU 在软路由上的可用性 → 已关闭（不做：软路由无场景、用户态 SDK 缺失）

## 风险与依赖

| 风险 | 影响 | 应对 |
| --- | --- | --- |
| C910 四核 NAT 吞吐有限（可能跑不满千兆） | 性能不达预期 | 先做 `#0008` 吞吐基线；必要时关闭无用服务、优化 nftables 规则 |
| 厂商内核 6.6.137-th1520 驱动行为未知（网口/无线） | 链路或 WiFi 不稳定 | `#0001`/`#0007` 先验证再选型；问题记录到 docs |
| 板子目前是 DHCP 地址且无防火墙 | 改路由器后失联/暴露风险 | 先规划管理地址（`#0002`），配置变更前保留串口/本地回退手段 |
| 无编译工具链 | 无法现场编译测试工具 | 通过 apt 安装 build-essential/iperf3 等，或准备静态二进制 |
| 配置只存在板子上，易丢失 | 故障难恢复 | 所有配置入 Git + `#0011` 备份脚本 |
| eMMC 写寿命有限 | 长期运行风险 | 使用 `noatime`（已启用）、日志与监控外置或控制写频 |
| 透明代理加密吞吐受 C910 性能限制（无硬件加密加速） | 代理后带宽下降 | `#0017` 实测；必要时精简规则、选轻量协议 |

> AI生成
