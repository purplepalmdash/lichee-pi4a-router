# 配置备份与恢复（#0011）

> 日期：2026-12-22 · 状态：脚本已入库并部署，备份与恢复演练通过

## 脚本

| 路径 | 说明 |
| --- | --- |
| `scripts/backup-config.sh` | 备份脚本（板子上部署于 `/usr/local/sbin/router-backup-config.sh`） |
| `scripts/restore-config.sh` | 恢复脚本（板子上部署于 `/usr/local/sbin/router-restore-config.sh`） |

### 备份范围

- `/etc/nftables.conf`
- `/etc/sysctl.d/99-lichee-router.conf`
- `/etc/dnsmasq-lan.conf`
- `/etc/hostapd/lan.conf`（含 WiFi PSK）
- `/etc/systemd/system/default.target`、`dnsmasq-lan.service`、`hostapd-lan.service`、`v2raya.service.d/override.conf`
- 启用链接：`multi-user.target.wants/{dnsmasq-lan,hostapd-lan,v2raya}.service`、`sysinit.target.wants/nftables.service`
- `/etc/NetworkManager/system-connections/{lan-bridge,lan-port-end0}.nmconnection`
- `/etc/NetworkManager/conf.d/99-unmanaged-wlan0.conf`
- `/etc/v2raya`（config.json、v2raya.db/-wal/-shm、数据软链；**含订阅与节点配置**）
- `/etc/luci-lite`（管理密码、默认配置 `defaults.json`、端口转发规则 JSON；**含凭据**）
- `/etc/nftables.d`（端口转发 nft 规则文件）

> 备份包含 WiFi 密码、v2rayA 订阅/节点配置等敏感内容：产物权限 `600`、放在板子 `/root/router-backups/`，**禁止提交到 Git 仓库或外传**。仓库内只保留脚本与脱敏模板。

### 用法

```bash
# 备份
sudo /usr/local/sbin/router-backup-config.sh
# 产物：/root/router-backups/router-config-<时间戳>.tar.gz + .sha256 + .list

# 恢复（实际恢复到本机；会自动校验 .sha256）
sudo /usr/local/sbin/router-restore-config.sh <backup.tar.gz>
# 只恢复到临时根目录（演练）
sudo /usr/local/sbin/router-restore-config.sh <backup.tar.gz> --root /tmp/restore-drill
# 只恢复指定路径 / 多个路径
sudo /usr/local/sbin/router-restore-config.sh <backup.tar.gz> --only etc/dnsmasq-lan.conf
# 恢复后重新加载 sysctl/nftables 并重启相关服务
sudo /usr/local/sbin/router-restore-config.sh <backup.tar.gz> --apply
```

## 本次备份

- 文件：`/root/router-backups/router-config-20261222-150145.tar.gz`（约 12 KB，权限 600）
- SHA-256：`703fce3505094cecd9da15f932e2582135523d8b68863b40f8f6c37655631c69`
- 条目：25 个（含目录）；同目录下有 `.sha256` 与 `.list`
- 另：服务精简前的 systemd 链接备份 `/root/router-backup/systemd-links-before-trim-1449.tar.gz`
- 增补（2026-12-22 15:51，纳入 `/etc/luci-lite` 与 `/etc/nftables.d` 后）：`/root/router-backups/router-config-20261222-155113.tar.gz`，sha256 `3e66d3af81519b44d53dc791af7b0ba1383ac290d1e9cc74ac294da5effc3386`，30 条目

## 恢复演练

### 1) 恢复到临时根目录并逐文件比对

```bash
sudo router-restore-config.sh /root/router-backups/router-config-20261222-150145.tar.gz --root /tmp/restore-drill
```

- `.sha256` 校验：`OK`
- 与线上文件/软链接逐一比对：**24 个条目全部一致**（`same=24 diff=0`）
- 演练后已删除 `/tmp/restore-drill`

### 2) 模拟配置丢失并真实恢复

1. 将 `/etc/dnsmasq-lan.conf` 移走（`/tmp/dnsmasq-lan.conf.lost`），停止 `dnsmasq-lan`；
2. 执行单文件恢复：`router-restore-config.sh <backup> --only etc/dnsmasq-lan.conf`（sha256 校验通过）；
3. 恢复后文件 hash 与原文件一致：`9511a5c28a5aea0f5a6c3a783e4c692898815005228983d39a8b52676bd89fbb`；
4. `service dnsmasq-lan start`，进程恢复、`10.171.172.1:53` 重新监听；
5. 基准机（LAN 真实客户端）验证：`google.com/generate_204` → **204**（0.73s）、`baidu.com` → **200**（0.05s）。

## 注意

- 整体恢复到 `/` 且要覆盖 `/etc/v2raya` 数据库时，应先停 `v2raya` 服务（脚本 `--apply` 会恢复后重启服务；当前脚本先拷贝后重启，若要热恢复 v2rayA 数据建议先手工 `service v2raya stop`）。
- 恢复脚本只负责配置文件与启用软链；软件包（hostapd/v2raya/dnsmasq 等）需在新板子上预先安装。
- 备份是一次性手动快照；可后续接入定时任务（`cron` 已保留）或升级为增量备份。

> AI生成
