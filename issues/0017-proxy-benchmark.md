---
title: 透明代理性能与稳定性基线
labels: type/task, area/network, priority/P3
milestone: M5 透明代理与智能分流（Passwall 类）
---

## 目标

- 实测：LAN 客户端直连 vs 经代理的吞吐、延迟、CPU 占用、温度。
- 对比不同节点协议（如 VLESS/TLS、Shadowsocks 等）在 C910 上的表现。
- 给出可承载带宽上限与典型场景结论（网页 / 4K 视频 / 多并发）。

## 验收标准

- [x] `docs/benchmark.md` 补充代理测试方法、数据与结论
- [x] 给出适用带宽与场景建议
- [ ] 长时间运行（至少 1 小时）稳定性观察记录（待后续补做）

## 结果（2026-12-22）

- TPROXY 海外代理（当前 VLESS/TLS 节点，OVH 50MB）：**36–37 Mbps**（4.5–4.6 MB/s，单流）；期间板子 CPU 约 1 核忙 → 受 C910 用户态加密性能限制。
- 国内经 TPROXY 分流直连：50–300 Mbps（取决于镜像/CDN 与时段；短范围可到 ~300Mbps 突发）。
- 延迟/可用性：google 204 约 0.7–1.3s；baidu 200 约 0.05–0.24s。
- 场景建议：1080p/4K 视频（~25 Mbps）可满足；不适合作为千兆出口；多并发/多协议对比与 1 小时长稳压测未做，留待后续。
- 详见 `docs/benchmark.md`。

> AI生成
