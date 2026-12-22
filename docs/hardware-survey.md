# 硬件与系统摸底记录

> 采集时间：2026-12-22 · 方式：`ssh debian@192.168.1.80` 现场采集

## 1. 设备与 SoC

| 项 | 值 |
| --- | --- |
| 设备 | Sipeed Lichee Pi 4A（`/proc/device-tree/model`） |
| compatible | `sipeed,lichee-pi-4a` `sipeed,lichee-module-4a` `thead,th1520` |
| CPU | 4 × T-Head C910，`rv64imafdc_ziccrse_zicntr_zicsr_zifencei_zihpm_zfh_xtheadsstc` |
| 频率 | 最高 1848 MHz，最低 300 MHz |
| 缓存 | L1d 256 KiB / L1i 256 KiB（4 实例），L2 1 MiB |
| 安全缓解 | Ghostwrite：`Mitigation; xtheadvector disabled` |
| 内存总容量 | **16 GiB 物理**（`dmesg`：`16777216K` total；`MemTotal` 16194568 kB；`free -m` total 15815 MB） |
| 预留内存 | CMA 768 MiB；另有若干 64 KiB～20 MiB 的 reserved-memory 节点 |
| 温度（空闲） | cpu-thermal 50.9°C，dev-thermal 48.9°C |

> **更正（2026-12-22 复核）**：此前的摸底记录把内存误记为 8 GiB，经 `free -m` 与 `/proc/meminfo` 复核，板子实际为 **16 GB 版本**（`MemTotal 16194568 kB`，`free -m` total 15815 MB）。下表及观察数据以复核结果为准。

## 2. 存储布局

eMMC：`mmcblk0` Y2P128，116.5 GiB，HS400。

| 分区 | 大小 | 用途 | 当前使用 |
| --- | --- | --- | --- |
| mmcblk0p1 | 2M | 引导分区（无挂载点） | - |
| mmcblk0p2 | 500M | `/boot`（ext4） | 已用 47M（12%） |
| mmcblk0p3 | 4G | swap | 未使用 |
| mmcblk0p4 | 112G | `/`（ext4，`rw,noatime`） | 已用 3.6G（4%） |

`/boot` 内文件：`System.map-6.6.137-th1520`、`config-6.6.137-th1520`、`dtbs`、`extlinux`、`initrd.img-6.6.137-th1520`、`fw_dynamic.bin`、`light_aon_fpga.bin`、`light_c906_audio.bin`、`str.bin`。

## 3. GPU / NPU / 外设

- **GPU**：`/dev/dri/card0-2`、`renderD128-129`；`pvrsrvkm.service` 开机启用；dmesg 识别 `etnaviv-gpu ffecc80000.gc620: model: GC620`；预装 `glmark2-es2-x11`、`glxinfo`、`vulkaninfo`、`es2_info`。
- **NPU（VHA）**：设备树节点 `/soc/vha@fffc800000`，`compatible = "img,ax3386-nna"`，`status = "okay"`；内核 `CONFIG_VHA=m`；默认未加载。排查与启用方式见 [npu-vha.md](npu-vha.md)。
- **其他**：`gpiochip0`～`gpiochip8`、`ttyS0`～`ttyS5`、USB3/USB2 Hub（VIA Labs）、SEM USB 键鼠、蓝牙（`auto-hciattach.service`）。
- **无线（复核更正）**：`wlan0` 实际为 **Realtek RTL8723DS**（SDIO `024C:D723`，驱动 `rtw_8723ds`，仅 2.4GHz，支持 AP/WPA2）；系统虽加载 `aic8800_bsp` 并有固件，但未绑定任何 netdev。详见 [wifi-ap.md](wifi-ap.md)。

## 4. 操作系统

| 项 | 值 |
| --- | --- |
| 发行版 | Debian GNU/Linux 13 (trixie) 13.2，主机名 `revyos-lpi4a` |
| 内核 | `6.6.137-th1520`（2026-05-01 构建，revyos 定制） |
| 启动参数 | `root=PARTUUID=80a5a8e9-... console=ttyS0,115200 rootwait rw earlycon clk_ignore_unused loglevel=7 eth= rootrwoptions=rw,noatime rootrwreset=yes` |
| apt 源 | `fast-mirror.isrc.ac.cn` revyos 专用源（`revyos-gles-21` / `revyos-addons` / `revyos-kernels`） |
| 时区 | Asia/Shanghai (CST, +0800) |
| 已装包数 | 约 1253 |

## 5. 软件现状

**已安装**

| 类别 | 内容 |
| --- | --- |
| 运行时 | Python 3.11.4（**无 pip**）、OpenJDK 17.0.6 |
| 桌面 | XFCE + lightdm + Xorg，PulseAudio，NetworkManager |
| 浏览器 | Chromium 109.0.5414.119（revyos 构建） |
| 多媒体 | ffmpeg 5.1.4、GStreamer 1.22（GL/OMX 插件）、LibreOffice 字体 |
| 图形测试 | `glmark2-es2`、`glxinfo`、`vulkaninfo`、`es2_info` |
| 基础 | binutils 2.44、cpp-14、gcc-14-base |

**未安装**（做软路由/开发需补）

`gcc`、`g++`、`clang`、`make`、`cmake`、`git`、`curl`、`wget`、`python3-pip`、`node`、`npm`、`go`、`rust/cargo`、`docker`、`podman`、`qemu-riscv64`、`nginx`、`samba`、`nfs-server`、`xrdp`、`vncserver`、`ufw`、`ollama`、`llama-server`。

**开机运行的服务（`multi-user.target.wants`）**

`NetworkManager`、`ssh`、`lightdm`（经 display-manager）、`pvrsrvkm`、`wpa_supplicant`、`systemd-networkd`、`networking`、`cron`、`auto-hciattach`、`blueman-mechanism`、`rtkit-daemon`、`e2scrub_reap` 等。

## 6. 网络现状

| 接口 | 状态 | 地址 |
| --- | --- | --- |
| `end1` | UP | `192.168.1.80/24`（DHCP 来自 `192.168.1.33`，默认网关 `192.168.1.33`） |
| `end0` | DOWN | - |
| `wlan0` | DOWN | - |
| `lo` | UNKNOWN | 127.0.0.1/8 |

- 到网关延迟约 0.44 ms。
- **网口硬件（#0001 验证）**：`end0`/`end1` 均为 TH1520 GMAC（DWMAC1000，`st_gmac`）+ Realtek RTL8211F 千兆 PHY，支持 10/100/1000BASE-T；`end1` 当前协商 1000Mb/s 全双工，`end0` 未接线。角色规划：`end0` → LAN，`end1` → 上游/WAN。详见 [nic-verification.md](nic-verification.md)。
- SSH 服务已启用，远程登录账号 `debian`，具备**免密 sudo** 能力。
- 当前**未安装防火墙**（`ufw` 不存在）。

## 7. 性能与容量观察（空闲基线）

- 启动后 2 分钟：load average 0.58 / 0.54 / 0.22；内存 used 约 511 MiB，available 15.3 GiB；swap 0。
- 内存占用最大进程：`lightdm-gtk-greeter` ≈ 110 MiB，`Xorg` ≈ 56 MiB，PulseAudio ≈ 20 MiB。

## 8. 备忘与待确认

1. 作为软路由需要**固定管理地址**（当前是 DHCP 租约）。
2. 板载 `end0`/`end1` 的控制器、速率与双工能力尚未验证（对应 `#0001`）。
3. `xtheadvector` 不可用，依赖 RISC-V 向量扩展的软件无法运行。
4. Chromium 109 停留在 Debian 12 构建，长期联网需注意更新。
5. 无编译工具链，无法现场构建 iperf3 等测试工具，需 apt 安装或静态二进制。

> AI生成
