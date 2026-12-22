# 项目管理规范

本项目使用 **GitHub 原生项目管理（Issues + Milestones + Projects 看板）**，同时把任务数据以文件形式保存在仓库中，保证离线可编辑、可评审、可回滚。**仓库文件是唯一事实来源，GitHub 是同步目标。**

## 数据流

```mermaid
flowchart LR
  A["issues/*.md<br/>pm/*.json"] --> B["本地校验<br/>github_sync.py --dry-run"]
  B --> C["PR 评审 / CI"]
  C --> D["同步到 GitHub<br/>Labels / Milestones / Issues"]
  D --> E["GitHub Projects 看板"]
```

## 目录与字段

| 路径 | 作用 |
| --- | --- |
| `pm/labels.json` | 标签定义：`name`、`color`（十六进制，无 #）、`description` |
| `pm/milestones.json` | 里程碑定义：`title`、`description` |
| `issues/NNNN-slug.md` | 任务/Issue 草案，前置元数据 + Markdown 正文 |
| `scripts/github_sync.py` | 校验与同步脚本（仅标准库） |

Issue 文件格式：

```markdown
---
title: 任务标题
labels: type/task, area/network, priority/P1
milestone: M1 软路由基础平台
---

正文（背景、目标、验收标准……）
```

- `labels` 用英文逗号分隔，必须是 `pm/labels.json` 中已定义的标签。
- `milestone` 可留空（表示不归属里程碑），否则必须是 `pm/milestones.json` 中的标题。
- 新增任务取下一个编号，文件名 `NNNN-英文短名.md`；编号不复用。

## 标签体系

| 维度 | 取值 |
| --- | --- |
| 类型 | `type/task`、`type/research`、`type/docs`、`type/bug` |
| 领域 | `area/network`、`area/system`、`area/security`、`area/wifi`、`area/tooling` |
| 优先级 | `priority/P1`（当前里程碑必做）、`priority/P2`、`priority/P3`（可选） |

## 状态流转

看板列：`Todo` → `In Progress` → `Review` → `Done`。

- 状态以本地工作分支和 GitHub Issue 状态为准：**合并并关闭 Issue 即 Done**。
- 阻塞时在 Issue 增加 `blocked` 说明（评论或标签）。
- 每次只允许一个 `In Progress`（与个人工作方式一致即可）。

## 本地工作流

```bash
# 1. 校验数据
python3 scripts/github_sync.py --dry-run

# 2. 认领任务：建分支
git switch -c issue/0003-enable-forwarding

# 3. 改动 → 提交（遵循提交规范）→ 推送 → 开 PR 关联 Issue

# 4. 合并后收尾：把对应 issues/ 文件状态标注、更新 ROADMAP/CHANGELOG
```

### 提交规范

- 前缀：`feat:`、`fix:`、`docs:`、`chore:`、`ci:`、`test:`
- 示例：`docs: 新增网络拓扑与地址规划 (#0002)`
- 不把密钥、token、WireGuard 私钥、真实密码写入仓库。

## 同步到 GitHub

### 首次发布

1. 在 GitHub 上创建空仓库（建议 `lichee-pi4a-router`，账号 `purplepalmdash`）。
2. 关联远程并推送：
   ```bash
   git remote add origin git@github.com:purplepalmdash/lichee-pi4a-router.git
   git push -u origin main
   ```
   （本机已配置 `github.com → ssh.github.com` 的 SSH 通道并以 `purplepalmdash` 通过认证。）
3. 准备 Token：Fine-grained PAT 或 classic PAT，需要目标仓库的 `Issues: Read and write`、`Metadata: Read`（classic 用 `repo`）。
4. 执行同步（token 只放环境变量，不要入库）：
   ```bash
   GITHUB_TOKEN=xxx GITHUB_REPO=purplepalmdash/lichee-pi4a-router \
     python3 scripts/github_sync.py all
   ```
   脚本幂等：已存在的标签/里程碑/标题相同的 Issue 不会重复创建。
5. 在仓库 **Projects** 新建 Project (v2)「Lichee Pi 4A 软路由」：
   - 视图：Board，按 `Status` 分组：Todo / In Progress / Review / Done
   - Workflow：Item added to project → `Status = Todo`；Issue closed → `Status = Done`
   - 字段：`Priority`（P1/P2/P3）、`Area`、`Milestone`（内置）
   - 把 `issues/` 对应的 Issue 批量加入项目。

### 日常同步

- 仓库侧新增/修改任务 → 提 PR → 合并后跑一次 `github_sync.py all`。
- 注意：脚本只做“新建”，不会覆盖 GitHub 上人工编辑过的 Issue 正文；如需以仓库为准覆盖，先在网页确认。

## CI

`.github/workflows/validate.yml` 在每次 push/PR 时执行：

- Python 语法检查（`py_compile`）
- `github_sync.py --dry-run`：校验标签/里程碑引用、Issue 文件格式

> AI生成
