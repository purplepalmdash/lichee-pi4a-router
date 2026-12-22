# 任务 / Issue 草案

本目录每个 `NNNN-slug.md` 对应一个 GitHub Issue。**不要直接在网页上改 Issue 正文作为长期记录**，以这里为准。

## 格式

```markdown
---
title: 任务标题
labels: type/task, area/network, priority/P1
milestone: M1 软路由基础平台
---

正文……
```

- `title`：Issue 标题，同步时用于去重。
- `labels`：逗号分隔，必须来自 `pm/labels.json`。
- `milestone`：必须是 `pm/milestones.json` 中的标题，留空表示不归属里程碑。

## 编号约定

- 4 位递增编号，不复用。新增任务取当前最大编号 + 1。
- 校验：`python3 scripts/github_sync.py --dry-run`。
- 状态由 GitHub Issue 的开/关表示；本目录不维护状态字段，看板见 README 或 GitHub Projects。

> AI生成
