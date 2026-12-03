#!/usr/bin/env python3
"""Read-only statistics for markdown notes: tags, words, and line counts."""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

CJK = re.compile(r"[\u4e00-\u9fff]")
ASCII_WORD = re.compile(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*")


@dataclass
class NoteStats:
    id: str
    title: str
    date: str
    tags: list[str]
    words: int
    lines: int


def parse_frontmatter(text: str) -> tuple[dict, str]:
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, flags=re.DOTALL)
    if not match:
        return {}, text
    meta: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip()
    return meta, text[match.end() :]


def parse_tags(raw: str) -> list[str]:
    raw = raw.strip().strip("[]")
    if not raw:
        return []
    return [item.strip().lower() for item in raw.split(",") if item.strip()]


def count_words(content: str) -> int:
    return len(CJK.findall(content)) + len(ASCII_WORD.findall(content))


def parse_note(path: Path) -> NoteStats:
    text = path.read_text(encoding="utf-8", errors="replace")
    meta, content = parse_frontmatter(text)
    tags = parse_tags(meta.get("tags", ""))
    return NoteStats(
        id=meta.get("id", path.stem),
        title=meta.get("title", path.stem),
        date=meta.get("date", "unknown"),
        tags=tags,
        words=count_words(content),
        lines=len([line for line in content.splitlines() if line.strip()]),
    )


def collect_stats(root: Path) -> dict:
    root = root.resolve()
    if not root.is_dir():
        raise ValueError(f"目录不存在：{root}")
    notes = [parse_note(path) for path in sorted(root.glob("*.md"))]
    tag_counts: dict[str, int] = {}
    for note in notes:
        for tag in note.tags:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
    return {"notes": [asdict(item) for item in notes], "tag_counts": dict(sorted(tag_counts.items()))}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Markdown 笔记统计（只读）")
    parser.add_argument("--root", required=True, help="笔记目录")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args(argv)

    try:
        stats = collect_stats(Path(args.root))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(stats, ensure_ascii=False, indent=2))
        return 0

    print(f"{'笔记':<14}{'日期':<12}{'字数':>6}{'行数':>6}  标签")
    for note in stats["notes"]:
        print(
            f"{note['id']:<14}{note['date']:<12}{note['words']:>6}{note['lines']:>6}  "
            f"{', '.join(note['tags']) or '-'}"
        )
    print("\n标签统计：")
    for tag, count in stats["tag_counts"].items():
        print(f"  {tag}: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
