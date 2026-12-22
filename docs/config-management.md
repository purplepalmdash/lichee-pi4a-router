# 2018 面板：LAN / DHCP / 端口转发配置

> 日期：2026-12-22 · 对应 `#0020` · 页面：`http://192.168.1.80:2018/config`（或状态页顶栏“网络设置”）

## 鉴权

- 只读状态页 `/` 与 `/api/status` 不需要密码。
- 配置页 `/config` 与 `/api/config`、`POST /api/lan`、`POST /api/dhcp`、`POST /api/portforwards` 需要 HTTP Basic 认证：用户名 `admin`，密码保存在板子 `/etc/luci-lite/admin_password`（root、600）。`[无密码/密码错误 401]`。
- 前端解锁后密码仅放 `sessionStorage`，退出即清空；每次请求带 `Authorization: Basic ...`。

## 1. 修改 LAN IPv4 地址 / 子网（/config → LAN 接口）

- 表单：`IPv4 地址`、`IPv4 子网掩码`（支持 `255.255.255.0` 或 `24`）。页面同时展示当前 MAC、IPv4/prefix、网络/广播、WAN 网关。
- 校验：地址合法且非网络/广播地址；前缀 8–30；新 LAN 子网不能与 WAN 子网（192.168.1.0/24）重叠。
- 应用流程（后端 `apply_lan_config`）：
  1. `nmcli connection modify lan-bridge ipv4.addresses <new>/<prefix>` + `nmcli connection up lan-bridge`；
  2. **把 wlan0 重新加回 br0**（`ip link set wlan0 master br0`；NM 未管理 wlan0，`up lan-bridge` 会把它移出桥，已修复）；
  3. 平移 DHCP 范围：旧起始/结束在新子网内则保留，否则按相对网络地址的主机偏移平移；若与网关冲突则回退到网关另一侧的可用范围；`dhcp-option=option:router` 改为新网关；
  4. `/etc/nftables.conf` 的 masquerade 源网段改为新 LAN 网段（先 `nft -c -f` 校验再加载）；
  5. 重启 `dnsmasq-lan` 与 `v2raya`（更新 v2rayA 的 local_ips 集合）。
- 失败回滚：NM 应用失败时自动恢复旧地址并重新 `up`；前端显示警告（旧 LAN 地址面板访问失效、客户端需重新获取地址、端口转发目标不在新子网时提示更新）。
- 已实测：`10.171.172.1/24` → `10.171.172.252/24` → 回 `.1`；以及整段切到 `10.171.173.1/24` → 回 `10.171.172.1/24`；期间 br0 地址、DHCP 范围（.173.100–.250）、router 选项、masquerade（10.171.173.0/24）、dnsmasq 监听、v2rayA core、hostapd 与 wlan0 桥接均正确，切回后 lenovo 客户端 204/200 正常。

### 强制客户端重新获取 DHCP（`force_clients`）

LAN 表单新增勾选项「强制已连接客户端重新获取 DHCP 地址」（默认勾选；API 字段 `force_clients`，默认 `true`）。应用 LAN 时：

- **跨网段**（新旧 network 不同）：先清空 `/var/lib/misc/dnsmasq.leases`，再重启 `dnsmasq-lan`，旧租约作废；
- **WiFi 终端**：枚举 `hostapd_cli all_sta`，逐个 `hostapd_cli -i wlan0 deauthenticate <mac>` → 终端掉线重连，重连后自动 DHCP DISCOVER，拿到新地址；
- **有线终端**：`ip link set dev end0 down` → 1 秒 → `up`，让下游有线设备感知链路变化并重新 DHCP；之后确认 `wlan0` 仍在 br0；
- 同网段只改网关 IP 时不清空租约（保留原 IP 租约），客户端续租后会拿到新的 router/网关选项；
- 接口响应 warnings 会给出重认证数量/有线口重置提示。

**实测（2026-12-22）**：`10.171.172.1 → .252 → .1`，`force_clients=true`：响应约 3.5s；`dnsmasq` 日志出现 lenovo 的 `DHCPDISCOVER → DHCPOFFER → DHCPREQUEST → DHCPACK 10.171.172.217`；end0 重新 UP 且在 br0 内，lenovo 保持 `.217` 并恢复 ping/204；端口转发 10022 与 google 204 正常。WiFi 当时没有关联终端，`deauthenticate` 未被实机触发（命令已确认存在于 hostapd_cli）。

## 2. 修改 DHCP 起始/结束地址与租期（/config → DHCP 服务器）

- 表单：`起始地址`、`结束地址`、`租期（小时，1–87600 整数）`。页面下方给出参考换算：60 天 = 1440 小时、100 天 = 2400 小时、360 天 = 8640 小时、500 天 = 12000 小时。
- 校验：起始/结束在 LAN 子网内、非网关/网络地址/广播地址、起始 ≤ 结束；租期整数小时。
- 后端 `apply_dhcp_config`：改写 `/etc/dnsmasq-lan.conf` 的 `dhcp-range=<start>,<end>,<netmask>,<H>h`，重启 `dnsmasq-lan`；无变化则跳过重启。
- 已实测：`12h → 13h → 12h` 正常写入并重启 dnsmasq；非法（起始=网关）返回 400 中文错误。

## 3. 端口转发（/config → 端口转发）

- 页面仿 OpenWrt Port Forwards：规则表（名称、协议、WAN 端口、转发到 LAN IP:端口、启用勾选、编辑/删除），`添加规则` 打开内联编辑器，`保存并应用` 整体提交；支持 TCP/UDP/TCP+UDP、启用/禁用。
- 持久化：
  - 规则数据：`/etc/luci-lite/port-forwards.json`
  - nft 规则文件：`/etc/nftables.d/port-forwards.nft`（表 `ip port_forward`，prerouting DNAT），由 `/etc/nftables.conf` 的 `include "/etc/nftables.d/port-forwards.nft"` 加载；
  - base `table ip router` 的 forward 链新增 `ct status dnat accept`（已通过 nft 语法校验并加载）。
- 规则生成示例：`iifname "end1" tcp dport 10022 dnat ip to 10.171.172.217:22 comment "lenovo-ssh"`。
- 校验：名称 `[A-Za-z0-9 _.-]{1,32}`；端口 1–65535；LAN IP 在 LAN 子网内且非网关；**禁用映射 WAN 保留端口** `22, 53, 67, 68, 2017, 2018, 52345, 52353, 20170-20172`；启用的规则不能端口冲突；每次保存前 `nft -c -f` 预检，失败不改动线上。
- 已添加并实测的示例规则：`lenovo-ssh`：`tcp 10022 → 10.171.172.217:22`（板子 LAN 侧的 benchmark 机 Lenovo）。
  - 从家庭局域网主机执行 `ssh -p 10022 test@192.168.1.80` → 返回 `lenovo` 主机名（OpenSSH banner `SSH-2.0-OpenSSH_10.4`），确认 DNAT + forward + 回程正常。
  - 说明：板子 WAN 位于上级路由器后面，从**互联网**访问还需在上级路由器把该端口转发到 192.168.1.80。
- 若 LAN 子网/地址修改，后端会提示哪些规则目标不在新子网。

## 4. WiFi SSID / 密码（/config → WiFi 设置）

- 页面顶部展示当前 `SSID`、**当前 WiFi 密码（明文可见，仅已解锁管理员可见）** 与加密方式；下方表单可修改 SSID 和密码。
- 读写 `/etc/hostapd/lan.conf`（mode 600）：替换 `ssid=` / `wpa_passphrase=` 行，必要时补 `utf8_ssid=1`；校验 SSID `1–32` UTF-8 字节且不含控制字符、密码 `8–63` 个可打印 ASCII 字符。
- 应用：`service hostapd-lan restart` 后轮询 `hostapd_cli -i wlan0 status` 最多 15 秒，确认 `state=ENABLED` 且 `ssid[0]` 与目标一致（rtw88 的 COUNTRY_UPDATE 启动约需 6 秒）；失败自动回滚旧配置并重启；成功后确保 `wlan0` 仍在 `br0`。
- 默认 WiFi 配置保存在板子 `/etc/luci-lite/defaults.json`（root 600，含默认 WiFi 密码，**不入库**；仓库提供模板 `configs/luci-lite-defaults.example.json`）。
- 实测：SSID 改为 `LicheePi-4A-Test`、密码改为临时测试值 → 约 5.9s 返回成功，`hostapd_cli status` → `state=ENABLED`、`ssid[0]=LicheePi-4A-Test`、`wlan0` 仍在 `br0`；随后 Factory Reset 恢复 `LicheePi-4A` 与原默认密码。

## 5. Factory Reset（/config 页面底部）

- 按钮 **Factory Reset（恢复出厂设置）**；点击后二次确认，前端调用 `POST /api/factory-reset`（body `{confirm:"RESET"}`，仍需管理密码）。
- 默认值来自板子 `/etc/luci-lite/defaults.json`，重置内容：
  - **LAN** → `10.171.172.1/24`（当前不同时调用 `apply_lan_config`，含 nmcli 应用、wlan0 回桥、DHCP 平移、masquerade、v2rayA 重启）；
  - **DHCP** → `10.171.172.100 – 10.171.172.250`，租期 `12h`；
  - **WiFi** → 默认 SSID / 密码（重启 hostapd）；
  - **端口转发** → 清空全部规则（`port-forwards.json` 与 `table ip port_forward`）。
- **不修改**：v2rayA 订阅/节点配置、管理密码、SSH、系统与软件包、v2rayA 透明代理设置。
- 若 LAN 或 DHCP 有变化，会强制客户端重新获取 DHCP（清租约/踢 WiFi/重置 end0）。
- 实测：先把 DHCP 改为 `24h`、WiFi 改为测试值并保留 1 条端口转发 → Factory Reset 耗时约 6.1s，结果为 DHCP `12h`、WiFi 默认、端口转发 0 条、`hostapd` ENABLED、`wlan0` 仍在 `br0`；测试后已恢复原端口转发规则。

## 文件与代码

| 文件 | 作用 |
| --- | --- |
| `dashboard/luci-lite/server.py` | 状态页 + 配置 API + 鉴权 + 配置管理逻辑（`apply_lan_config` / `apply_dhcp_config` / `apply_pf_rules`） |
| `dashboard/luci-lite/config.html` | 网络设置页面（LAN / DHCP / 端口转发三标签） |
| `/etc/luci-lite/admin_password` | 管理密码（root 600，不入库） |
| `/etc/luci-lite/port-forwards.json` | 端口转发规则数据 |
| `/etc/luci-lite/port-forwards.json` + `/etc/nftables.d/port-forwards.nft` | 同上 + 生成的 nft 规则 |
| `configs/nftables.conf`、`configs/nftables.d/port-forwards.nft` | 仓库内模板 |

## 验收与安全

- [x] LAN 地址/子网可改并生效，切回正常
- [x] DHCP 起始/结束/租期可改并生效
- [x] 端口转发可增删改、启用/禁用，示例 SSH 10022 实测通过
- [x] 配置接口需管理密码；保留端口禁止映射；nft 预检防止线上破坏
- [x] 文档更新（本文件、`docs/dashboard.md`、备份脚本纳入 `/etc/luci-lite` 与 `/etc/nftables.d`）
- 注意：配置页只通过 nftables 白名单对家庭局域网 `end1`/`br0` 的 tcp/2018 开放；管理密码文件为 `600 root`，不要提交到 Git。

> AI生成
