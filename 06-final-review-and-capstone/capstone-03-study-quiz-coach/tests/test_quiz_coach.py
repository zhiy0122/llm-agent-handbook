from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
from pathlib import Path

import pytest
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evaluator import evaluate_explanation, quality_from_evaluation
from models import Card
from workflow import main, run_workflow

SERVER = ROOT / "server" / "server.py"
SKILL = ROOT / "skills" / "ebbinghaus-planner" / "scripts" / "next_review.py"


def sample_copy(tmp_path: Path) -> tuple[Path, Path, Path]:
    cards = tmp_path / "cards.json"
    records = tmp_path / "records.json"
    responses = tmp_path / "responses.json"
    shutil.copy(ROOT / "sample_data/cards.json", cards)
    shutil.copy(ROOT / "sample_data/records.json", records)
    shutil.copy(ROOT / "sample_data/responses.json", responses)
    return cards, records, responses


def call_tool(cards: Path, records: Path, name: str, arguments: dict) -> tuple[bool, str]:
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER)],
        env={
            **os.environ,
            "QUIZ_CARDS_FILE": str(cards),
            "QUIZ_RECORDS_FILE": str(records),
        },
        cwd=str(ROOT),
    )

    async def run() -> tuple[bool, str]:
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(name, arguments)
                text = "\n".join(item.text for item in result.content if getattr(item, "text", ""))
                return bool(getattr(result, "is_error", False)), text

    return asyncio.run(run())


def run_skill(arguments: list[str]) -> int:
    import subprocess

    return subprocess.run(
        [sys.executable, str(SKILL), *arguments],
        capture_output=True,
        text=True,
        check=False,
    ).returncode


def test_interval_poor_is_one_day() -> None:
    import subprocess

    process = subprocess.run(
        [sys.executable, str(SKILL), "--last", "2026-12-04", "--quality", "poor", "--streak", "5", "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(process.stdout)
    assert payload["interval_days"] == 1
    assert payload["next_review"] == "2026-12-05"


def test_interval_good_with_streak() -> None:
    import subprocess

    process = subprocess.run(
        [sys.executable, str(SKILL), "--last", "2026-12-04", "--quality", "good", "--streak", "3", "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(process.stdout)
    assert payload["interval_days"] == 10
    assert payload["next_review"] == "2026-12-14"


def test_interval_rejects_bad_date() -> None:
    assert run_skill(["--last", "2026/12/04", "--quality", "good"]) == 2


def test_evaluator_rejects_vague_answer() -> None:
    card = Card.model_validate(
        {
            "id": "card-001",
            "topic": "边界",
            "question": "Workflow 与 Agent？",
            "answer_keywords": ["workflow", "agent", "path", "enumerate"],
            "difficulty": "medium",
        }
    )
    result = evaluate_explanation(card, "I don't really know, it's pretty much just depending on mood.")
    assert result.scores["coverage"] == 0
    assert result.scores["focus"] == 0
    assert result.passed is False


def test_evaluator_accepts_complete_answer() -> None:
    card = Card.model_validate(
        {
            "id": "card-001",
            "topic": "边界",
            "question": "Workflow 与 Agent？",
            "answer_keywords": ["workflow", "agent", "path", "enumerate"],
            "difficulty": "medium",
        }
    )
    text = "Use a fixed Workflow for tasks whose path can be enumerated; only use an autonomous Agent when the path must be explored."
    result = evaluate_explanation(card, text)
    assert result.scores["coverage"] == 10
    assert result.passed is True
    assert quality_from_evaluation(result.total) in {"good", "excellent"}


def test_server_lists_cards(tmp_path: Path) -> None:
    cards, records, _ = sample_copy(tmp_path)
    failed, text = call_tool(cards, records, "list_cards", {})
    assert failed is False
    assert "card-001" in text


def test_server_due_cards(tmp_path: Path) -> None:
    cards, records, _ = sample_copy(tmp_path)
    failed, text = call_tool(cards, records, "due_cards", {"today": "2026-12-04"})
    assert failed is False
    assert "card-001" in text
    assert "card-006" in text
    assert "card-004" not in text


def test_server_rejects_unknown_card(tmp_path: Path) -> None:
    cards, records, _ = sample_copy(tmp_path)
    failed, text = call_tool(
        cards,
        records,
        "update_record",
        {
            "card_id": "card-999",
            "mastery": 50,
            "streak": 0,
            "quality": "fair",
            "last_review": "2026-12-04",
            "next_review": "2026-12-07",
            "attempts": 1,
            "status": "learning",
        },
    )
    assert failed is True
    assert "card-999" in text


def test_server_updates_record(tmp_path: Path) -> None:
    cards, records, _ = sample_copy(tmp_path)
    failed, text = call_tool(
        cards,
        records,
        "update_record",
        {
            "card_id": "card-001",
            "mastery": 60,
            "streak": 1,
            "quality": "good",
            "last_review": "2026-12-04",
            "next_review": "2026-12-11",
            "attempts": 2,
            "status": "learning",
        },
    )
    assert failed is False
    rows = json.loads(records.read_text(encoding="utf-8"))
    row = next(item for item in rows if item["card_id"] == "card-001")
    assert row["mastery"] == 60
    assert row["next_review"] == "2026-12-11"


def test_workflow_dry_run_does_not_update_records(tmp_path: Path) -> None:
    cards, records, responses = sample_copy(tmp_path)
    before = records.read_text(encoding="utf-8")
    result = run_workflow(cards, records, responses, apply=False, out_dir=tmp_path / "traces")
    assert result.status == "planned"
    assert records.read_text(encoding="utf-8") == before
    assert len(result.cards) == 4


def test_workflow_uses_followup_for_weak_answer(tmp_path: Path) -> None:
    cards, records, responses = sample_copy(tmp_path)
    result = run_workflow(cards, records, responses, apply=False, out_dir=tmp_path / "traces")
    by_id = {item.card_id: item for item in result.cards}
    assert len(by_id["card-001"].rounds) == 2
    assert by_id["card-001"].rounds[0].evaluation.passed is False
    assert by_id["card-001"].rounds[1].evaluation.passed is True


def test_rejected_confirmation_does_not_update(tmp_path: Path) -> None:
    cards, records, responses = sample_copy(tmp_path)
    before = records.read_text(encoding="utf-8")
    result = run_workflow(
        cards,
        records,
        responses,
        apply=True,
        confirmer=lambda sessions: False,
        out_dir=tmp_path / "traces",
    )
    assert result.status == "pending_confirmation"
    assert records.read_text(encoding="utf-8") == before


def test_apply_updates_memory(tmp_path: Path) -> None:
    cards, records, responses = sample_copy(tmp_path)
    result = run_workflow(
        cards,
        records,
        responses,
        apply=True,
        confirmer=lambda sessions: True,
        out_dir=tmp_path / "traces",
    )
    assert result.status == "applied"
    assert set(result.applied) == {"card-001", "card-002", "card-003", "card-006"}
    rows = json.loads(records.read_text(encoding="utf-8"))
    by_id = {item["card_id"]: item for item in rows}
    assert by_id["card-002"]["status"] == "mastered"
    assert by_id["card-006"]["attempts"] == 1


def test_cli_dry_run(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    cards, records, responses = sample_copy(tmp_path)
    code = main(
        [
            "--cards",
            str(cards),
            "--records",
            str(records),
            "--responses",
            str(responses),
            "--out",
            str(tmp_path / "traces"),
        ]
    )
    out = capsys.readouterr().out
    assert code == 0
    assert "状态：planned" in out
    assert "card-001" in out


def test_evals_script_passes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    sys.path.insert(0, str(ROOT / "evals"))
    import run_evals

    assert run_evals.main(tmp_path) == 0
    assert "4/4" in capsys.readouterr().out
