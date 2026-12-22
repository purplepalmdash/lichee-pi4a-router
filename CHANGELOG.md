# Changelog

本项目变更记录格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)。

## [0.1.2] - 2026-12-22

### Added

- 完成 `#0001` 网口验证：新增 `docs/nic-verification.md`，确认 `end0`/`end1` 同为 DWMAC1000 + RTL8211F 千兆口；角色规划 `end0` → LAN、`end1` → 上游；更新 README/ROADMAP/摸底文档。

## [0.1.1] - 2026-12-22

### Added

- 项目已发布到 GitHub（`purplepalmdash/lichee-pi4a-router`），同步创建 12 个标签、4 个里程碑、13 个 Issue。

### Fixed

- 更正内存容量记录：板子为 16GB 版本（之前误记为 8GB），同步更新 `README.md` 与 `docs/hardware-survey.md`。

## [0.1.0] - 2026-12-22

### Added

- 初始化项目仓库与目录结构（README、ROADMAP、docs、issues、pm、scripts）。
- 导入 Sipeed Lichee Pi 4A 硬件、系统、软件与网络摸底记录（`docs/hardware-survey.md`）。
- 导入 NPU（VHA）设备节点缺失排查与加载方式记录（`docs/npu-vha.md`）。
- 建立基于 GitHub Issues / Milestones 的项目管理：标签定义、里程碑定义、13 条初始任务草案、Issue/PR 模板。
- 新增 `scripts/github_sync.py`，支持 dry-run 校验与同步到 GitHub；新增 CI 校验工作流。

> AI生成
