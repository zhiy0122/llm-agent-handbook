#!/usr/bin/env python3
"""
教程阶段质量审计脚本（Audit Script for Tutorial Phases）

用途：
  为《零基础 AI Agent 全栈实战教程》提供客观、可复现的自动化质量检查，
  供评审方 C（教学质检与可运行性审计员）在 `reviews/phase-<N>-review.md` 中如实附上输出。

用法：
  python3 scripts/audit_phase.py --phase 00-prerequisites
  python3 scripts/audit_phase.py --all
"""

from __future__ import annotations

import argparse
import json
import py_compile
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

# 正则：统计汉字（CJK 统一表意文字）
CJK_RE = re.compile(r"[\u4e00-\u9fff]")

# 偷懒/占位违禁词（不区分大小写）
FORBIDDEN_PHRASES = [
    "TODO",
    "TBD",
    "FIXME",
    "此处省略",
    "此处略去",
    "略过基础步骤",
    "自行百度",
    "同理可得",
    "代码略",
    "内容略",
    "其余代码同上",
    "省略若干",
    "见上文",
    "依此类推",
    "类似上述",
]

# 疑似未完成的独立省略号行（如整行只有 ... 或 # ... 或 // ...）
STANDALONE_ELLIPSIS_RE = re.compile(r"^\s*(?:#|//|--)?\s*(?:\.\.\.|……)\s*$")

# 疑似硬编码密钥模式
SECRET_PATTERNS = [
    re.compile(r"\bsk-[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z\-_]{20,}\b"),
    re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"),
]

# Markdown 相对链接匹配：[text](target)
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")

# 正课必须覆盖的核心结构关键词（模糊匹配标题）
REQUIRED_LESSON_SECTIONS = [
    ("学习目标", ["学习目标", "本课目标"]),
    ("术语表", ["术语", "黑话"]),
    ("核心原理", ["核心原理", "原理", "工程规范"]),
    ("实操演示", ["实操", "手把手"]),
    ("自检与练习", ["自检", "练习", "思考题"]),
    ("下一课预告或结语", ["下一课", "预告", "结语", "延伸"]),
]

# 各阶段最小正课/实战字数阈值（汉字数）
MIN_CHARS_REGULAR_LESSON = 3200
MIN_CHARS_CAPSTONE = 5000
MIN_CHARS_REVIEW_OR_DOC = 400


@dataclass
class FileAuditResult:
    path: Path
    cjk_count: int = 0
    non_ws_count: int = 0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def strip_code_fences(lines: list[str]) -> list[tuple[int, str]]:
    """返回非代码块区域的 (行号, 行文本) 列表，避免误判代码示例里的语法。"""
    result: list[tuple[int, str]] = []
    in_fence = False
    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if not in_fence:
            result.append((idx, line))
    return result


def classify_markdown_role(path: Path) -> str:
    name = path.name.lower()
    parent_name = path.parent.name.lower()
    if name == "skill.md":
        return "skill"
    if name.startswith("capstone-") or (parent_name.startswith("capstone-") and name == "readme.md"):
        return "capstone"
    if re.match(r"^\d{2}-", name):
        return "lesson"
    return "supporting"


def check_skill_frontmatter(text: str, res: FileAuditResult) -> None:
    """校验 SKILL.md 顶部的 YAML Frontmatter 是否符合 agentskills.io 最小规范。"""
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, flags=re.DOTALL)
    if not match:
        res.errors.append("SKILL.md 缺少合法的顶部 YAML Frontmatter（--- ... ---）")
        return
    frontmatter = match.group(1)
    if not re.search(r"(?m)^name\s*:\s*\S+", frontmatter):
        res.errors.append("SKILL.md 的 YAML Frontmatter 缺少非空 `name:` 字段")
    if not re.search(r"(?m)^description\s*:\s*\S+", frontmatter):
        res.errors.append("SKILL.md 的 YAML Frontmatter 缺少非空 `description:` 字段")


def check_markdown_file(path: Path, repo_root: Path) -> FileAuditResult:
    res = FileAuditResult(path=path)
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()

    res.cjk_count = len(CJK_RE.findall(text))
    res.non_ws_count = len(re.sub(r"\s+", "", text))

    role = classify_markdown_role(path)
    if role == "lesson" and res.cjk_count < MIN_CHARS_REGULAR_LESSON:
        res.errors.append(
            f"正课汉字数不足：{res.cjk_count} < {MIN_CHARS_REGULAR_LESSON}（目标 3500~5500 字）"
        )
    elif role == "capstone" and res.cjk_count < MIN_CHARS_CAPSTONE:
        res.errors.append(
            f"阶段实战课汉字数不足：{res.cjk_count} < {MIN_CHARS_CAPSTONE}（目标 5500~8500 字）"
        )
    elif role == "skill":
        check_skill_frontmatter(text, res)
    elif role == "supporting" and res.non_ws_count < MIN_CHARS_REVIEW_OR_DOC:
        res.warnings.append(
            f"辅助文档内容偏短：非空白字符 {res.non_ws_count} < {MIN_CHARS_REVIEW_OR_DOC}"
        )

    # 违禁偷懒词与密钥扫描
    for idx, line in enumerate(lines, start=1):
        for phrase in FORBIDDEN_PHRASES:
            if phrase.lower() in line.lower():
                if f"`{phrase}`" in line or f"“{phrase}”" in line:
                    continue
                res.errors.append(f"第 {idx} 行发现疑似偷懒/占位标记：{phrase}")
        if STANDALONE_ELLIPSIS_RE.match(line):
            res.errors.append(f"第 {idx} 行发现独立省略号占位行：{line.strip()}")
        for secret_re in SECRET_PATTERNS:
            if secret_re.search(line):
                res.errors.append(f"第 {idx} 行疑似存在硬编码真实密钥，请改用占位符！")

    # 正课结构、正反对比与排查要素检查
    if role == "lesson":
        headings = [
            line.lstrip("#").strip()
            for _, line in strip_code_fences(lines)
            if line.lstrip().startswith("#")
        ]
        joined_headings = "\n".join(headings)
        for section_name, keywords in REQUIRED_LESSON_SECTIONS:
            if not any(kw in joined_headings for kw in keywords):
                res.errors.append(f"缺少标准正课模块标题：{section_name}")

        has_contrast = ("❌" in text and "✅" in text) or ("错误写法" in text and "正确写法" in text)
        if not has_contrast:
            res.warnings.append("正课未检测到正反对比示例（建议补充 ❌ 错误 vs ✅ 正确 对照）")

        has_troubleshooting = any(kw in text for kw in ("常见报错", "报错排查", "故障排查", "常见错误"))
        if not has_troubleshooting:
            res.warnings.append("正课未检测到常见报错排查段落（建议补充至少 2 个排错示例）")

    # 相对路径链接检查（仅在代码块外检查）
    for idx, line in strip_code_fences(lines):
        for match in MD_LINK_RE.finditer(line):
            raw_target = match.group(1).strip()
            if not raw_target or raw_target.startswith(("#", "http://", "https://", "mailto:")):
                continue
            target_no_anchor = raw_target.split("#", 1)[0].strip()
            if not target_no_anchor:
                continue
            resolved = (path.parent / target_no_anchor).resolve()
            if not resolved.exists():
                rel_missing = (
                    resolved.relative_to(repo_root)
                    if resolved.is_relative_to(repo_root)
                    else resolved
                )
                res.errors.append(f"第 {idx} 行存在断链：{raw_target}（路径不存在：{rel_missing}）")

    return res


def check_python_file(path: Path) -> FileAuditResult:
    res = FileAuditResult(path=path)
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    res.non_ws_count = len(re.sub(r"\s+", "", text))

    for idx, line in enumerate(lines, start=1):
        for phrase in ("TODO", "TBD", "FIXME", "其余代码同上", "此处省略"):
            if phrase in line:
                res.errors.append(f"第 {idx} 行发现未完成或省略标记：{phrase}")
        if STANDALONE_ELLIPSIS_RE.match(line):
            res.errors.append(f"第 {idx} 行发现省略号占位：{line.strip()}")
        for secret_re in SECRET_PATTERNS:
            if secret_re.search(line):
                res.errors.append(f"第 {idx} 行疑似存在硬编码密钥！")

    try:
        py_compile.compile(str(path), doraise=True)
    except py_compile.PyCompileError as exc:
        res.errors.append(f"Python 语法编译失败：{exc.msg}")

    return res


def check_json_file(path: Path) -> FileAuditResult:
    res = FileAuditResult(path=path)
    text = path.read_text(encoding="utf-8", errors="replace")
    res.non_ws_count = len(re.sub(r"\s+", "", text))

    for idx, line in enumerate(text.splitlines(), start=1):
        for secret_re in SECRET_PATTERNS:
            if secret_re.search(line):
                res.errors.append(f"第 {idx} 行疑似存在硬编码密钥！")

    try:
        json.loads(text)
    except json.JSONDecodeError as exc:
        res.errors.append(f"JSON 语法解析失败（第 {exc.lineno} 行第 {exc.colno} 列）：{exc.msg}")

    return res


def audit_directory(target_dir: Path, repo_root: Path) -> tuple[list[FileAuditResult], int, int]:
    results: list[FileAuditResult] = []
    if not target_dir.exists() or not target_dir.is_dir():
        err_res = FileAuditResult(path=target_dir)
        err_res.errors.append(f"目标阶段目录不存在：{target_dir}")
        return [err_res], 1, 0

    all_files = sorted(
        p for p in target_dir.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and ".venv" not in p.parts
    )
    if not all_files:
        err_res = FileAuditResult(path=target_dir)
        err_res.errors.append("目录为空，没有任何交付文件")
        return [err_res], 1, 0

    for file_path in all_files:
        suffix = file_path.suffix.lower()
        if suffix == ".md":
            results.append(check_markdown_file(file_path, repo_root))
        elif suffix == ".py":
            results.append(check_python_file(file_path))
        elif suffix == ".json":
            results.append(check_json_file(file_path))

    total_errors = sum(len(r.errors) for r in results)
    total_warnings = sum(len(r.warnings) for r in results)
    return results, total_errors, total_warnings


def print_report(results: list[FileAuditResult], repo_root: Path, total_errors: int, total_warnings: int) -> None:
    print("# 阶段自动化质检报告\n")
    print("| 文件路径 | 汉字数 | 非空白字符 | 状态 | 说明 |")
    print("| :--- | ---: | ---: | :---: | :--- |")
    for item in results:
        rel = item.path.relative_to(repo_root) if item.path.is_relative_to(repo_root) else item.path
        status = "PASS" if not item.errors else "FAIL"
        notes = "; ".join(item.errors + [f"[警告] {w}" for w in item.warnings]) or "通过"
        print(f"| `{rel}` | {item.cjk_count} | {item.non_ws_count} | {status} | {notes} |")

    print("\n## 汇总")
    print(f"- 检查文件数：{len(results)}")
    print(f"- 错误总数（阻塞项）：{total_errors}")
    print(f"- 警告总数：{total_warnings}")
    print(f"- 总体判定：{'PASS' if total_errors == 0 else 'FAIL'}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit tutorial phase files for completeness and quality.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--phase", help="要检查的阶段目录名，例如 00-prerequisites")
    group.add_argument("--all", action="store_true", help="检查所有 0X-* 阶段目录")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    if args.all:
        targets = sorted(
            p for p in repo_root.iterdir()
            if p.is_dir() and re.match(r"^\d{2}-", p.name)
        )
        if not targets:
            print("未找到任何阶段目录（00-* ~ 06-*）。", file=sys.stderr)
            return 1
    else:
        targets = [repo_root / args.phase]

    all_results: list[FileAuditResult] = []
    grand_errors = 0
    grand_warnings = 0
    for target in targets:
        res, errs, warns = audit_directory(target, repo_root)
        all_results.extend(res)
        grand_errors += errs
        grand_warnings += warns

    print_report(all_results, repo_root, grand_errors, grand_warnings)
    return 0 if grand_errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
