from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

ROOT = Path(__file__).resolve().parent
SERVER = ROOT / "server" / "server.py"


def _payload(result: Any) -> Any:
    if getattr(result, "is_error", False):
        text = " ".join(item.text for item in result.content if getattr(item, "text", ""))
        raise RuntimeError(text or "MCP 工具调用失败")
    structured = getattr(result, "structured_content", None)
    if isinstance(structured, dict) and "result" in structured:
        return structured["result"]
    text = "\n".join(item.text for item in result.content if getattr(item, "text", ""))
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


def _params(notes_dir: Path, reports_dir: Path) -> StdioServerParameters:
    return StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER)],
        env={
            **os.environ,
            "NOTES_REPORTER_NOTES_DIR": str(notes_dir),
            "NOTES_REPORTER_REPORTS_DIR": str(reports_dir),
        },
        cwd=str(ROOT),
    )


def list_notes(notes_dir: Path, reports_dir: Path) -> list[dict]:
    async def run() -> list[dict]:
        async with stdio_client(_params(notes_dir, reports_dir)) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                return _payload(await session.call_tool("list_notes", {}))

    return asyncio.run(run())


def retrieve_notes(notes_dir: Path, reports_dir: Path) -> list[dict]:
    """列出并读取全部笔记；正文来自 read_note，不猜内容。"""

    async def run() -> list[dict]:
        async with stdio_client(_params(notes_dir, reports_dir)) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                rows = _payload(await session.call_tool("list_notes", {}))
                notes: list[dict] = []
                for row in rows:
                    note = _payload(await session.call_tool("read_note", {"note_id": row["id"]}))
                    notes.append(note)
                return notes

    return asyncio.run(run())


def save_report(week: str, content: str, notes_dir: Path, reports_dir: Path) -> dict:
    async def run() -> dict:
        async with stdio_client(_params(notes_dir, reports_dir)) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                return _payload(
                    await session.call_tool("save_report", {"week": week, "content": content})
                )

    return asyncio.run(run())
