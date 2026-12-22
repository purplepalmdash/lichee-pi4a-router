# v2rayA 部署记录（#0015）

> 日期：2026-12-22 · 设备：Lichee Pi 4A（TH1520，Debian 13 revyos，内核 6.6.137-th1520）

## 安装

| 项 | 值 |
| --- | --- |
| 版本 | v2rayA **2.5.18**（`v2raya_core` 基于 xray-core 26.10.31） |
| 包 | `installer_debian_riscv64_2.5.18.deb`（31,761,412 字节） |
| 来源 | https://github.com/v2rayA/v2rayA/releases/tag/v2.5.18 |
| SHA-256 | `b7f2cea94440671c6c85e49739118d3c9c80b90ef57e9b93813007aa7ff9562e`（与 GitHub API asset digest 一致） |
| 安装命令 | `sudo dpkg -i v2raya_2.5.18_riscv64.deb` |

安装后的文件：

```
/usr/bin/v2raya                             2.5.18
/usr/bin/v2raya_core                        2.5.18 (V2RAYA_CORE 2.5.18, based on xray-core 26.10.31)
/usr/share/v2raya/geoip.dat
/usr/share/v2raya/geosite.dat
/usr/lib/systemd/system/v2raya.service
```

## 服务配置

- 默认 unit 里 `ExecStart=/usr/bin/v2raya --log-disable-timestamp`，监听 `0.0.0.0:2017`。
- 为避免面板暴露在 WAN 侧，在 LAN 未建好前加了 drop-in：
  - 板子：`/etc/systemd/system/v2raya.service.d/override.conf`
  - 仓库模板：[configs/v2raya.service.d/override.conf](../configs/v2raya.service.d/override.conf)
  - 重启验证后监听改为 **`0.0.0.0:2017`**（不再依赖端1 DHCP 地址就绪），访问仍由 nftables `table ip router` 限制（仅 end1/br0 的 tcp/2017 放行）。
- 启用方式：链接到 `/etc/systemd/system/multi-user.target.wants/v2raya.service`，随后 `service v2raya start`。
- **不做 LAN-only（用户决定，2026-12-22）**：v2rayA 面板保持在 `0.0.0.0:2017`，家庭局域网内 `end1` 与 `br0` 均放行 tcp/2017，其它接口默认 drop。无需迁移到 `10.171.172.1:2017`。

当前验证：

```
pgrep -a v2raya
2367 /usr/bin/v2raya --log-disable-timestamp --address 192.168.1.80:2017
ss -lntp | grep 2017
LISTEN 0 4096 192.168.1.80:2017 0.0.0.0:*
HTTP GET http://192.168.1.80:2017/ -> 200
```

## 用户侧状态

- 2026-12-22：用户完成管理员注册、订阅导入与代理组配置；`v2raya_core` 启动（`/etc/v2raya/config.json`，监听 `127.0.0.1:20170/20171/20172`、`127.2.0.17:53`；透明代理 redirect 监听 52345/52353）。
- 面板监听：已从 `192.168.1.80:2017` 改为 `0.0.0.0:2017`（防火墙限制来源端口），重启后自动恢复已验证（见 `docs/reboot-verification.md`）。

## 回退 / 卸载

```bash
sudo service v2raya stop
sudo rm -f /etc/systemd/system/multi-user.target.wants/v2raya.service
sudo rm -rf /etc/systemd/system/v2raya.service.d
sudo dpkg -r v2raya
```

- 停止服务后，透明代理（若已开启）应随之撤销，LAN 恢复直连。
- 配置目录 `/etc/v2raya` 与日志 `/var/log/v2raya/`（若存在）按需备份或删除。

> AI生成
