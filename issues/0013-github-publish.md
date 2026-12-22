---
title: 发布项目到 GitHub（仓库、看板、CI）
labels: type/docs, area/tooling, priority/P1
milestone: M4 文档归档与发布
---

## 背景

项目目标包含“做好后同步到 GitHub”。本地仓库与项目管理数据已建立，需要完成远程发布与看板配置。

## 目标

- 在 GitHub 创建仓库 `lichee-pi4a-router`（建议 private），关联 origin 并推送 `main`。
- 运行 `scripts/github_sync.py all`：创建 Labels、Milestones、Issues。
- 建立 GitHub Projects (v2) 看板：「Lichee Pi 4A 软路由」，Status 列：Todo / In Progress / Review / Done，配置自动化流转。
- 确认 CI（`.github/workflows/validate.yml`）在 push/PR 时通过。

## 验收标准

- [ ] 远程仓库可访问，本地 main 与 origin/main 一致
- [ ] GitHub 上 Labels / 4 个 Milestone / 13 个 Issue 创建完成
- [ ] Projects 看板可跟踪任务，自动化规则生效
- [ ] CI 绿灯
- [ ] 无任何密钥/Token 进入 Git 历史

## 备注

同步脚本幂等；Token 通过环境变量传入，不写入文件。

> AI生成
