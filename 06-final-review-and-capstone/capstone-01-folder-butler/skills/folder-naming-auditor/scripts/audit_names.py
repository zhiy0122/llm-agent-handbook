#!/usr/bin/env python3
"""Scan a folder and report naming problems. Read-only: never moves or deletes files."""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

ALLOWED_EXTENSIONS = {
    ".md",
    ".txt",
    ".pdf",
    ".docx",
    ".csv",
    ".json",
    ".yaml",
    ".yml",
    ".py",
    ".js",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".svg",
    ".zip",
    ".tar",
    ".gz",
}
MAX_STEM = 64


@dataclass
class NameIssue:
    path: str
    issues: list[str]
    suggested: str


def slugify(text: str, suffix: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9._-]+", "_", text)
    text = re.sub(r"[_-]{2,}", "_", text).strip("._-")
    if not text:
        text = "file"
    if len(text) > MAX_STEM:
        text = text[:MAX_STEM].rstrip("._-")
    return text + suffix.lower()


def audit_file(path: Path, root: Path) -> NameIssue:
    rel = path.relative_to(root).as_posix()
    name = path.name
    stem = path.stem
    suffix = path.suffix.lower()
    issues: list[str] = []

    if path.is_symlink():
        issues.append("符号链接：归档时可能指向沙盒外")
    if not name.isascii():
        issues.append("文件名包含非 ASCII 字符")
    if " " in name:
        issues.append("文件名包含空格")
    if name != name.lower():
        issues.append("文件名包含大写字母")
    if re.search(r"[^a-z0-9._-]", name.lower()):
        issues.append("文件名含不允许的字符")
    if ".." in name:
        issues.append("文件名包含连续点")
    if len(stem) > MAX_STEM:
        issues.append(f"主文件名超过 {MAX_STEM} 个字符")
    if name.startswith("."):
        issues.append("隐藏文件")
    if suffix not in ALLOWED_EXTENSIONS:
        issues.append(f"未知扩展名：{suffix or '无'}")

    suggested = slugify(stem, suffix)
    return NameIssue(path=rel, issues=issues, suggested=suggested)


def audit_root(root: Path) -> list[NameIssue]:
    root = root.resolve()
    if not root.is_dir():
        raise ValueError(f"目录不存在：{root}")
    results: list[NameIssue] = []
    for path in sorted(root.rglob("*")):
        if path.is_file():
            results.append(audit_file(path, root))
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="文件夹命名审计（只读）")
    parser.add_argument("--root", required=True, help="要扫描的目录")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args(argv)

    try:
        rows = audit_root(Path(args.root))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps([asdict(item) for item in rows], ensure_ascii=False, indent=2))
        return 0

    print(f"{'文件':<42}{'问题数':>6}  建议")
    for item in rows:
        print(f"{item.path:<42}{len(item.issues):>6}  {item.suggested}")
        for issue in item.issues:
            print(f"  - {issue}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
