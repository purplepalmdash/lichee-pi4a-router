---
title: 转发吞吐与性能基线测试
labels: type/task, area/network, priority/P1
milestone: M1 软路由基础平台
---

## 背景

TH1520 为 4×C910 @1.85GHz 的 RISC-V SoC，软路由 NAT 转发能力需要用数据说话。系统未安装 iperf3。

## 目标

- 安装 `iperf3`（或使用静态二进制）并测试：
  - 直连/本机回环基线
  - LAN → WAN 经过 NAT 的 TCP/UDP 吞吐
  - 转发时的 CPU 占用与温度
- 确认是否接近千兆线速，瓶颈在 CPU、驱动还是网口协商速率。

## 验收标准

- [ ] 新增 `docs/benchmark.md`：测试拓扑、命令、吞吐、CPU/温度数据
- [ ] 明确结论：可满足多少带宽、是否满足家用千兆
- [ ] 测试命令可复现

> AI生成
