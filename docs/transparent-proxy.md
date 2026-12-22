# Passwall 类透明代理可行性评估

> 日期：2026-12-22 · 对应 Issue `#0014` · **结论：可行，推荐 v2rayA（最接近 Passwall 的 Debian 方案）**
> 状态：**用户已确认采用 v2rayA（2026-12-22）**，部署进展见 [v2raya-deploy.md](v2raya-deploy.md)

## 需求

类比 OpenWrt Passwall 的体验：

- 节点**订阅**（URL 导入、定时自动更新）
- 节点测速 / 自动选优
- **规则分流**（国内直连、海外代理、广告拦截等）
- **LAN 透明代理**：客户端零配置，TCP/UDP 都走代理
- DNS 防污染，不泄漏
- 出故障可一键回退直连

## 结论

Passwall 本身是 OpenWrt 的 LuCI + opkg 组件，**不能直接装在 Debian 上**。但在 Debian + RISC-V 上可以用 v2rayA 达到同类效果：

- **v2rayA 2.5.18**（官方有 `installer_debian_riscv64_2.5.18.deb`，包内自带同版本 core 与 geoip/geosite 数据）
  - Web 面板 `:2017`，订阅导入与定时更新，节点分组/最低延迟选择
  - 订阅协议覆盖 VMess、VLESS、Shadowsocks、Trojan、Hysteria2、TUIC、Juicity、AnyTLS、WireGuard、SOCKS/HTTP(S)
  - RoutingA 规则分流
  - Linux 透明代理三种模式：`redirect` / `tproxy` / `tun`
- **备选**：sing-box 1.14.10（riscv64 deb 可用，协议最全、TUN 性能好，但没有内置订阅管理与面板，需要把订阅链接转换成 JSON 配置）；mihomo 1.19.35（riscv64 可用，支持 Clash 订阅 `proxy-providers`，需外挂 Dashboard）。
- **不推荐**：在 LXC 里跑 OpenWrt 再装原版 Passwall —— 多一层系统与网络命名空间，维护成本高。

## 候选方案对比

| 方案 | riscv64 构建 | 订阅能力 | 透明代理 | 结论 |
| --- | --- | --- | --- | --- |
| **v2rayA 2.5.18** | `installer_debian_riscv64_2.5.18.deb`（含 core） | 导入订阅链接，可设自动更新间隔，多协议 | redirect / tproxy / tun | **推荐**，最接近 Passwall |
| sing-box 1.14.10 | `sing-box_1.14.10_linux_riscv64.deb` 等 | 无原生订阅/面板，需转换 | TUN / 重定向，性能好 | 备选/进阶 |
| mihomo 1.19.35 | `mihomo-linux-riscv64-v1.19.35.deb` 等 | Clash 格式订阅 `proxy-providers` | TUN auto-route | 订阅为 Clash 格式时的备选 |
| Xray-core 26.11.9 | `Xray-linux-riscv64.zip` | 仅核心 | 需自建 | 组件 |
| OpenWrt Passwall（LXC） | — | 原生 | 原生 | 不推荐（维护复杂） |

## 本机条件核对（2026-12-22）

- 内核：`CONFIG_TUN=m`、`CONFIG_NFT_TPROXY=m`、`CONFIG_NETFILTER_XT_TARGET_TPROXY=m`、`CONFIG_IP_NF_TARGET_REDIRECT=m`、`CONFIG_NFT_NAT=m`、`CONFIG_NFT_FIB=m`、`CONFIG_NFT_CT=m`、`CONFIG_BRIDGE=m`
- `/dev/net/tun` 存在（字符设备 10:200）
- 已装：iptables 1.8.10-4、iproute2 6.1.0-3、nftables 1.1.1-1、dnsmasq-base 2.90-4
- CPU 4×C910 @1.85GHz（无向量加密扩展），内存 16GB，根分区空闲 103G
- 板子可访问 baidu、api.github.com、清华镜像；`github.com` 直连偶尔超时，下载走 releases API 或镜像即可

## 需要一并考虑的设计点

1. **与现有 NAT/nftables 共存**：v2rayA 的 `tun`/`tproxy` 会自建劫持规则，需要和 `#0003` 的通用 NAT 规则分工；保持“停掉 v2rayA 即恢复直连”。
2. **DNS 分流**：原计划 LAN 下发 DNS `223.5.5.5`/`180.76.76.76`。开透明代理后若海外域名仍走国内 DNS 会被污染。需要将 LAN DNS 指向板子 dnsmasq，再按规则分流（国内域走 223.5.5.5，代理域走远程 DNS 或 fake-ip），在 `#0016` 中同步修订 `docs/network-plan.md`。
3. **安全**：面板 `:2017` 只监听 LAN（`10.171.172.1`）或本机；首次启动立即注册管理员账号，绝不把面板暴露到 WAN 侧。
4. **凭据**：订阅 URL、节点信息、面板密码只保存在板子本地（chmod 600），不入 Git 仓库。
5. **性能预期**：C910 无硬件加密加速，TLS 走纯软件路径；代理后吞吐上限需 `#0017` 实测。日常网页/4K 视频应可，千兆满速不保证。

## 后续任务

- `#0015` 部署 v2rayA 与订阅管理
- `#0016` 配置透明代理与 DNS 分流
- `#0017` 透明代理性能与稳定性基线

> AI生成
