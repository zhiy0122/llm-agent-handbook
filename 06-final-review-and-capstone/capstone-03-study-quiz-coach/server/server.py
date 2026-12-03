from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from models import Card, Record, RecordUpdate

PROJECT = Path(__file__).resolve().parents[1]
CARDS_FILE = Path(
    os.environ.get("QUIZ_CARDS_FILE", PROJECT / "sample_data" / "cards.json")
).resolve()
RECORDS_FILE = Path(
    os.environ.get("QUIZ_RECORDS_FILE", PROJECT / "sample_data" / "records.json")
).resolve()


def _load_cards() -> list[Card]:
    rows = json.loads(CARDS_FILE.read_text(encoding="utf-8"))
    return [Card.model_validate(row) for row in rows]


def _load_records() -> list[Record]:
    rows = json.loads(RECORDS_FILE.read_text(encoding="utf-8"))
    return [Record.model_validate(row) for row in rows]


def _save_records(records: list[Record]) -> None:
    payload = [item.model_dump(mode="json") for item in records]
    RECORDS_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


mcp = MCPServer(
    "study-quiz-coach",
    version="0.1.0",
    instructions=(
        "本地错题本与知识卡片记忆服务。工具只读写 cards.json 与 records.json，"
        "update_record 会覆盖同一张卡的掌握度记录；调用前必须已有评估结果和复习日期。"
    ),
)


@mcp.tool()
def list_cards() -> list[Card]:
    """列出全部知识卡片，含题目、关键词、难度与标签。"""
    return _load_cards()


@mcp.tool()
def read_card(card_id: str) -> Card:
    """读取一张知识卡片。card_id 必须来自 list_cards。"""
    for card in _load_cards():
        if card.id == card_id:
            return card
    raise ToolError(f"卡片不存在：{card_id}；请先调用 list_cards")


@mcp.tool()
def list_records() -> list[Record]:
    """列出全部掌握度记录。没有记录的卡片视为新卡片。"""
    return _load_records()


@mcp.tool()
def due_cards(today: str, include_new: bool = True) -> list[dict]:
    """列出今天该复习的卡片；include_new=True 时包含还没有记录的新卡片。"""
    records = {item.card_id: item for item in _load_records()}
    rows: list[dict] = []
    for card in _load_cards():
        record = records.get(card.id)
        if record is None:
            if include_new:
                rows.append({"card": card.model_dump(mode="json"), "record": None})
            continue
        if record.next_review <= today:
            rows.append(
                {
                    "card": card.model_dump(mode="json"),
                    "record": record.model_dump(mode="json"),
                }
            )
    rows.sort(key=lambda item: (item["record"]["mastery"] if item["record"] else -1, item["card"]["id"]))
    return rows


@mcp.tool()
def update_record(
    card_id: str,
    mastery: int,
    streak: int,
    quality: str,
    last_review: str,
    next_review: str,
    attempts: int,
    status: str,
) -> Record:
    """更新一张卡的掌握度记录。参数必须来自评估器与艾宾浩斯技能，不要凭空填写。"""
    card_ids = {card.id for card in _load_cards()}
    if card_id not in card_ids:
        raise ToolError(f"卡片不存在：{card_id}；请先调用 list_cards")
    try:
        update = RecordUpdate.model_validate(
            {
                "card_id": card_id,
                "mastery": mastery,
                "streak": streak,
                "quality": quality,
                "last_review": last_review,
                "next_review": next_review,
                "attempts": attempts,
                "status": status,
            }
        )
    except ValidationError as exc:
        raise ToolError(str(exc)) from exc

    records = _load_records()
    payload = Record(
        card_id=update.card_id,
        mastery=update.mastery,
        streak=update.streak,
        last_review=update.last_review,
        next_review=update.next_review,
        attempts=update.attempts,
        status=update.status,
    )
    replaced = False
    for index, item in enumerate(records):
        if item.card_id == update.card_id:
            records[index] = payload
            replaced = True
            break
    if not replaced:
        records.append(payload)
    _save_records(records)
    return payload


@mcp.resource("cards://all")
def cards_resource() -> str:
    """全部知识卡片的 JSON 快照。"""
    rows = [item.model_dump(mode="json") for item in _load_cards()]
    return json.dumps(rows, ensure_ascii=False, indent=2)


@mcp.resource("records://all")
def records_resource() -> str:
    """全部掌握度记录的 JSON 快照。"""
    rows = [item.model_dump(mode="json") for item in _load_records()]
    return json.dumps(rows, ensure_ascii=False, indent=2)


@mcp.prompt()
def study_session_prompt(today: str, limit: int = 4) -> str:
    """生成一次学习会话的任务提示词。today 用 YYYY-MM-DD。"""
    return f"""你是费曼学习教练。请按以下顺序工作：

1. 调用 due_cards，参数 today="{today}"，取前 {limit} 张最薄弱卡片。
2. 逐张向学习者提问，让 TA 用自己的话复述。
3. 不要先给答案；先听复述，再针对缺口追问。
4. 每轮复述都要按 coverage/clarity/focus 打分。
5. 通过后才计算下次复习时间，并调用 update_record。
6. 不确定的卡片保留 learning 状态，不要伪装成已掌握。
"""


if __name__ == "__main__":
    mcp.run()
