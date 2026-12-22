# 给新手的安装与复用指南

> 面向「拿到一块 Lichee Pi 4A（TH1520，Debian 13 revyos）想复刻一台同款软路由」的同学。
> 项目仓库：`github.com/purplepalmdash/lichee-pi4a-router`（当前 public）
> 验证状态：**2026-12-22 用户在新刷的板子上按本文流程 + `install.sh` 完成一键安装并验证成功。**

## 0. 交付包里有什么

```
lichee-pi4a-router/
├── install.sh                     # 一键安装脚本（推荐入口）
├── vendor/
│   └── hostapd_2.10-24+deb13u1_riscv64.deb   # 离线 hostapd 包（约 870KB）
├── configs/                       # 脱敏配置模板
│   ├── nftables.conf              # 基础防火墙/NAT，含端口转发 include 与 dnat 放行
│   ├── nftables.d/port-forwards.nft
│   ├── dnsmasq-lan.conf            # 由 install.sh 按参数生成
│   ├── hostapd-lan.conf.example
│   ├── systemd/{dnsmasq-lan,hostapd-lan,luci-lite}.service
│   ├── v2raya.service.d/override.conf
│   ├── NetworkManager/99-unmanaged-wlan0.conf
│   ├── luci-lite-defaults.example.json
│   └── sysctl.d/99-lichee-router.conf
├── dashboard/luci-lite/           # 2018 状态/配置面板（server.py + index.html + config.html）
├── scripts/                       # 备份/恢复、GitHub 同步、release 打包脚本
├── docs/                          # 全部文档（architecture / config-management / benchmark / …）
└── README.md / ROADMAP.md / CHANGELOG.md
```

## 1. 准备

**硬件**：Sipeed Lichee Pi 4A（TH1520，4×C910，**16GB 内存版本**），128GB eMMC；至少一张网线接到 `end1`（上联现有路由器），`end0` 接交换机/下联设备，WiFi 天线接好。

**系统**：板子刷 **Debian 13 (trixie) revyos** 官方镜像（内核 6.6.137-th1520），能 SSH + 免密/有 sudo。
> 登录默认用户通常为 `debian`，先确认：`ip -br addr`（`end1` 有地址）、`nft --version`、`python3 --version`。

**网络**：
- 板子 `end1` 能拿到 DHCP（如 192.168.1.80/24，网关 192.168.1.33）；`end1` 所在网络与目标 LAN 网段不能重叠。
- 安装时需要板子访问外网下载 v2rayA（约 31MB）；若板子直连 GitHub 困难，可先在电脑下载后用 `--v2raya-deb` 指定（见下）。

**获取交付包**：
```bash
# 在电脑上（或板子上）
git clone https://github.com/purplepalmdash/lichee-pi4a-router.git
cd lichee-pi4a-router
# 或者下载 Release 的 tar.gz 解压
# 把目录拷到板子（如通过 scp）
scp -r lichee-pi4a-router debian@192.168.1.80:~/
```

## 2. 一键安装

SSH 登录板子，在项目根目录运行（**必须 root**）：

```bash
cd ~/lichee-pi4a-router
sudo bash install.sh
```

默认行为：
- LAN：`10.171.172.1/24`；DHCP：`10.171.172.100–250`，租期 `12h`；DNS 下发 `223.5.5.5`、`180.76.76.76`
- WiFi：SSID `LicheePi-4A`，密码自动生成（或 `--wifi-password` 指定）
- 2018 管理密码自动生成（或 `--admin-password` 指定）
- 精简桌面（停止 lightdm/XFCE、蓝牙等），默认启动目标 `multi-user.target`
- 启用服务：`nftables`、NetworkManager 网桥、`dnsmasq-lan`、`hostapd-lan`、`v2raya`、`luci-lite`
- 最终把 **WiFi 密码、2018 管理密码、地址、后续 v2rayA 步骤** 打印并保存到 `/root/router-install-info.txt`（600）

常用自定义参数：

```bash
sudo bash install.sh \
  --lan-ip 10.171.172.1 --lan-prefix 24 \
  --dhcp-start 10.171.172.100 --dhcp-end 10.171.172.250 --lease-hours 12 \
  --ssid LicheePi-4A --wifi-password '你的8-63位密码' --admin-password '2018管理密码'
```

离线/网络差时：
```bash
sudo bash install.sh --v2raya-deb /path/to/installer_debian_riscv64_2.5.18.deb
# hostapd 默认用仓库 vendor/ 下的 deb；也可 --hostapd-deb 指定
```
> v2rayA deb 官方下载地址：`https://github.com/v2rayA/v2rayA/releases/download/v2.5.18/installer_debian_riscv64_2.5.18.deb`（sha256 `b7f2cea9…562e`）。

安装脚本是**幂等**的（重复执行会重写配置/密码并重启服务）。安装后确认输出无报错，记录 `/root/router-install-info.txt` 中的密码。

## 3. 首次验证（5 分钟）

```bash
# 板子上
ip -br addr show br0            # 应看到 10.171.172.1/24
ip -br link show master br0     # 应包含 end0 与 wlan0
cat /proc/sys/net/ipv4/ip_forward   # 1
nft list tables                 # table ip router / table ip port_forward（+ v2rayA 启动后出现 inet v2raya*）
hostapd_cli -i wlan0 status | grep -E 'state|ssid'   # state=ENABLED ssid[0]=LicheePi-4A
systemctl status dnsmasq-lan hostapd-lan v2raya luci-lite --no-pager | head -40
```
从家庭局域网（`end1` 同网段）的电脑：
- 打开 `http://<板子WAN_IP>:2018/` → 应看到状态页（CPU/内存/温度/网络/客户端/无线）。
- 打开 `http://<板子WAN_IP>:2018/config` → 输入 `admin` + 安装时生成的管理密码。
- 手机/电脑连 WiFi `LicheePi-4A`（安装时得到的密码）→ 应获得 `10.171.172.x` 地址。
- 连上后先试国内站点（应直连），海外需先按下一步配置 v2rayA。

## 4. 配置 v2rayA（必须手工）

安装脚本只负责装好 v2rayA 和透明代理所需的内核/防火墙配合；**订阅、节点、面板管理员需要你手工设置**：

1. 打开 `http://<板子WAN_IP>:2017/`，**第一时间注册管理员**（首个注册者即管理员），登录。
2. 在“订阅”中导入你的订阅链接，建立代理组，节点测速。
3. 首页：
   - 透明代理/系统代理：启用 **大陆白名单模式**
   - 透明代理实现方式：**TPROXY**
   - 允许局域网的连接：开
   - 规则端口分流模式：大陆白名单模式

![v2rayA 仪表板：核心运行、大陆白名单 / TPROXY 透明代理设置](screenshots/v2raya-dashboard.jpg)

   > 图示：核心状态「正在运行（V2rayaCore 2.5.18）」；透明代理/系统代理「启用：大陆白名单模式」，实现方式 **tproxy**；规则端口的分流模式「大陆白名单模式」；「允许局域网的连接」「开启 IP 转发」均打开。右侧节点名称已打码。

4. DNS 设置（三张规则）：
   | 规则 | DNS 服务器 | 出口 | 域名列表 |
   | --- | --- | --- | --- |
   | 1 | `localhost` | direct | `geosite:private` |
   | 2 | `223.5.5.5` | direct | `geosite:cn` |
   | 3 | `tcp://8.8.8.8` | proxy | 留空（默认） |

![v2rayA DNS 设置：三条规则（localhost / 223.5.5.5 / tcp://8.8.8.8 via proxy）](screenshots/v2raya-dns-settings.jpg)

   保存并重启 core（如果界面提示）。
5. 连接 WiFi 的手机访问 `https://www.google.com/generate_204` 应返回 204；国内站点正常。

> 为什么 DNS 默认上游写 `tcp://8.8.8.8`：当前节点走 UDP 经代理查 1.0.0.1 会失败（SERVFAIL），TCP 方式正常；详见 `docs/config-management.md` / `docs/network-plan.md`。

## 5. 常用配置（都可在 `/config` 里改）

| 想改什么 | 在 `/config` 哪里 | 说明 |
| --- | --- | --- |
| LAN IP / 网段 | LAN 接口 | 自动平移 DHCP 范围、nft masquerade、v2rayA 本地网段；可勾选强制客户端重新 DHCP |
| DHCP 起止、租期 | DHCP 服务器 | 租期 1–87600 小时；参考：60天=1440、100天=2400、360天=8640、500天=12000 小时 |
| WiFi SSID / 密码 | WiFi 设置 | 当前默认 WiFi 密码可见；修改后 hostapd 重启约 6 秒，无线客户端需重连 |
| 端口转发 | 端口转发 | 示例：`tcp 10028 → 10.171.172.217:22`（`ssh -p 10028 user@192.168.1.80`）；保留端口禁止映射 |
| 重置全部 | 页面底部 Factory Reset | 恢复 LAN/DHCP/WiFi 默认、清空端口转发；不改 v2rayA 订阅/管理密码/SSH |

管理密码存在板子 `/etc/luci-lite/admin_password`（root 600），可 `sudo nano` 修改；改完无需重启（每次请求读取）。

## 6. 备份、升级与排障

**备份/恢复**（脚本已安装到 `/usr/local/sbin/`）：
```bash
sudo router-backup-config.sh
# 产物：/root/router-backups/router-config-<时间>.tar.gz（含密码/订阅配置，root 600，勿外传）
sudo router-restore-config.sh /root/router-backups/router-config-xxx.tar.gz --root /tmp/drill
sudo router-restore-config.sh <backup> --only etc/dnsmasq-lan.conf
```
**常见问题**：
- **hostapd 启动失败/SSID 没改成功**：rtw88 启动有约 6 秒 COUNTRY_UPDATE；检查 `hostapd_cli -i wlan0 status` 是否 `ENABLED`；`journalctl -u hostapd-lan -n 30`。
- **WiFi 连上但拿不到地址**：确认 `wlan0` 在 `br0`（`ip -br link show master br0`），`dnsmasq-lan` 监听 `br0`：`ss -lunp | grep :67`；如 `nmcli connection up lan-bridge` 后 wlan0 掉出桥，执行 `sudo ip link set wlan0 master br0`。
- **海外网站打不开（国内正常）**：确认 v2rayA core 运行（面板“正在运行”）、实现方式为 TPROXY、状态页能看到代理速率；DNS 规则 3 是否为 `tcp://8.8.8.8` 出口 proxy；`journalctl -u v2raya` 查看错误（注意日志可能含节点信息，不要公开）。
- **v2rayA 下载失败**：在电脑下载 deb 后用 `--v2raya-deb` 重新执行安装；或手动 `sudo dpkg -i installer_debian_riscv64_2.5.18.deb` 后继续脚本。
- **从互联网访问端口转发**：板子 WAN 在上级路由器后；要在上级路由器把外部端口转发到 `192.168.1.80`（本板 WAN IP，DHCP 可能变化，建议在上级路由给板子做静态 DHCP 绑定）。
- **忘记 2018 管理密码**：`sudo cat /etc/luci-lite/admin_password`；忘记 v2rayA 面板密码可查项目面板重置流程或重装 v2rayA。
- **想恢复桌面**：`sudo ln -sf /usr/lib/systemd/system/graphical.target /etc/systemd/system/default.target` 并恢复 `display-manager.service` 链接（详见 `docs/service-trim-and-firewall-audit.md`）。

## 7. 安全提醒

- 这是**家庭/实验网络**定位：2017/2018 面板对 `end1`（家庭局域网）与 `br0` 开放，**不要直接暴露到公网**；如需要外网访问，用 WireGuard/VPN 或反代加认证。
- 安装脚本会把生成的 WiFi/管理密码写到 `/root/router-install-info.txt`（600）；备份/默认配置文件同样含敏感信息，**不要提交到 Git 或发给别人**。
- 仓库当前为 public；如果你不想公开内网拓扑、IP、截图，请把 GitHub 仓库改为 private 或 fork 后私有化。
- 默认使用项目自带 hostapd/v2rayA 版本（riscv64）；软件升级请谨慎，升级前先 `router-backup-config.sh`。

## 8. 已知边界

- 有线 L2 约 940 Mbps；NAT 单流约 540–555 Mbps；TPROXY 代理单流约 36 Mbps（C910 无硬件加密，CPU 约 1 核）——详见 `docs/benchmark.md`。
- WiFi 为 RTL8723DS 2.4GHz 802.11n 1T1R，仅适合低速终端/访客。
- 端口转发只做一层 DNAT（无 UPnP/自动映射）；从互联网访问依赖上级路由器。
- 不包含 WireGuard（`#0009` 待公网入口）与 NPU 推理（`#0012` 不做）。

> AI生成
