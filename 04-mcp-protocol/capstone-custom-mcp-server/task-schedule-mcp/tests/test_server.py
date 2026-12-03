from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "server.py"


def test_stdio_roundtrip(tmp_path: Path) -> None:
    env = {**os.environ, "TASK_DATA_DIR": str(tmp_path / "data")}
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER)],
        env=env,
        cwd=str(ROOT),
    )

    async def run() -> tuple[list[str], str, str, str]:
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                tools = await session.list_tools()
                names = sorted(item.name for item in tools.tools)

                created = await session.call_tool("add_task", {"title": "交房租", "priority": "high"})
                created_text = created.content[0].text

                listed = await session.call_tool("list_tasks", {})
                listed_text = listed.content[0].text

                missing = await session.call_tool("complete_task", {"task_id": "nope"})
                missing_text = missing.content[0].text
                return names, created_text, listed_text, missing_text

    names, created_text, listed_text, missing_text = asyncio.run(run())
    assert {"add_task", "list_tasks", "complete_task", "list_events", "add_event", "search"} <= set(names)
    assert "交房租" in created_text
    assert "交房租" in listed_text
    assert "list_tasks" in missing_text


def test_resource_and_prompt_registered() -> None:
    async def run() -> tuple[list[str], list[str]]:
        async with stdio_client(
            StdioServerParameters(command=sys.executable, args=[str(SERVER)], cwd=str(ROOT))
        ) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                resources = await session.list_resources()
                prompts = await session.list_prompts()
                return (
                    sorted(str(item.uri) for item in resources.resources),
                    sorted(item.name for item in prompts.prompts),
                )

    uris, prompts = asyncio.run(run())
    assert "task://all" in uris
    assert "schedule://today" in uris
    assert "daily_plan" in prompts
