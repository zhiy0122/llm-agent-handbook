from __future__ import annotations

from pathlib import Path

from models import Category

CATEGORY_BY_SUFFIX: dict[str, Category] = {
    ".md": "docs",
    ".txt": "docs",
    ".pdf": "docs",
    ".docx": "docs",
    ".png": "images",
    ".jpg": "images",
    ".jpeg": "images",
    ".gif": "images",
    ".svg": "images",
    ".zip": "archives",
    ".tar": "archives",
    ".gz": "archives",
    ".py": "code",
    ".js": "code",
    ".json": "code",
    ".yaml": "code",
    ".yml": "code",
    ".csv": "data",
}


def classify(name: str) -> Category:
    """按扩展名分流；未知扩展名走 other，不猜测。"""
    return CATEGORY_BY_SUFFIX.get(Path(name).suffix.lower(), "other")


def route_files(root: Path) -> list[dict]:
    """扫描沙盒内的普通文件，返回分类结果；不跟随符号链接。"""
    rows: list[dict] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        rel = path.relative_to(root).as_posix()
        if rel.startswith("archive/"):
            continue
        rows.append(
            {
                "path": rel,
                "name": path.name,
                "suffix": path.suffix.lower(),
                "category": classify(path.name),
                "size": path.stat().st_size,
            }
        )
    return rows
