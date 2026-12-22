#!/usr/bin/env python3
"""把 pm/ 与 issues/ 同步到 GitHub（labels / milestones / issues）。

用法:
  python3 scripts/github_sync.py --dry-run                 # 离线校验，不发请求
  GITHUB_TOKEN=xxx GITHUB_REPO=owner/repo \
      python3 scripts/github_sync.py all                   # labels|milestones|issues|all

脚本幂等：已存在的标签、里程碑、同标题 Issue 不会重复创建；不覆盖 GitHub 上已有内容。
仅依赖 Python 标准库。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.github.com"


# --------------------------------------------------------------------------- #
# 本地数据
# --------------------------------------------------------------------------- #
def load_json(path: Path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def load_labels() -> list[dict]:
    return load_json(ROOT / "pm" / "labels.json")


def load_milestones() -> list[dict]:
    return load_json(ROOT / "pm" / "milestones.json")


def parse_issue(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)$", text, re.S)
    if not m:
        raise ValueError(f"{path.name}: 缺少 --- 前置元数据 ---")
    meta: dict[str, str] = {}
    for line in m.group(1).splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip().strip('"').strip("'")
    labels = [s.strip() for s in meta.get("labels", "").split(",") if s.strip()]
    return {
        "file": path.name,
        "title": meta.get("title", "").strip(),
        "labels": labels,
        "milestone": meta.get("milestone", "").strip() or None,
        "body": m.group(2).strip(),
    }


def load_issues() -> list[dict]:
    issues = []
    for path in sorted((ROOT / "issues").glob("[0-9][0-9][0-9][0-9]-*.md")):
        issues.append(parse_issue(path))
    return issues


def validate(labels: list[dict], milestones: list[dict], issues: list[dict]) -> list[str]:
    errors: list[str] = []
    label_names = {x["name"] for x in labels}
    milestone_titles = {x["title"] for x in milestones}

    seen_titles: dict[str, str] = {}
    for issue in issues:
        f = issue["file"]
        if not issue["title"]:
            errors.append(f"{f}: 缺少 title")
        elif issue["title"] in seen_titles:
            errors.append(f"{f}: title 与 {seen_titles[issue['title']]} 重复")
        else:
            seen_titles[issue["title"]] = f
        for lab in issue["labels"]:
            if lab not in label_names:
                errors.append(f"{f}: 标签 '{lab}' 未在 pm/labels.json 中定义")
        if issue["milestone"] and issue["milestone"] not in milestone_titles:
            errors.append(f"{f}: 里程碑 '{issue['milestone']}' 未在 pm/milestones.json 中定义")
        if not issue["body"]:
            errors.append(f"{f}: 正文为空")
    return errors


# --------------------------------------------------------------------------- #
# GitHub API
# --------------------------------------------------------------------------- #
class GitHub:
    def __init__(self, repo: str, token: str):
        self.repo = repo
        self.token = token

    def request(self, method: str, route: str, payload=None):
        url = f"{API}/{route}"
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            method=method,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {self.token}",
                "X-GitHub-Api-Version": "2022-11-28",
                "Content-Type": "application/json",
                "User-Agent": "lichee-pi4a-router-sync",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                body = resp.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:300]
            raise RuntimeError(f"{method} /{route} -> HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"{method} /{route} -> 网络错误: {exc.reason}") from exc
        return json.loads(body) if body else None

    def get_paged(self, route: str, params: dict) -> list:
        items: list = []
        page = 1
        while True:
            query = {**params, "per_page": 100, "page": page}
            qs = "&".join(f"{k}={v}" for k, v in query.items())
            batch = self.request("GET", f"{route}?{qs}")
            if not batch:
                break
            items.extend(batch)
            if len(batch) < 100:
                break
            page += 1
        return items


def sync_labels(gh: GitHub, labels: list[dict]) -> int:
    route = f"repos/{gh.repo}/labels"
    existing = {x["name"] for x in gh.get_paged(route, {})}
    created = 0
    for lab in labels:
        if lab["name"] in existing:
            print(f"  = 标签已存在: {lab['name']}")
            continue
        gh.request("POST", route, {
            "name": lab["name"],
            "color": lab.get("color", "6E7781"),
            "description": lab.get("description", ""),
        })
        print(f"  + 创建标签: {lab['name']}")
        created += 1
    return created


def sync_milestones(gh: GitHub, milestones: list[dict]) -> dict[str, int]:
    route = f"repos/{gh.repo}/milestones"
    existing = {x["title"]: x["number"] for x in gh.get_paged(route, {"state": "all"})}
    created = 0
    for ms in milestones:
        if ms["title"] in existing:
            print(f"  = 里程碑已存在: {ms['title']}")
            continue
        data = gh.request("POST", route, {
            "title": ms["title"],
            "description": ms.get("description", ""),
        })
        existing[ms["title"]] = data["number"]
        print(f"  + 创建里程碑: {ms['title']} (#{data['number']})")
        created += 1
    print(f"  里程碑同步完成：新建 {created} 个")
    return existing


def sync_issues(gh: GitHub, issues: list[dict], milestone_numbers: dict[str, int]) -> int:
    route = f"repos/{gh.repo}/issues"
    existing = set()
    for item in gh.get_paged(route, {"state": "all"}):
        if "pull_request" not in item:
            existing.add(item["title"])
    created = 0
    for issue in issues:
        if issue["title"] in existing:
            print(f"  = Issue 已存在: {issue['title']}")
            continue
        payload: dict = {
            "title": issue["title"],
            "body": issue["body"],
            "labels": issue["labels"],
        }
        if issue["milestone"]:
            payload["milestone"] = milestone_numbers.get(issue["milestone"])
        data = gh.request("POST", route, payload)
        print(f"  + 创建 Issue: {issue['title']} (#{data.get('number')})")
        created += 1
    print(f"  Issue 同步完成：新建 {created} 个")
    return created


# --------------------------------------------------------------------------- #
# 入口
# --------------------------------------------------------------------------- #
def print_summary(labels: list[dict], milestones: list[dict], issues: list[dict]) -> None:
    print(f"标签 {len(labels)} 个，里程碑 {len(milestones)} 个，Issue {len(issues)} 条")
    print("\n里程碑:")
    for ms in milestones:
        print(f"  - {ms['title']}")
    print("\nIssue 草案:")
    for issue in issues:
        ms = issue["milestone"] or "-"
        print(f"  - {issue['file']} | {issue['title']} | {ms} | {', '.join(issue['labels'])}")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="同步项目任务数据到 GitHub")
    parser.add_argument(
        "action",
        nargs="?",
        default="all",
        choices=["all", "labels", "milestones", "issues"],
        help="同步哪一部分，默认 all",
    )
    parser.add_argument("--dry-run", action="store_true", help="只做本地校验与打印，不调用 GitHub API")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPO", ""), help="owner/repo，默认取 GITHUB_REPO")
    args = parser.parse_args(argv)

    labels = load_labels()
    milestones = load_milestones()
    issues = load_issues()

    errors = validate(labels, milestones, issues)
    print_summary(labels, milestones, issues)
    if errors:
        print("\n校验失败:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print("\n本地校验通过。")

    if args.dry_run:
        return 0

    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        print("\n缺少 GITHUB_TOKEN 环境变量，无法同步。", file=sys.stderr)
        return 2
    if not args.repo or "/" not in args.repo:
        print("\n缺少仓库参数：请设置 GITHUB_REPO=owner/repo 或传 --repo。", file=sys.stderr)
        return 2

    gh = GitHub(args.repo, token)
    print(f"\n开始同步到 {args.repo} ...")
    try:
        if args.action in ("all", "labels"):
            print("\n[labels]")
            sync_labels(gh, labels)
        milestone_numbers: dict[str, int] = {
            x["title"]: x["number"]
            for x in gh.get_paged(f"repos/{gh.repo}/milestones", {"state": "all"})
        }
        if args.action in ("all", "milestones"):
            print("\n[milestones]")
            milestone_numbers = sync_milestones(gh, milestones)
        if args.action in ("all", "issues"):
            print("\n[issues]")
            sync_issues(gh, issues, milestone_numbers)
    except RuntimeError as exc:
        print(f"\n同步失败: {exc}", file=sys.stderr)
        return 1
    print("\n同步完成。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))