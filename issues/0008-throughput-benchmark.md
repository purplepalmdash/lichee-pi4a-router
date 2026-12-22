---
title: 转发吞吐与性能基线测试
labels: type/task, area/network, priority/P1
milestone: M1 软路由基础平台
---

## 背景

TH1520 为 4×C910 @1.85GHz 的 RISC-V SoC，软路由 NAT 转发能力需要用数据说话。基准机：`test@10.171.172.217`（Lenovo i5-10400，Manjaro x86_64，千兆有线接 LAN）。

## 验收标准

- [x] 新增 `docs/benchmark.md`：测试拓扑、命令、吞吐、CPU/温度数据
- [x] 明确结论：可满足多少带宽、是否满足家用千兆
- [x] 测试命令可复现

## 结果（2026-12-22）

- **有线 L2（板子 ↔ 基准机，iperf3）**：上传 **939 Mbps**，下载（-R）**942 Mbps**，4 并发上传 **942 Mbps**（SUM）→ 接近千兆线速。
- **NAT 路由（基准机 → 板子 NAT → WAN 侧 192.168.1.208）**：Python TCP 8s，上传 **555 Mbps**、下载 **536 Mbps**（单流，端点 Python 用户态，保守基线）；服务器看到源地址 192.168.1.80，masquerade 生效。
- **TPROXY 透明代理**：海外 OVH 50MB 下载 **36–37 Mbps**（4.5–4.6 MB/s），期间板子 CPU 约 **0.9–1.0 核**忙（TLS 用户态加密为瓶颈）；国内镜像 50–300 Mbps（随 CDN/时段波动）。
- 温度 49–52.4°C，未见过热/降频；WiFi 吞吐未测（2.4G RTL8723DS，待手机实测补）。
- 结论：满足 ≤500M 家用宽带；千兆宽带接受 NAT 约一半速率；单流代理约 36Mbps 可流畅 4K；详见 `docs/benchmark.md`。

> AI生成
