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

> AI生成
