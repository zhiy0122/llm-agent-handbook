from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from models import RecordUpdate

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


def _params(cards_file: Path, records_file: Path) -> StdioServerParameters:
    return StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER)],
        env={
            **os.environ,
            "QUIZ_CARDS_FILE": str(cards_file),
            "QUIZ_RECORDS_FILE": str(records_file),
        },
        cwd=str(ROOT),
    )


def retrieve_due_cards(
    today: str,
    limit: int,
    cards_file: Path,
    records_file: Path,
) -> list[dict]:
    async def run() -> list[dict]:
        async with stdio_client(_params(cards_file, records_file)) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                rows = _payload(
                    await session.call_tool("due_cards", {"today": today, "include_new": True})
                )
                return rows[:limit]

    return asyncio.run(run())


def apply_record_updates(
    updates: list[RecordUpdate],
    cards_file: Path,
    records_file: Path,
) -> list[dict]:
    async def run() -> list[dict]:
        async with stdio_client(_params(cards_file, records_file)) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                saved: list[dict] = []
                for update in updates:
                    result = _payload(
                        await session.call_tool(
                            "update_record",
                            {
                                "card_id": update.card_id,
                                "mastery": update.mastery,
                                "streak": update.streak,
                                "quality": update.quality,
                                "last_review": update.last_review,
                                "next_review": update.next_review,
                                "attempts": update.attempts,
                                "status": update.status,
                            },
                        )
                    )
                    saved.append(result)
                return saved

    return asyncio.run(run())
