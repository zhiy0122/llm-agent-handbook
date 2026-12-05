#!/usr/bin/env python3
"""Markdown 结构审计：标题层级、重复一级标题、相对链接、占位符、代码围栏。

用法：
    python3 audit_markdown.py README.md
    python3 audit_markdown.py docs/ --json

退出码：0 表示未发现问题，1 表示发现问题，2 表示参数或路径错误。
安全边界：只读 Markdown 文件，不修改、不删除、不联网、不执行子进程。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
# 拆开写，避免源码本身被占位符扫描误伤
PLACEHOLDERS = ("TO" "DO", "TB" "D", "FIX" "ME", "此处" "省略", "待补充")


@dataclass
class Issue:
    rule: str
    line: int
    message: str


def iter_markdown(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    return sorted(path for path in target.rglob("*.md") if path.is_file())


def scan_file(path: Path) -> list[Issue]:
    text = path.read_text(encoding="utf-8", errors="replace")
    issues: list[Issue] = []
    in_fence = False
    headings: list[tuple[int, int]] = []
    h1_count = 0

    for lineno, line in enumerate(text.splitlines(), start=1):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue

        match = HEADING_RE.match(line)
        if match:
            level = len(match.group(1))
            headings.append((lineno, level))
            if level == 1:
                h1_count += 1

        for marker in PLACEHOLDERS:
            if marker in line:
                issues.append(Issue("placeholder", lineno, f"发现未完成标记：{marker}"))

        for link in LINK_RE.finditer(line):
            raw = link.group(1).strip()
            # 两种形态先归一：尖括号包裹的路径剥掉首尾尖括号；
            # 带引号标题的 `target.md "Optional Title"` 只取引号前的路径部分。
            if raw.startswith("<") and raw.endswith(">"):
                raw = raw[1:-1].strip()
            raw = raw.split('"', 1)[0].strip()
            if not raw or raw.startswith(("#", "http://", "https://", "mailto:")):
                continue
            target = raw.split("#", 1)[0].strip()
            if not target:
                continue
            resolved = (path.parent / target).resolve()
            if not resolved.exists():
                issues.append(Issue("broken-link", lineno, f"链接目标不存在：{raw}"))

    if in_fence:
        issues.append(Issue("unclosed-fence", len(text.splitlines()), "代码围栏没有闭合"))
    if h1_count > 1:
        issues.append(Issue("multiple-h1", 1, f"出现 {h1_count} 个一级标题"))

    previous = 0
    for lineno, level in headings:
        if previous and level > previous + 1:
            issues.append(Issue("heading-jump", lineno, f"标题从 h{previous} 跳到 h{level}"))
        previous = level

    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Markdown 结构审计")
    parser.add_argument("path", help="Markdown 文件或目录")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出")
    args = parser.parse_args(argv)

    target = Path(args.path)
    if not target.exists():
        print(f"[FAIL] 路径不存在：{target}", file=sys.stderr)
        return 2

    results: list[dict] = []
    total = 0
    for path in iter_markdown(target):
        issues = scan_file(path)
        total += len(issues)
        results.append({"file": str(path), "issues": [asdict(item) for item in issues]})

    if args.json:
        print(json.dumps({"files": results, "total": total}, ensure_ascii=False, indent=2))
    else:
        for item in results:
            for issue in item["issues"]:
                print(f"[FAIL] {item['file']}:{issue['line']} [{issue['rule']}] {issue['message']}")
        print(f"\n结果：{total} 个问题，检查 {len(results)} 个文件")
        print("判定：" + ("PASS" if total == 0 else "FAIL"))

    return 0 if total == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
