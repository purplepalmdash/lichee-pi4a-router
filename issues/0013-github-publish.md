---
title: 发布项目到 GitHub（仓库、看板、CI）
labels: type/docs, area/tooling, priority/P1
milestone: M4 文档归档与发布
---

## 背景

项目目标包含“做好后同步到 GitHub”。本地仓库与项目管理数据已建立，需要完成远程发布与看板配置。

## 验收标准

- [x] 远程仓库可访问，本地 `main` 与 `origin/main` 一致（`purplepalmdash/lichee-pi4a-router`，已持续推送至 `2c5c3a2`/最新提交）
- [x] GitHub 上 Labels / Milestones（M1–M5）/ 20+ Issues 已同步（`scripts/github_sync.py` 幂等）
- [x] CI `.github/workflows/validate.yml` 绿灯（最近 5 次 push 的 `validate` 均为 success）
- [x] 无任何密钥/Token/私钥/真实密码进入 Git 历史（模板为占位符；管理密码、默认 WiFi 密码、v2rayA 配置/订阅、备份都在板子本地未入库）
- Projects (v2) 看板：**可选，当前未创建**（API Token 无 Projects 权限）；按 `docs/project-management.md` 在 GitHub 网页手动创建 Board（Todo / In Progress / Review / Done）并把 Issues 加入即可。

## 结果（2026-12-22）

- 仓库通过 SSH 正常推送；CI `validate` 最近多次运行全部 success（包括 `14ca654`、`fbf0451`、`493d774` 等）。
- 已同步 Labels、5 个 Milestones（M1–M5）与全部 Issue 草案（含后续新增 #0018–#0021）。
- 安全检查：本地 grep 未发现管理密码、WiFi 默认密码、SSH 私钥或订阅信息进入仓库；便携模板均为占位符。
- 注意：当前仓库为 **public**（GitHub API `private=false`）；文档中含内网 IP/拓扑等家庭实验室信息。如不想公开，可在仓库 Settings → Danger Zone 改为 private（不影响本地/远端推送）。
- 因其核心目标（仓库同步 + CI + Issue/Labels/Milestones）已完成，Projects 看板为非阻塞手动步骤，关闭本 Issue。

> AI生成
