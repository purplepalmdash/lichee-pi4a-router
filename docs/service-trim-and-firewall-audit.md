# 服务精简与防火墙规则核对

> 日期：2026-12-22 · 对应 `#0006`
> 说明：按用户要求，SSH 登录方式、免密 sudo 等“安全加固”由用户自行处理；本记录只覆盖**服务精简**与**防火墙规则核对**。

## 1. 服务精简

### 操作

- 将默认启动目标切到 `multi-user.target`（`/etc/systemd/system/default.target -> /usr/lib/systemd/system/multi-user.target`），移除 `/etc/systemd/system/display-manager.service -> lightdm.service`，停止 `lightdm`。
- 停止并取消开机自启：
  - `rtkit-daemon`、`udisks2`、`upower`（桌面支撑服务）
  - `blueman-mechanism`、`auto-hciattach`（蓝牙，不使用）
  - `wpa_supplicant.service`（wlan0 由 hostapd 做 AP，且 NM 已设 unmanaged）
  - `systemd-networkd.service` / `.socket` / `-wait-online`（网络全部由 NetworkManager 管理，`/etc/systemd/network` 为空）
  - `NetworkManager-wait-online.service`
  - 清理 `multi-user.target.wants/hostapd.service`（该系统单元被 mask 为 /dev/null，本系统用 `hostapd-lan.service`）
- 精简前的 systemd 链接已备份到：`/root/router-backup/systemd-links-before-trim-1449.tar.gz`（实际文件名以板子为准）。
- 精简前已经停止 / 退出的进程：`lightdm`、`Xorg`、`xfce4-*`、`blueman-applet`、`gvfs-udisks2-vo`、`udisksd`、`upowerd`、`rtkit-daemon`、`wpa_supplicant`。

### 当前保留的开机服务（multi-user.target.wants）

`NetworkManager`、`cron`、`dnsmasq-lan`、`e2scrub_reap`、`hostapd-lan`、`networking`、`pvrsrvkm`、`remote-fs.target`、`ssh`、`v2raya`；`nftables` 在 `sysinit.target.wants`；`systemd-timesyncd` 在 `sysinit.target.wants`。

- `pvrsrvkm`（GPU 内核线程/驱动服务）保留：不影响路由，占用很小；以后若要恢复图形桌面可直接启用。
- `cron` 保留：后续定时备份/监控可能使用。
- 内存/进程：精简后 `free -m` 约 used **581 MB** / available **15.2 GB**，进程数约 163；空闲温度 ~52°C。

### 回退到桌面（可选）

```bash
sudo ln -sf /usr/lib/systemd/system/graphical.target /etc/systemd/system/default.target
sudo ln -sf /lib/systemd/system/lightdm.service /etc/systemd/system/display-manager.service
# 重新启用 udisks2/upower 等按需
```

## 2. 防火墙规则核对（`table ip router`）

当前完整规则见 `configs/nftables.conf`；核对后每条规则与用途：

| 链 | 规则 | 用途 |
| --- | --- | --- |
| input | `iif "lo" accept` | 本机回环（dnsmasq 127.0.0.1:53、v2rayA 本地端口） |
| input | `ct state established,related accept` | 已建立/相关连接回包 |
| input | `iifname "end1" udp sport 67 udp dport 68 accept` | 板子作为 DHCP 客户端向上游续租（仅 end1） |
| input | `iifname "end1" tcp dport 22 accept` / `iifname "br0" tcp dport 22 accept` | SSH 管理（上游与 LAN 两侧；用户自行收紧） |
| input | `iifname "end1" tcp dport 2017 accept` / `iifname "br0" tcp dport 2017 accept` | v2rayA 面板（用户决定不做 LAN-only，家庭局域网内放行） |
| input | `iifname "end1" tcp dport 2018 accept` / `iifname "br0" tcp dport 2018 accept` | 状态面板（只读，`#0019`；家庭局域网内放行） |
| input | `iifname "br0" udp dport 67 accept` | LAN 客户端 DHCP |
| input | `iifname "br0" tcp/udp dport 53 accept` | LAN 客户端直连板子 dnsmasq（实际 DNS 53 多被 v2rayA redirect 到 52353） |
| input | `iifname "br0" tcp dport 52353 accept`、`udp dport 52353 accept` | v2rayA DNS（TPROXY 模式下 DNS 仍被 redirect 到 52353） |
| input | `iifname "br0" meta mark & 0x000000c0 == 0x00000040 accept` | TPROXY（v2rayA 标记 0x40）保留原端口，必须按 mark 放行；`0x80` 的 DNS 标记也满足该条件 |
| input | `iifname "end1" icmp type echo-request accept` / `br0` 同 | 排障用 ICMP echo |
| forward | `ct state established,related accept` | 回程流量 |
| forward | `ct status dnat accept` | 端口转发（DNAT）后的流量放行（`#0020`） |
| forward | `iifname "br0" oifname "end1" accept` | LAN → WAN 转发（其余默认 drop） |
| 独立表 | `table ip port_forward` 的 prerouting DNAT（`/etc/nftables.d/port-forwards.nft`） | 仅 `iifname end1` 的端口转发规则（`#0020`） |
| postrouting | `oifname "end1" ip saddr 10.171.172.0/24 masquerade` | LAN 出 WAN 做源地址伪装 |

本次核对做的两处收紧：

1. DHCP 客户端回包规则加上 `iifname "end1"`（原规则对任意接口生效）。
2. 去掉 redirect 遗留的 `br0 → tcp 52345` 放行（TPROXY 通过 mark 规则匹配；DNS 仍用 52353 故保留）。`configs/nftables.conf` 与 `/etc/nftables.conf` 已同步并热加载。

### 监听端口 vs 防火墙开放面

- `sshd`：`*:22`（仅 end1/br0 可达）
- `v2raya` 面板：`*:2017`（仅 end1/br0 可达）
- `luci-lite` 状态面板：`*:2018`（仅 end1/br0 可达，只读）
- `dnsmasq`：`10.171.172.1:53`、`127.0.0.1:53`、`0.0.0.0%br0:67`
- `v2raya_core`：`*:52345/52353/20170/20171/20172` 与 `127.2.0.17:53`、`127.0.0.1:35729`
  - 外部仅能通过：LAN 侧 52353（DNS redirect）、LAN 侧 mark 0x40（TPROXY 流量）；`20170-20172` 从外部被 input 默认 drop；`52345` 无直接放行（仅靠 mark）。
- 结论：除上述白名单外，input/forward 默认 drop；符合当前拓扑与使用方式。

### 变更后验证

- 真实 LAN 客户端（基准机 `10.171.172.217`）：`https://www.google.com/generate_204` → **204**（约 1.3s），`https://www.baidu.com/` → **200**（约 47ms）。
- 规则语法检查：`nft -c -f /etc/nftables.conf` 通过；重启加载由 `sysinit.target.wants/nftables.service` 保证。

> AI生成
