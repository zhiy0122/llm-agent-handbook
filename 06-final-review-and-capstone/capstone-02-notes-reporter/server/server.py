from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

PROJECT = Path(__file__).resolve().parents[1]
NOTES_DIR = Path(
    os.environ.get("NOTES_REPORTER_NOTES_DIR", PROJECT / "sample_data" / "notes")
).resolve()
REPORTS_DIR = Path(
    os.environ.get("NOTES_REPORTER_REPORTS_DIR", PROJECT / "sample_data" / "reports")
).resolve()

NOTE_ID = re.compile(r"^[a-z0-9][a-z0-9-]*$")
WEEK = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FRONTMATTER = re.compile(r"^---\s*\n(.*?)\n---\s*\n", flags=re.DOTALL)


def parse_note(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    match = FRONTMATTER.match(text)
    meta: dict[str, str] = {}
    if match:
        for line in match.group(1).splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                meta[key.strip()] = value.strip()
        content = text[match.end() :]
    else:
        content = text
    raw_tags = meta.get("tags", "").strip().strip("[]")
    tags = [item.strip().lower() for item in raw_tags.split(",") if item.strip()]
    return {
        "id": meta.get("id", path.stem),
        "title": meta.get("title", path.stem),
        "date": meta.get("date", "unknown"),
        "tags": tags,
        "content": content.strip(),
    }


mcp = MCPServer(
    "notes-reporter",
    version="0.1.0",
    instructions=(
        "本地笔记检索与周报归档服务。工具只能访问 notes 与 reports 两个目录，"
        "save_report 会创建新文件且拒绝覆盖。所有引用必须使用 list_notes 返回的 note_id。"
    ),
)


def _note_path(note_id: str) -> Path:
    if not NOTE_ID.match(note_id):
        raise ToolError("note_id 只允许小写字母、数字与连字符，且必须来自 list_notes")
    path = (NOTES_DIR / f"{note_id}.md").resolve()
    if not path.is_relative_to(NOTES_DIR):
        raise ToolError("路径越出笔记目录")
    return path


@mcp.tool()
def list_notes() -> list[dict]:
    """列出本地笔记；返回 id、标题、日期与标签，不返回正文。"""
    rows: list[dict] = []
    for path in sorted(NOTES_DIR.glob("*.md")):
        note = parse_note(path)
        rows.append({key: note[key] for key in ("id", "title", "date", "tags")})
    return rows


@mcp.tool()
def read_note(note_id: str) -> dict:
    """读取一篇笔记的元数据与正文。note_id 必须来自 list_notes。"""
    path = _note_path(note_id)
    if not path.exists():
        raise ToolError(f"笔记不存在：{note_id}；请先调用 list_notes")
    return parse_note(path)


@mcp.tool()
def search_notes(tag: str) -> list[dict]:
    """按标签搜索笔记；标签统一转小写，返回匹配的元数据列表。"""
    target = tag.strip().lower()
    if not target:
        raise ToolError("tag 不能为空")
    rows = [note for note in (parse_note(path) for path in sorted(NOTES_DIR.glob("*.md"))) if target in note["tags"]]
    return [{key: note[key] for key in ("id", "title", "date", "tags")} for note in rows]


@mcp.tool()
def save_report(week: str, content: str) -> dict:
    """把人工确认后的周报写入 reports 目录。week 用 YYYY-MM-DD；拒绝覆盖与无引用内容。"""
    if not WEEK.match(week):
        raise ToolError("week 必须是 YYYY-MM-DD 日期")
    if not content.strip():
        raise ToolError("周报内容不能为空")
    if "[note-" not in content:
        raise ToolError("周报缺少 [note-id] 引用，拒绝保存")
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    target = (REPORTS_DIR / f"week_{week}.md").resolve()
    if not target.is_relative_to(REPORTS_DIR):
        raise ToolError("路径越出 reports 目录")
    if target.exists():
        raise ToolError(f"周报已存在，拒绝覆盖：week_{week}.md")
    target.write_text(content.strip() + "\n", encoding="utf-8")
    return {"week": week, "path": str(target), "saved": True}


@mcp.resource("notes://index")
def notes_index() -> str:
    """全部笔记的元数据索引，JSON 字符串。"""
    rows = [{key: note[key] for key in ("id", "title", "date", "tags")} for note in (parse_note(path) for path in sorted(NOTES_DIR.glob("*.md")))]
    return json.dumps(rows, ensure_ascii=False, indent=2)


@mcp.resource("reports://list")
def reports_list() -> str:
    """已归档周报文件名列表，JSON 字符串。"""
    if not REPORTS_DIR.exists():
        return "[]"
    return json.dumps(sorted(path.name for path in REPORTS_DIR.glob("week_*.md")), ensure_ascii=False)


@mcp.prompt()
def weekly_report_prompt(start: str, end: str) -> str:
    """生成周报任务提示词。start/end 用 YYYY-MM-DD。"""
    return f"""你是周报撰写助手。请按以下顺序工作：

1. 调用 list_notes，筛选 date 在 {start} 到 {end} 之间的笔记。
2. 调用 read_note 读取筛选结果，不要猜测内容。
3. 使用 note-stats 技能统计标签与字数。
4. 每条结论都必须标注来源，格式为 [note-id]。
5. 不确定的结论直接删除，不要编造。
6. 输出标题、日期范围、本周重点、结论清单与下一步。
"""


if __name__ == "__main__":
    mcp.run()
