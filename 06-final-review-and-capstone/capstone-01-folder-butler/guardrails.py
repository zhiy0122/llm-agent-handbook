from __future__ import annotations

from pathlib import Path


class GuardrailError(ValueError):
    pass


def ensure_inside(root: Path, relative: str) -> Path:
    """把相对路径解析到 root 内，拒绝绝对路径与 ../ 越界。"""
    raw = Path(relative)
    if raw.is_absolute():
        raise GuardrailError("只允许沙盒内的相对路径")
    if any(part == ".." for part in raw.parts):
        raise GuardrailError("路径不允许包含 ..")
    root = root.resolve()
    target = (root / raw).resolve()
    if not target.is_relative_to(root):
        raise GuardrailError("路径越过沙盒边界")
    return target


def check_source(root: Path, relative: str) -> Path:
    path = ensure_inside(root, relative)
    if not path.exists():
        raise GuardrailError(f"源文件不存在：{relative}")
    if not path.is_file():
        raise GuardrailError(f"源路径不是文件：{relative}")
    if path.is_symlink():
        raise GuardrailError(f"拒绝处理符号链接：{relative}")
    return path


def check_target(root: Path, relative: str) -> Path:
    if not relative.startswith("archive/"):
        raise GuardrailError("目标必须位于 archive/ 下")
    target = ensure_inside(root, relative)
    if target.exists():
        raise GuardrailError(f"目标已存在，拒绝覆盖：{relative}")
    return target
