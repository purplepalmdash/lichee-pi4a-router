# 吞吐基线测试（#0008 / #0017）

> 日期：2026-12-22 · 状态：已完成（WiFi 吞吐待补测）

## 测试环境

| 角色 | 配置 |
| --- | --- |
| 软路由（DUT） | Lichee Pi 4A，TH1520 4×C910 @1.85GHz，16GB，内核 6.6.137-th1520；`end0`/`end1` 均 1000Mb/s 全双工；v2rayA TPROXY + 大陆白名单 |
| 基准机（LAN 客户端） | `test@10.171.172.217`，Lenovo，Manjaro x86_64，Intel i5-10400（12 线程），内核 6.18.39-1，`enp2s0` 1000Mb/s UP，有线接在板子 LAN（经 `end0`） |
| WAN 侧对端（NAT 测试） | `192.168.1.208`（WAN 侧主机，Python TCP 测试服务 5202 sink / 5203 source） |
| 工具 | 板子自带 `iperf3 3.13`；基准机使用 Arch 存档 `iperf3 3.19.1`（临时解压到 `/tmp`，因为本机 openssl 3.6.3 与仓库 iperf3 3.22.1 需要的 `libcrypto.so.4` 不匹配；测试后已清理并卸载） |

## A. 有线二层路径（板子 `10.171.172.1` ↔ 基准机 `10.171.172.217`，经 `end0` + `br0`）

| 测试（iperf3，8s，omit 2s） | 结果 |
| --- | --- |
| TCP 上传（基准机→板子） | **939 Mbps** |
| TCP 下载（板子→基准机，`-R`） | **942 Mbps** |
| TCP 上行 4 并发（`-P 4`） | **942 Mbps（SUM）** |

结论：有线 L2/桥接路径接近千兆线速（约 94%），`end0`/桥转发本身不是瓶颈。

## B. 路由 + NAT 路径（基准机 `10.171.172.217` → 板子 NAT → WAN 侧 `192.168.1.208`）

用 Python TCP 8 秒（1MB 块）测量，服务器观测到源地址为 `192.168.1.80`，确认经过 masquerade：

| 测试 | 结果 |
| --- | --- |
| 上传 基准机→板子NAT→服务器 | 555.6 MB / 8.0s = **555 Mbps** |
| 下载 服务器→板子NAT→基准机 | 536.2 MB / 8.0s = **536 Mbps** |

备注：端到端为 Python 用户态收发，结果可视为 NAT 路径的一个保守基线；单流约 0.54–0.56 Gbps（约千兆的 55%）。满足 500M 及以下的家庭宽带，千兆宽带满速会有压力。

## C. TPROXY 透明代理路径

### C1. 国内镜像（经 v2rayA TPROXY 后分流直连）

| 目标（`curl -r` 范围下载） | 结果 |
| --- | --- |
| 阿里云 `debian/ls-lR.gz` 10MB range | 10.5 MB / 0.29s = 36.5 MB/s（**约 292 Mbps**，短时突发） |
| 华为云 `debian/ls-lR.gz` 10MB range | 10.5 MB / 0.27s = 38.9 MB/s（**约 311 Mbps**，短时突发） |
| 阿里云 整文件（约 16.5MB 后被截断） | 16.5 MB / 2.25s = 7.3 MB/s（约 58 Mbps） |
| 华为云 整文件（约 16.1MB） | 16.1 MB / 2.75s = 5.85 MB/s（约 47 Mbps） |
| 清华 TUNA Arch ISO 100MB range | 6.18 MB/s（约 49 Mbps），17.0s |
| 清华 TUNA 4 并发 × 25MB range | 合计约 34 Mbps |

说明：国内镜像受 CDN 缓存 / 时段 / 限速影响波动大，观察到 **约 50–300 Mbps**；短范围请求明显偏高（burst/缓存）。这条路径经过板子用户态 TPROXY，但仍能到数百 Mbps 突发，说明核心转发不是硬性 50Mbps 上限。

### C2. 海外站点（经 TPROXY → 代理节点）

| 目标 | 结果 |
| --- | --- |
| `https://proof.ovh.net/files/100Mb.dat`（50MB range） | 52.4 MB / 11.3–11.7s = **4.5–4.6 MB/s ≈ 36–37 Mbps**（两次一致） |
| `https://www.google.com/generate_204` | **204**，约 0.7–1.3s |
| `https://www.baidu.com/` | **200**，约 0.05–0.24s |
| 代理传输期间板子 CPU 采样 | 约 **0.9–1.0 个核**忙（4 核总计约 23%） |

结论：单条 VLESS/TLS 代理连接实测约 **36 Mbps**，且主要由 CPU 加密/用户态转发限制（C910 无硬件加密加速）；足以流畅 2160p/4K（约 25 Mbps），不适合作为千兆出口。并发多连接/多节点的总吞吐未测，理论上可吃满多核，但会受总 CPU 限制。

## D. 温度 / 负载 / WiFi

- 测试期间板子 `thermal_zone0` 在 **49–52.4°C** 之间，负载回落至 ~0.7，无过热或降频迹象。
- **WiFi 吞吐未测**：板载 RTL8723DS 为 2.4GHz 802.11n 1T1R（PHY 上限 150Mbps，单流 72Mbps 档），预期实际吞吐为数十 Mbps；如需实测，用手机连接 `LicheePi-4A` 跑一次测速/下载即可补入本节。

## 长稳测试（#0017，提前结束，约 31 分钟部分结果）

- 启动 2026-12-22 16:29:30；**按用户要求于 17:00 左右提前结束**（用户计划重刷板子做全新安装验证），实际采样 1885 秒（约 31.4 分钟）。
- 基准机（Lenovo）侧：`systemd-run --unit=proxy-soak` 运行 `/home/test/proxy-soak/soak.sh`，每轮 OVH 20MB 代理下载 + 阿里云 10MB 国内直连下载 + google 204，间隔 5s；提前停止后手工汇总 `/home/test/proxy-soak/soak.csv`。
- 板子侧：`/root/soak/board_soak.py` 每 5 秒采样 CPU/load/内存/温度/PWM/end1 速率/v2raya_core RSS（378 个样本）。

**部分结果（31.4 分钟）**

| 指标 | 结果 |
| --- | --- |
| 代理下载（OVH 20MB/轮） | 100 轮：成功 93/100（93%），成功轮平均 **20.4 Mbps**（min 1.6 / max 30.1） |
| 国内直连（阿里云 10MB/轮） | 100 轮：成功 92/100（92%），成功轮平均 **101.5 Mbps**（min 46.5 / max 319） |
| `google/generate_204` | 91/100 成功 |
| 板子 CPU | 平均 6.4%，峰值 23.7% |
| load1 | 平均 0.2，峰值 0.5 |
| 温度 | cpu-thermal 平均 50.1°C / 峰值 53.0°C；dev-thermal 平均 48.3°C / 峰值 49.7°C |
| 内存 | MemAvailable 平均 15210 MB（最低 15192 MB） |
| v2raya_core RSS | 95–96 MB，全程平稳 |
| end1 收/发 | 平均 13.0 / 0.3 Mbps，峰值 51.9 / 1.1 Mbps |

结论：31 分钟持续代理+直连混合负载下，CPU/温度/内存/core RSS 均稳定，无异常；失败轮主要集中在少数 curl 超时（代理/镜像波动）。完整 1 小时长稳与 WiFi 2.4G 吞吐未完成（提前结束）；如需可重刷后另跑。

## 结论与建议

1. 有线桥接/本地链路：约 **940 Mbps**，接近千兆线速。
2. 板子 NAT 路由转发（单流）：约 **540–555 Mbps**；家用 ≤500M 足够，千兆宽带需接受约一半速率。
3. 透明代理出海（单流，VLESS/TLS）：约 **36 Mbps**，CPU 约 1 核；4K 视频可用，高带宽下载不适合。
4. 温度与稳定性：短时/31 分钟混合负载测试中 CPU、温度（≤53°C）、内存、core RSS 均稳定；完整 1 小时长稳与 WiFi 2.4G 吞吐未完成（长稳测试因重刷提前结束）。

## 可复现命令（摘要）

```bash
# A. 基准机作 iperf3 服务端，板子作客户端（服务端需临时准备 iperf3 + LD_LIBRARY_PATH）
#   板子端：
iperf3 -c 10.171.172.217 -p 5201 -t 8 -O 2          # 上传
iperf3 -c 10.171.172.217 -p 5201 -t 8 -O 2 -R       # 下载
iperf3 -c 10.171.172.217 -p 5201 -t 8 -O 2 -P 4     # 4 并发

# B. NAT：WAN 侧主机跑 .temp/wan_server.py 后，基准机跑 Python 客户端（8s 1MB 块）

# C. TPROXY
curl -sL --max-time 25 -o /dev/null -w '%{http_code} %{speed_download} %{time_total}\n' \
  https://proof.ovh.net/files/100Mb.dat
```

> AI生成
