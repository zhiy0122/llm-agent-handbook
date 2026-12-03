#!/usr/bin/env python3
"""仓库宪法自检：确认 AGENTS.md、CLAUDE.md、任务单与样本文章都在位且合规。

用法：
    python3 scripts/check_constitution.py
    python3 scripts/check_constitution.py --json

退出码：0 表示全部通过，1 表示存在阻塞项。

安全边界：本脚本只读仓库内的文本文件，不修改文件、不联网、不执行子进程。
密钥扫描会检查 .env，但跳过 .env.example（模板里允许出现占位符）。
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

MAX_AGENTS_BYTES = 32 * 1024
REQUIRED_AGENTS_SECTIONS = (
    "项目定位",
    "开工顺序",
    "目录与命名",
    "写作与审校规范",
    "常用命令",
    "边界",
    "交付格式",
    "什么时候停下来问",
    "验证标准",
    "维护",
)
REQUIRED_PROMPT_SECTIONS = ("目标", "输入", "约束", "交付物", "验收标准", "不做什么")
SECRET_PATTERNS = (
    re.compile(r"\bsk-[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z\-_]{20,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"(?i)api[_-]?key\s*[:=]\s*[\"'][^\"']{12,}[\"']"),
)
SCAN_SUFFIXES = {".md", ".py", ".json", ".toml", ".txt", ".yaml", ".yml", ".sh"}


@dataclass
class Check:
    name: str
    status: str
    detail: str


@dataclass
class Report:
    checks: list[Check] = field(default_factory=list)

    def add(self, name: str, ok: bool, detail: str) -> None:
        self.checks.append(Check(name, "PASS" if ok else "FAIL", detail))

    @property
    def failures(self) -> int:
        return sum(1 for item in self.checks if item.status == "FAIL")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def has_heading(text: str, name: str) -> bool:
    """只认标题行，避免正文里出现同一个词就误判为章节存在。"""
    for line in text.splitlines():
        if not line.startswith("#"):
            continue
        title = line.lstrip("#").strip()
        title = re.sub(r"^\d+[.、]\s*", "", title)
        if title.startswith(name):
            return True
    return False


def check_agents(root: Path, report: Report) -> None:
    path = root / "AGENTS.md"
    if not path.exists():
        report.add("AGENTS.md", False, "文件不存在")
        return
    text = read(path)
    size = path.stat().st_size
    report.add("AGENTS.md 体积", size <= MAX_AGENTS_BYTES, f"{size} 字节（上限 {MAX_AGENTS_BYTES}）")
    missing = [name for name in REQUIRED_AGENTS_SECTIONS if not has_heading(text, name)]
    report.add("AGENTS.md 必备章节", not missing, "缺少：" + ", ".join(missing) if missing else "齐全")


def check_claude(root: Path, report: Report) -> None:
    path = root / "CLAUDE.md"
    if not path.exists():
        report.add("CLAUDE.md 兼容入口", False, "文件不存在")
        return
    text = read(path)
    report.add("CLAUDE.md 兼容入口", "@AGENTS.md" in text, "包含 @AGENTS.md 导入" if "@AGENTS.md" in text else "缺少 @AGENTS.md")


def check_prompts(root: Path, report: Report) -> None:
    prompt_dir = root / "prompts"
    files = sorted(prompt_dir.glob("*.md")) if prompt_dir.is_dir() else []
    report.add("任务单数量", len(files) >= 2, f"找到 {len(files)} 份（至少 2 份）")
    for path in files:
        text = read(path)
        missing = [name for name in REQUIRED_PROMPT_SECTIONS if not has_heading(text, name)]
        report.add(f"任务单 {path.name}", not missing, "缺少：" + ", ".join(missing) if missing else "章节齐全")


def check_style_and_samples(root: Path, report: Report) -> None:
    style = root / "docs" / "style-guide.md"
    ok = style.exists() and "术语" in read(style)
    report.add("写作规范", ok, str(style) if ok else "docs/style-guide.md 缺失或没有术语表")

    sample_dir = root / "sample_blog"
    if not sample_dir.is_dir():
        report.add("样本文章数量", True, "未配置 sample_blog，跳过（接入真实项目时可启用）")
        return
    posts = sorted(sample_dir.glob("*.md"))
    report.add("样本文章数量", len(posts) >= 2, f"找到 {len(posts)} 篇（至少 2 篇）")


def check_secrets(root: Path, report: Report) -> None:
    hits: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        scannable = path.suffix.lower() in SCAN_SUFFIXES or path.name == ".env" or path.name.startswith(".env.")
        if path.name == ".env.example":
            continue
        if not scannable:
            continue
        if ".venv" in path.parts or "__pycache__" in path.parts or ".git" in path.parts:
            continue
        text = read(path)
        for index, line in enumerate(text.splitlines(), start=1):
            if any(pattern.search(line) for pattern in SECRET_PATTERNS):
                hits.append(f"{path.relative_to(root)}:{index}")
    report.add("密钥扫描", not hits, "发现疑似密钥：" + ", ".join(hits) if hits else "未发现")


def run_checks(root: Path) -> Report:
    report = Report()
    check_agents(root, report)
    check_claude(root, report)
    check_prompts(root, report)
    check_style_and_samples(root, report)
    check_secrets(root, report)
    return report


def print_report(report: Report) -> None:
    width = max(len(item.name) for item in report.checks)
    for item in report.checks:
        print(f"[{item.status}] {item.name.ljust(width)}  {item.detail}")
    print(f"\n结果：{report.failures} 个阻塞项，{len(report.checks)} 项检查")
    print("判定：" + ("PASS" if report.failures == 0 else "FAIL"))


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description="仓库宪法自检")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出检查结果")
    args = parser.parse_args(argv)

    base = root or Path(__file__).resolve().parent.parent
    report = run_checks(base)

    if args.json:
        print(
            json.dumps(
                {
                    "checks": [item.__dict__ for item in report.checks],
                    "failures": report.failures,
                    "verdict": "PASS" if report.failures == 0 else "FAIL",
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print_report(report)

    return 1 if report.failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
