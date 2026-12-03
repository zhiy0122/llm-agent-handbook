from __future__ import annotations

import json
import uuid
from datetime import date, datetime
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator


class Priority(str, Enum):
    high = "high"
    medium = "medium"
    low = "low"


class Task(BaseModel):
    id: str
    title: str = Field(min_length=1, max_length=120)
    due: date | None = None
    priority: Priority = Priority.medium
    done: bool = False
    created_at: datetime


class Event(BaseModel):
    id: str
    title: str = Field(min_length=1, max_length=120)
    date: date
    start: str
    end: str
    notes: str = Field(default="", max_length=500)

    @field_validator("start", "end")
    @classmethod
    def valid_time(cls, value: str) -> str:
        try:
            datetime.strptime(value, "%H:%M")
        except ValueError as exc:
            raise ValueError("时间格式必须是 HH:MM，例如 09:30") from exc
        return value

    @model_validator(mode="after")
    def end_after_start(self) -> "Event":
        start = datetime.strptime(self.start, "%H:%M").time()
        end = datetime.strptime(self.end, "%H:%M").time()
        if end <= start:
            raise ValueError("结束时间必须晚于开始时间")
        return self


def _new_id() -> str:
    return uuid.uuid4().hex[:8]


class Store:
    """JSON 文件仓库：只读写 data_dir 下的 tasks.json / events.json。"""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.tasks_path = data_dir / "tasks.json"
        self.events_path = data_dir / "events.json"

    def _read(self, path: Path) -> list[dict]:
        if not path.exists():
            return []
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path.name} 不是合法 JSON：第 {exc.lineno} 行 {exc.msg}") from exc
        if not isinstance(raw, list):
            raise ValueError(f"{path.name} 顶层必须是数组")
        return raw

    def _write(self, path: Path, rows: list[dict]) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(path)

    def list_tasks(self, include_done: bool = False) -> list[Task]:
        rows = [Task.model_validate(item) for item in self._read(self.tasks_path)]
        if not include_done:
            rows = [item for item in rows if not item.done]
        return sorted(rows, key=lambda item: (item.done, item.due or date.max, item.created_at))

    def add_task(self, title: str, due: str | None = None, priority: Priority = Priority.medium) -> Task:
        try:
            task = Task(
                id=_new_id(),
                title=title.strip(),
                due=date.fromisoformat(due) if due else None,
                priority=priority,
                created_at=datetime.now(),
            )
        except (ValidationError, ValueError) as exc:
            raise ValueError(f"任务参数不合法：{exc}。title 必填，due 用 YYYY-MM-DD") from exc

        rows = self._read(self.tasks_path)
        rows.append(task.model_dump(mode="json"))
        self._write(self.tasks_path, rows)
        return task

    def complete_task(self, task_id: str) -> Task:
        rows = self._read(self.tasks_path)
        for item in rows:
            if item["id"] == task_id:
                item["done"] = True
                self._write(self.tasks_path, rows)
                return Task.model_validate(item)
        raise ValueError(f"未找到任务 {task_id}；先调用 list_tasks 查看可用 id")

    def list_events(self, on_date: str | None = None) -> list[Event]:
        rows = [Event.model_validate(item) for item in self._read(self.events_path)]
        if on_date:
            try:
                target = date.fromisoformat(on_date)
            except ValueError as exc:
                raise ValueError("on_date 必须是 YYYY-MM-DD，例如 2026-12-03") from exc
            rows = [item for item in rows if item.date == target]
        return sorted(rows, key=lambda item: (item.date, datetime.strptime(item.start, "%H:%M").time()))

    def add_event(self, title: str, on_date: str, start: str, end: str, notes: str = "") -> Event:
        try:
            event = Event(
                id=_new_id(),
                title=title.strip(),
                date=date.fromisoformat(on_date),
                start=start,
                end=end,
                notes=notes,
            )
        except (ValidationError, ValueError) as exc:
            raise ValueError(f"日程参数不合法：{exc}。日期用 YYYY-MM-DD，时间用 HH:MM") from exc

        rows = self._read(self.events_path)
        rows.append(event.model_dump(mode="json"))
        self._write(self.events_path, rows)
        return event

    def search(self, query: str) -> dict[str, list]:
        keyword = query.strip().lower()
        if not keyword:
            raise ValueError("query 不能为空")
        tasks = [
            item
            for item in self.list_tasks(include_done=True)
            if keyword in item.title.lower()
        ]
        events = [
            item
            for item in self.list_events()
            if keyword in item.title.lower() or keyword in item.notes.lower()
        ]
        return {"tasks": tasks, "events": events}
