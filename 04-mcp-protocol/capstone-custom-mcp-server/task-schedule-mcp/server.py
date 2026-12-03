from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from store import Event, Priority, Store, Task

DATA_DIR = Path(os.environ.get("TASK_DATA_DIR", Path(__file__).resolve().parent / "data"))
store = Store(DATA_DIR)

mcp = MCPServer(
    "task-schedule",
    version="0.1.0",
    instructions=(
        "本地待办与日程管理。所有数据保存在 data/ 目录，不会联网。"
        "修改前先用 list_tasks / list_events 确认 id；不要猜测 id。"
    ),
)


@mcp.tool()
def list_tasks(include_done: bool = False) -> list[Task]:
    """列出待办任务。默认只返回未完成的；include_done=True 时包含已完成。"""
    try:
        return store.list_tasks(include_done=include_done)
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool()
def add_task(title: str, due: str | None = None, priority: Priority = Priority.medium) -> Task:
    """新增一条待办。title 必填；due 用 YYYY-MM-DD；priority 取 high/medium/low。"""
    try:
        return store.add_task(title=title, due=due, priority=priority)
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool()
def complete_task(task_id: str) -> Task:
    """把指定 id 的待办标记为完成。id 必须来自 list_tasks 的返回结果。"""
    try:
        return store.complete_task(task_id)
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool()
def list_events(on_date: str | None = None) -> list[Event]:
    """列出日程。on_date 用 YYYY-MM-DD；不传则返回全部日程。"""
    try:
        return store.list_events(on_date=on_date)
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool()
def add_event(title: str, on_date: str, start: str, end: str, notes: str = "") -> Event:
    """新增日程。日期 YYYY-MM-DD，时间 HH:MM，end 必须晚于 start。"""
    try:
        return store.add_event(title=title, on_date=on_date, start=start, end=end, notes=notes)
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool()
def search(query: str) -> dict:
    """在待办标题与日程标题/备注中搜索关键词，返回匹配的 tasks 与 events。"""
    try:
        return store.search(query)
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


@mcp.resource("task://all")
def all_tasks() -> str:
    """全部待办（含已完成）的 JSON 快照。"""
    rows = [item.model_dump(mode="json") for item in store.list_tasks(include_done=True)]
    return json.dumps(rows, ensure_ascii=False, indent=2)


@mcp.resource("schedule://today")
def today_events() -> str:
    """今天的日程，JSON 数组。"""
    rows = [item.model_dump(mode="json") for item in store.list_events(on_date=date.today().isoformat())]
    return json.dumps(rows, ensure_ascii=False, indent=2)


@mcp.prompt()
def daily_plan(focus: str = "") -> str:
    """生成一份今日计划提示词。focus 可选，用来指定今天最重要的方向。"""
    today = date.today().isoformat()
    return f"""你是我的日程助理。请基于以下数据生成 {today} 的计划：

1. 先调用 list_tasks，只看未完成任务。
2. 再调用 list_events，参数 on_date="{today}"。
3. 按「必须今天完成 / 可以顺延 / 固定日程」三组输出。
4. 今天的重点：{focus or "未指定，请按截止时间排序"}。
5. 不要编造不存在的任务或日程；缺失信息写「未安排」。
"""


if __name__ == "__main__":
    mcp.run()
