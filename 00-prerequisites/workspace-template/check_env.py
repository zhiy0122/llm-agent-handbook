#!/usr/bin/env python3
"""AI 练习工作区环境体检脚本。

用法：
    python check_env.py                # 只体检，不创建任何文件
    python check_env.py --init --dry-run   # 演练：只打印将要创建的目录
    python check_env.py --init         # 真正创建缺失的目录

退出码：0 表示体检通过，1 表示存在阻塞项。
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError, field_validator

MIN_PYTHON = (3, 10)
ROOT = Path(__file__).resolve().parent

PLACEHOLDER_MARKERS = ("replace-me", "your-key", "changeme")
SUBDIRS = ("sandbox", "notes", "projects", "data", "out")


@dataclass
class CheckResult:
    name: str
    status: Literal["PASS", "WARN", "FAIL"]
    detail: str


class Settings(BaseModel):
    """从环境变量收集到的配置，校验不过就直接抛 ValidationError。"""

    openai_api_key: str = Field(min_length=8)
    openai_base_url: str = "https://api.deepseek.com/v1"
    app_env: Literal["dev", "test", "prod"] = "dev"
    workspace_dir: Path = Path("sandbox")

    @field_validator("openai_api_key")
    @classmethod
    def reject_placeholder(cls, value: str) -> str:
        lowered = value.lower()
        if any(marker in lowered for marker in PLACEHOLDER_MARKERS):
            raise ValueError("仍是模板占位值，请换成真实密钥或本地假值")
        return value

    @field_validator("openai_base_url")
    @classmethod
    def must_be_http(cls, value: str) -> str:
        if not value.startswith(("http://", "https://")):
            raise ValueError("base_url 必须以 http:// 或 https:// 开头")
        return value


def check_python() -> CheckResult:
    current = sys.version_info[:3]
    if sys.version_info >= MIN_PYTHON:
        return CheckResult("Python 版本", "PASS", f"{current[0]}.{current[1]}.{current[2]}")
    return CheckResult(
        "Python 版本",
        "FAIL",
        f"当前 {current[0]}.{current[1]}.{current[2]}，需要 >= {MIN_PYTHON[0]}.{MIN_PYTHON[1]}",
    )


def check_venv() -> CheckResult:
    in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
    if in_venv:
        return CheckResult("虚拟环境", "PASS", f"已激活：{sys.prefix}")
    return CheckResult("虚拟环境", "WARN", "未激活，依赖可能装到系统 Python 里")


def load_settings(root: Path) -> Settings:
    load_dotenv(root / ".env", override=False)
    return Settings(
        openai_api_key=os.environ.get("OPENAI_API_KEY", ""),
        openai_base_url=os.environ.get("OPENAI_BASE_URL", "https://api.deepseek.com/v1"),
        app_env=os.environ.get("APP_ENV", "dev"),
        workspace_dir=Path(os.environ.get("WORKSPACE_DIR", "sandbox")),
    )


def check_env_file(root: Path) -> CheckResult:
    env_path = root / ".env"
    example_path = root / ".env.example"
    if env_path.exists():
        return CheckResult(".env 文件", "PASS", str(env_path))
    if example_path.exists():
        return CheckResult(".env 文件", "FAIL", "缺失，请执行 cp .env.example .env 后填入假值")
    return CheckResult(".env 文件", "FAIL", "缺失，且没有 .env.example 模板")


def check_settings(root: Path) -> tuple[CheckResult, Settings | None]:
    try:
        settings = load_settings(root)
    except ValidationError as exc:
        first = exc.errors()[0]
        field_name = ".".join(str(part) for part in first["loc"])
        return CheckResult("配置校验", "FAIL", f"{field_name}: {first['msg']}"), None
    return CheckResult("配置校验", "PASS", f"app_env={settings.app_env}"), settings


def check_dirs(root: Path, settings: Settings) -> list[CheckResult]:
    results: list[CheckResult] = []
    for name in SUBDIRS:
        path = root / name
        if path.is_dir():
            writable = os.access(path, os.W_OK)
            results.append(
                CheckResult(f"目录 {name}", "PASS" if writable else "FAIL", "存在" + ("" if writable else "但不可写"))
            )
        elif path.exists():
            results.append(CheckResult(f"目录 {name}", "FAIL", "已存在同名文件，无法作为目录使用"))
        else:
            results.append(CheckResult(f"目录 {name}", "WARN", "不存在，可加 --init 创建"))

    root_resolved = root.resolve()
    sandbox = (root / settings.workspace_dir).resolve()
    if not sandbox.is_relative_to(root_resolved):
        results.append(CheckResult("工作目录", "FAIL", f"{sandbox} 不在工作区 {root_resolved} 内"))
    elif sandbox.is_dir():
        results.append(CheckResult("工作目录", "PASS", str(sandbox)))
    elif sandbox.exists():
        results.append(CheckResult("工作目录", "FAIL", f"{sandbox} 是文件，不是目录"))
    else:
        results.append(CheckResult("工作目录", "WARN", str(sandbox)))
    return results


def check_tools() -> CheckResult:
    missing = [name for name in ("git",) if shutil.which(name) is None]
    if missing:
        return CheckResult("外部命令", "WARN", f"未找到：{', '.join(missing)}")
    return CheckResult("外部命令", "PASS", "git 可用")


def ensure_dirs(root: Path, dry_run: bool) -> list[str]:
    actions: list[str] = []
    for name in SUBDIRS:
        path = root / name
        if path.is_dir():
            continue
        if path.exists():
            actions.append(f"跳过 {path}：已存在同名文件")
            continue
        actions.append(f"创建目录 {path}")
        if not dry_run:
            path.mkdir(parents=True, exist_ok=True)
    return actions


def print_report(results: list[CheckResult]) -> None:
    width = max(len(item.name) for item in results)
    for item in results:
        print(f"[{item.status:^4}] {item.name.ljust(width)}  {item.detail}")


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description="AI 练习工作区环境体检")
    parser.add_argument("--init", action="store_true", help="创建缺失的标准目录")
    parser.add_argument("--dry-run", action="store_true", help="只打印将要执行的动作，不落盘")
    args = parser.parse_args(argv)

    base = root or ROOT

    if args.dry_run and not args.init:
        print("提示：--dry-run 需要与 --init 一起使用；单独运行本来就是只读的。\n")

    if args.init:
        actions = ensure_dirs(base, dry_run=args.dry_run)
        mode = "演练" if args.dry_run else "执行"
        if actions:
            print(f"== 目录初始化（{mode}）==")
            for action in actions:
                print(f"  {action}")
        else:
            print("== 目录初始化 == 已齐全，无需创建")
        print()

    results: list[CheckResult] = [check_python(), check_venv(), check_env_file(base)]

    settings_result, settings = check_settings(base)
    results.append(settings_result)

    if settings is not None:
        results.extend(check_dirs(base, settings))
    results.append(check_tools())

    print("== 环境体检报告 ==")
    print_report(results)

    failures = [item for item in results if item.status == "FAIL"]
    warnings = [item for item in results if item.status == "WARN"]
    print(f"\n结果：{len(failures)} 个阻塞项，{len(warnings)} 个提醒项")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
