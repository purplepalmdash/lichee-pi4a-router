---
title: 评估 VHA NPU 在软路由上的可用性
labels: type/research, area/system, priority/P3
milestone:
---

## 背景

TH1520 内置 NPU（VHA），驱动模块可手动加载并出现 `/dev/vha0`（见 `docs/npu-vha.md`），但用户态运行时/SDK 未安装。软路由场景是否需要 NPU 尚不明确。

## 目标

- 调研厂商/社区可用的 VHA 用户态运行时与推理框架（HHB、模型转换工具等），是否适配当前 revyos 系统。
- 列出可能的软路由相关用途（如流量分类、入侵检测、离线模型推理），评价收益与成本。
- 给出建议：投入评估、延后或关闭（won't do）。

## 验收标准

- [ ] `docs/npu-vha.md` 补充用户态可行性结论
- [ ] 结论明确（做/不做/条件做），若要做则另开实施 Issue

## 决定（2026-12-22）

按用户要求**关闭本 Issue，结论：不做（won't do）**。

- 软路由当前场景（NAT/DHCP/DNS/透明代理）用不到 NPU；
- VHA 用户态运行时/SDK（HHB 等）未安装且适配成本高；
- `vha` 模块默认未加载（手动 `modprobe vha` 可出现 `/dev/vha0`），不影响软路由功能。
- 如未来出现本地视觉/AI 推理需求，可重开评估。

> AI生成
