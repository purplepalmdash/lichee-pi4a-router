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

- [ ] `docs/benchmark.md` 补充代理测试方法、数据与结论
- [ ] 给出适用带宽与场景建议
- [ ] 长时间运行（至少 1 小时）稳定性观察记录

> AI生成
