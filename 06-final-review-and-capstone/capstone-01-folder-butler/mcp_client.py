from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from models import ArchiveAction

ROOT = Path(__file__).resolve().parent
SERVER = ROOT / "server" / "server.py"


async def _archive_actions(
    sandbox: Path, actions: list[ArchiveAction]
) -> tuple[list[str], list[dict]]:
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER)],
        env={**os.environ, "FOLDER_BUTLER_SANDBOX": str(sandbox)},
        cwd=str(ROOT),
    )
    moved: list[str] = []
    failures: list[dict] = []
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            for action in actions:
                result = await session.call_tool(
                    "archive_file",
                    {"source": action.source, "target": action.target},
                )
                if getattr(result, "is_error", False):
                    text = " ".join(
                        item.text for item in result.content if getattr(item, "text", "")
                    )
                    failures.append({"source": action.source, "error": text[:160]})
                    continue
                moved.append(action.target)
    return moved, failures


def archive_via_mcp(
    sandbox: Path, actions: list[ArchiveAction]
) -> tuple[list[str], list[dict]]:
    """通过 stdio 调用 MCP Server 执行归档，返回已移动目标与失败列表。"""
    return asyncio.run(_archive_actions(sandbox, actions))
