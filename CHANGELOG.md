# Changelog

本项目变更记录格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)。

## [0.2.5] - 2026-12-22

### Changed

- 按用户要求关闭剩余两个 Issue：`#0009` WireGuard → 暂缓（待上级路由端口映射/公网 IP 或中继），`#0012` VHA NPU → 不做（软路由无场景、用户态 SDK 缺失）。同步 README / ROADMAP 状态。

## [0.2.4] - 2026-12-22

### Changed

- 用户在新刷的板子上按交付包完成一键安装并验证成功。
- `README.md` 顶部与“一键安装 / 交付包”章节强化 `docs/install.md` 入口，明确其中包含全部详细命令与逐步说明；更新当前阶段与验证状态；`docs/install.md` 顶部记录验证通过。

## [0.2.3] - 2026-12-22

### Changed

- 按用户要求提前结束 `#0017` 长稳测试（重刷前，运行约 31.4 分钟/1885s）：代理下载成功率 93%（平均 20.4 Mbps），国内直连 92%（平均 101.5 Mbps），google 204 91/100；板子 CPU 平均 6.4%/峰值 23.7%，cpu-thermal 峰值 53.0°C，可用内存最低 15192 MB，v2raya_core RSS 稳定 95–96 MB。结果记入 `docs/benchmark.md` 并关闭 `#0017`。
- `install.sh` 加固：DERIVED 输出用 shlex 引号（防止含特殊字符的密码 eval 出错）；v2rayA 下载失败时自动改用 GitHub API asset 地址重试（fallback），并支持优先使用 `vendor/v2raya_2.5.18_riscv64.deb`。

## [0.2.2] - 2026-12-22

### Changed

- 更新 `docs/screenshots/v2raya-dashboard.jpg` 为当前 TPROXY 模式的 v2rayA 仪表板截图；同步更新 `docs/install.md` 图注（节点名称已打码）。

## [0.2.1] - 2026-12-22

### Changed

- 将仓库根目录的两张 v2rayA 配置截图改名并移动到 `docs/screenshots/`：`v2raya-dashboard.jpg`（面板透明代理/大陆白名单设置，截图为早期 redirect 模式，文档注明现用 TPROXY）与 `v2raya-dns-settings.jpg`（三条 DNS 规则）。
- `docs/install.md` 的「4. 配置 v2rayA（必须手工）」章节引用这两张截图并补充说明。

## [0.2.0] - 2026-12-22

### Added

- 面向新用户的**一键交付包**（`#0022`）：仓库根 `install.sh`（依赖安装 / 配置生成 / NetworkManager 网桥 / 精简桌面 / 服务启用 / 信息输出；参数校验与密码/WiFi 默认值自动生成；hostapd 用内置 vendor deb + sha256；v2rayA 官方 deb 下载/离线指定 + sha256）。
- `vendor/hostapd_2.10-24+deb13u1_riscv64.deb`；`scripts/build-release.sh` 生成 `dist/lichee-pi4a-router-v0.2.0.tar.gz` + sha256；`.gitignore` 忽略 `dist/`。
- 新增 `docs/install.md`：准备、安装、首次验证、v2rayA 手工配置（订阅/TPROXY/DNS）、`/config` 常用项、备份/排障/安全提醒/已知边界。
- README 增加“一键安装 / 交付包”入口；`#0022` 文档与记录。

## [0.1.26] - 2026-12-22

### Added

- 文档 `docs/dashboard.md` 追加 3 张 2018 状态页截图（系统/内存存储、网络、无线），图片存于 `docs/screenshots/`（无线截图的 BSSID/MAC 已打码）。

## [0.1.25] - 2026-12-22

### Added

- 新增 `docs/architecture.md`：总体架构 Mermaid 图、分层说明（物理拓扑、nftables、服务、2018 采集/配置、流量路径、持久化、端口/文件清单、边界）。
- `#0017` 1 小时长稳测试于 16:29 启动（Lenovo `proxy-soak` + 板子 `/root/soak` 采样），进度记录在 `docs/benchmark.md`。

## [0.1.24] - 2026-12-22

### Changed

- 关闭 `#0013`（GitHub 发布）：仓库、CI（validate 连续 success）、Labels/Milestones/Issues 同步完成；确认无密钥/密码入库；Projects 看板为可选手动步骤；备注仓库当前为 public。

## [0.1.23] - 2026-12-22

### Added

- `/config` 新增 **WiFi 设置** 标签：显示当前 SSID 与默认 WiFi 密码（明文，仅管理员解锁后可见），可修改 SSID/密码；校验后改写 `/etc/hostapd/lan.conf` 并重启 `hostapd-lan`（轮询最长 15s 确认 ENABLED+SSID，失败回滚）。
- `/config` 底部新增 **Factory Reset**：二次确认后一键恢复 LAN 10.171.172.1/24、DHCP .100–.250/12h、WiFi 默认 SSID/密码、清空端口转发（不改 v2rayA 订阅/管理密码/SSH）。
- 默认配置存 `/etc/luci-lite/defaults.json`（root 600，不入库）；仓库新增占位模板 `configs/luci-lite-defaults.example.json`。
- 新增 `#0021` 文档与记录；实测 WiFi 修改（5.9s）、Factory Reset（6.1s）通过并恢复原端口转发规则。

## [0.1.22] - 2026-12-22

### Changed

- DHCP 租期输入框下方增加参考换算：60 天=1440 小时、100 天=2400 小时、360 天=8640 小时、500 天=12000 小时；租期上限从 8760 放宽到 87600 小时（并同步 hint/文档）；实测 12000h 生效并回退 12h，87601 被拒绝。

## [0.1.21] - 2026-12-22

### Added

- 2018 状态页标题右侧新增「网络设置 →」跳转按钮，直接进入 `/config` 配置页。

## [0.1.20] - 2026-12-22

### Added

- LAN 修改支持 `force_clients`（UI 勾选项，默认开）：跨网段清空 dnsmasq 租约并重启；WiFi 终端逐个 `hostapd_cli deauthenticate` 重连；有线口 `end0` down/up 1 秒触发下游重新 DHCP；同网段保留租约仅换新网关选项。
- 实测 `.1 → .252 → .1`（force_clients=true）：lenovo 日志重新 DHCP DISCOVER/OFFER/REQUEST/ACK，恢复 `.217`，end0/wlan0 均在 br0，端口转发与 204 正常；文档与 `#0020` 更新。

## [0.1.19] - 2026-12-22

### Added

- 2018 面板新增 `/config` 配置页（`#0020`）：LAN IPv4/掩码修改、DHCP 起始/结束地址与租期修改、端口转发增删改/启停/保存并应用；HTTP Basic 管理密码保护（`/etc/luci-lite/admin_password`）。
- 端口转发实现：`/etc/luci-lite/port-forwards.json` + `/etc/nftables.d/port-forwards.nft`（`table ip port_forward` DNAT）；base `table ip router` forward 链增加 `ct status dnat accept`，`/etc/nftables.conf` include 端口转发文件；保留端口禁止映射。
- 示例规则 `lenovo-ssh`（tcp 10022 → 10.171.172.217:22），实测 `ssh -p 10022 test@192.168.1.80` 到达 lenovo。
- 新增 `docs/config-management.md`；修复 nmcli 重激活 lan-bridge 后 wlan0 掉出 br0 的问题；备份脚本纳入 `/etc/luci-lite`、`/etc/nftables.d`。

## [0.1.18] - 2026-12-22

### Added

- 新增 2018 端口只读状态面板（`#0019` / 补充 `#0010`）：`dashboard/luci-lite/{server.py,index.html}` + `configs/systemd/luci-lite.service`；LuCI 风格展示系统/CPU/温度/风扇 PWM、内存/存储、网络实时速率、v2rayA 代理与直连速率、DHCP 客户端在线状态、无线终端；nftables 放行 `end1/br0 → tcp 2018`。
- 新增 `docs/dashboard.md`；`#0019` 已部署并启用开机自启；`#0010` 标记完成。

## [0.1.17] - 2026-12-22

### Added

- 服务精简与防火墙规则核对（`#0006`，安全加固部分由用户自管）：停用桌面/蓝牙/upower 等服务并将默认目标切到 multi-user；防火墙收紧 DHCP 回包接口、移除遗留 52345 放行；新增 `docs/service-trim-and-firewall-audit.md`。
- 吞吐基线（`#0008`/`#0017`）：新增 `docs/benchmark.md`；有线 L2 ~940 Mbps，NAT 单流 ~540–555 Mbps，TPROXY 海外代理 ~36–37 Mbps（约 1 核 CPU），温度 49–52°C；WiFi 与 1h 长稳待补。
- 配置备份与恢复（`#0011`）：新增 `scripts/backup-config.sh`、`scripts/restore-config.sh`、`docs/backup-restore.md`；完成一次临时根恢复比对（24/24 一致）与一次模拟配置丢失的真实恢复演练。

## [0.1.16] - 2026-12-22

### Changed

- 用户决定 v2rayA 面板不做 LAN-only：保持 `0.0.0.0:2017`，nftables 仅放行家庭局域网 `end1`/`br0` 的 tcp/2017。
- 更新 `#0015` 目标/验收并将状态置为完成；同步 README、ROADMAP、`configs/nftables.conf`、`configs/v2raya.service.d/override.conf`、`docs/v2raya-deploy.md`。

## [0.1.15] - 2026-12-22

### Changed

- LAN 实接验证：`end0` 接入树莓派后 `lan-port-end0` 自动激活并加入 `br0`，树莓派获得 DHCP `10.171.172.131`（`Raspberry-Pi-4`），ping 约 0.6ms；记录到 `docs/nic-verification.md`。
- 关闭 `#0005`（WAN DHCP 正常、重启自恢复）与 `#0007`（WiFi/LAN 验证通过，吞吐移交 `#0008`/`#0017`）；吞吐项已拆至 #0008/#0017。

## [0.1.14] - 2026-12-22

### Changed

- 第二次整机重启验证（TPROXY 模式）：约 21s 恢复，br0/ip_forward/nftables/TPROXY mark 规则/ip rule table 100/dnsmasq/hostapd/v2rayA+core 全部自动恢复；veth/netns 实测 DNS、HTTPS、UDP 均正常。更新 `docs/reboot-verification.md` 与 `#0018`。

## [0.1.13] - 2026-12-22

### Fixed

- 适配 v2rayA `tproxy` 模式：`configs/nftables.conf` 放行 `br0` 侧 TPROXY 标记（`meta mark & 0xc0 == 0x40`），修复 TPROXY 保留原端口导致 TCP 被 input drop 的问题；veth/netns 验证 TCP/UDP/DNS 正常。

## [0.1.12] - 2026-12-22

### Added

- 重启前加固服务启动：`dnsmasq-lan.service` / `hostapd-lan.service` 增加设备单元排序（br0/wlan0）与 `StartLimitIntervalSec=0`，hostapd 增加 `ExecStartPre ip link set wlan0 up`，v2raya 监听改为 `0.0.0.0:2017`。
- 完成 `#0018` 整机重启验证：13:25:24 重启，约 21s 恢复；br0/ip_forward/nftables/dnsmasq/hostapd/v2rayA+core 全部自动恢复，veth/netns 客户端实测 google 204、baidu 200。新增 `docs/reboot-verification.md`。

## [0.1.11] - 2026-12-22

### Changed

- 用户实机确认 WiFi 客户端可访问海外站点，`#0016` 关闭。
- 新增 `#0018` 整机重启后服务自恢复验证（从 #0016 拆出），归入 M1。
- 更新 README、ROADMAP、`issues/0016`。

## [0.1.10] - 2026-12-22

### Fixed

- 透明代理打通：用户将 v2rayA DNS 默认上游改为 `tcp://8.8.8.8`（出口 proxy）后，海外域名解析恢复。
- veth/netns 模拟 LAN 客户端验证：google 204/200、youtube 200、baidu 200；记录到 `#0016` 与 `docs/network-plan.md`。

## [0.1.9] - 2026-12-22

### Fixed

- `configs/nftables.conf` 放行 LAN 侧到 v2rayA redirect 端口（tcp 52345/52353、udp 52353），修复 input 默认 drop 导致透明代理/DNS 被丢弃的问题并热加载。
- 记录 `#0016` 排查结论：国内站点经 redirect 正常；海外域名 SERVFAIL 因 DNS 模块默认上游 `1.0.0.1` via proxy UDP 异常，需改用 `tcp://8.8.8.8` 或 DoH。

## [0.1.8] - 2026-12-22

### Changed

- 记录 Wi-Fi AP 客户端实测：关联 + DHCP（`10.171.172.220`）正常，国内站点可访问；`#0007` 更新为基本完成（吞吐待测）。
- 排查海外站点不可达：透明代理未启用、`v2raya_core` 未运行；在 `#0016` 记录待办（面板开启 TUN、放行 `br0 → TUN` 转发、DNS 方案）。

## [0.1.7] - 2026-12-22

### Added

- 部署板载 Wi-Fi AP（`#0007`）：安装 hostapd 2.10-24+deb13u1（riscv64），`/etc/hostapd/lan.conf`（WPA2-PSK，桥接 `br0`，SSID `LicheePi-4A`，2.4GHz 信道 6），`hostapd-lan.service` enabled 并运行；NetworkManager 将 `wlan0` 设为 unmanaged。
- AP 状态 `ENABLED`，`wlan0` 已加入 `br0`，`br0` UP（10.171.172.1/24）；`dnsmasq-lan` 继续服务无线客户端 DHCP/DNS。
- 新增模板：`configs/hostapd-lan.conf.example`、`configs/systemd/hostapd-lan.service`、`configs/NetworkManager/99-unmanaged-wlan0.conf`。

## [0.1.6] - 2026-12-22

### Added

- 实施 M1 基础网络：NetworkManager 创建 `lan-bridge`（br0 10.171.172.1/24）+ `lan-port-end0`；`/etc/sysctl.d/99-lichee-router.conf` 开启 ip_forward；`/etc/nftables.conf` 部署 `table ip router`（input 默认 drop、forward br0→end1、masquerade）；部署 `dnsmasq-lan.service` + `/etc/dnsmasq-lan.conf`（DHCP 10.171.172.100–250、DNS 223.5.5.5/180.76.76.76）。
- 新增模板：`configs/nftables.conf`、`configs/dnsmasq-lan.conf`、`configs/systemd/dnsmasq-lan.service`、`configs/sysctl.d/99-lichee-router.conf`。
- veth + netns 模拟 LAN 客户端验证：DHCP 分配、dnsmasq 解析、NAT 直查 223.5.5.5 全部通过；更新 `#0003`、`#0004`、`#0015` 文档与状态。

## [0.1.5] - 2026-12-22

### Added

- 用户确认采用 v2rayA，关闭 `#0014`，进入 `#0015`。
- 部署 v2rayA 2.5.18（`installer_debian_riscv64_2.5.18.deb`，sha256 校验通过）到板子：`/usr/bin/v2raya` + `/usr/bin/v2raya_core`（xray-core 26.10.31）+ geoip/geosite。
- 新增 `docs/v2raya-deploy.md` 部署记录与 `configs/v2raya.service.d/override.conf` 模板（当前临时监听 `192.168.1.80:2017`，LAN 就绪后改 `10.171.172.1:2017`）。

## [0.1.4] - 2026-12-22

### Added

- 新需求：Passwall 类透明代理（节点订阅、规则分流、LAN 透明代理）。
- 新增里程碑 M5「透明代理与智能分流（Passwall 类）」及任务草案 `#0014`–`#0017`。
- 新增 `docs/transparent-proxy.md`：方案对比（v2rayA 推荐 / sing-box、mihomo 备选）、本机内核与依赖条件核对、风险与设计点。

## [0.1.3] - 2026-12-22

### Added

- 完成 `#0002` 网络规划：`docs/network-plan.md`（拓扑：上级路由器 → 板子 end1/WAN → end0/LAN → 交换机；LAN 固定 `10.171.172.0/24`，网关 `.1`，DHCP 池 `.100–.250`，DNS `223.5.5.5` / `180.76.76.76`；含回滚方案）。
- 完成 `#0007` 可行性调研：`docs/wifi-ap.md`（wlan0 为 RTL8723DS，支持 AP 模式，仅 2.4GHz；方案为 hostapd + br0）。

### Fixed

- 更正无线网卡记录：实际为 Realtek RTL8723DS（`rtw_8723ds`, SDIO `024C:D723`），并非 AIC8800；同步更新 README、ROADMAP、hardware-survey 与里程碑描述。

## [0.1.2] - 2026-12-22

### Added

- 完成 `#0001` 网口验证：新增 `docs/nic-verification.md`，确认 `end0`/`end1` 同为 DWMAC1000 + RTL8211F 千兆口；角色规划 `end0` → LAN、`end1` → 上游；更新 README/ROADMAP/摸底文档。

## [0.1.1] - 2026-12-22

### Added

- 项目已发布到 GitHub（`purplepalmdash/lichee-pi4a-router`），同步创建 12 个标签、4 个里程碑、13 个 Issue。

### Fixed

- 更正内存容量记录：板子为 16GB 版本（之前误记为 8GB），同步更新 `README.md` 与 `docs/hardware-survey.md`。

## [0.1.0] - 2026-12-22

### Added

- 初始化项目仓库与目录结构（README、ROADMAP、docs、issues、pm、scripts）。
- 导入 Sipeed Lichee Pi 4A 硬件、系统、软件与网络摸底记录（`docs/hardware-survey.md`）。
- 导入 NPU（VHA）设备节点缺失排查与加载方式记录（`docs/npu-vha.md`）。
- 建立基于 GitHub Issues / Milestones 的项目管理：标签定义、里程碑定义、13 条初始任务草案、Issue/PR 模板。
- 新增 `scripts/github_sync.py`，支持 dry-run 校验与同步到 GitHub；新增 CI 校验工作流。

> AI生成
