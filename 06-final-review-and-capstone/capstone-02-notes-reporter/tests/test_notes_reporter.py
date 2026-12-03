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

from evaluator import evaluate_draft
from generator import build_draft
from models import Note, NoteStats
from workflow import main, run_workflow

SERVER = ROOT / "server" / "server.py"
STATS = ROOT / "skills" / "note-stats" / "scripts" / "stats.py"


def sample_copy(tmp_path: Path) -> tuple[Path, Path]:
    notes = tmp_path / "notes"
    reports = tmp_path / "reports"
    shutil.copytree(ROOT / "sample_data" / "notes", notes)
    reports.mkdir()
    return notes, reports


def call_tool(notes_dir: Path, reports_dir: Path, name: str, arguments: dict) -> tuple[bool, str]:
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER)],
        env={
            **os.environ,
            "NOTES_REPORTER_NOTES_DIR": str(notes_dir),
            "NOTES_REPORTER_REPORTS_DIR": str(reports_dir),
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


def run_stats(notes_dir: Path) -> dict:
    import subprocess

    process = subprocess.run(
        [sys.executable, str(STATS), "--root", str(notes_dir), "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(process.stdout)


def test_stats_covers_all_notes(tmp_path: Path) -> None:
    notes, _ = sample_copy(tmp_path)
    stats = run_stats(notes)
    assert len(stats["notes"]) == 6
    assert stats["tag_counts"]["plan"] == 2
    assert all(item["words"] > 0 for item in stats["notes"])


def test_stats_normalizes_tags(tmp_path: Path) -> None:
    notes, _ = sample_copy(tmp_path)
    (notes / "note-007.md").write_text(
        "---\nid: note-007\ntitle: 临时笔记\ndate: 2026-12-05\ntags: [Agent, WORKFLOW]\n---\n\n- 临时内容。\n",
        encoding="utf-8",
    )
    stats = run_stats(notes)
    row = next(item for item in stats["notes"] if item["id"] == "note-007")
    assert row["tags"] == ["agent", "workflow"]


def test_server_lists_and_reads_notes(tmp_path: Path) -> None:
    notes, reports = sample_copy(tmp_path)
    failed, text = call_tool(notes, reports, "list_notes", {})
    assert failed is False
    assert "note-001" in text

    failed, text = call_tool(notes, reports, "read_note", {"note_id": "note-001"})
    assert failed is False
    assert "路由与评分" in text


def test_server_rejects_invalid_note_id(tmp_path: Path) -> None:
    notes, reports = sample_copy(tmp_path)
    failed, text = call_tool(notes, reports, "read_note", {"note_id": "../secret"})
    assert failed is True
    assert "note_id" in text


def test_server_search_by_tag(tmp_path: Path) -> None:
    notes, reports = sample_copy(tmp_path)
    failed, text = call_tool(notes, reports, "search_notes", {"tag": "MCP"})
    assert failed is False
    assert "note-002" in text
    assert "note-001" not in text


def test_server_saves_report_and_rejects_overwrite(tmp_path: Path) -> None:
    notes, reports = sample_copy(tmp_path)
    content = "# 周报\n\n- 完成 [note-001]\n"
    failed, text = call_tool(
        notes, reports, "save_report", {"week": "2026-12-06", "content": content}
    )
    assert failed is False
    assert (reports / "week_2026-12-06.md").exists()

    failed, text = call_tool(
        notes, reports, "save_report", {"week": "2026-12-06", "content": content}
    )
    assert failed is True
    assert "覆盖" in text


def test_server_rejects_report_without_citation(tmp_path: Path) -> None:
    notes, reports = sample_copy(tmp_path)
    failed, text = call_tool(
        notes, reports, "save_report", {"week": "2026-12-06", "content": "# 没有引用的周报\n"}
    )
    assert failed is True
    assert "[note-" in text


def test_workflow_dry_run_filters_old_note(tmp_path: Path) -> None:
    notes, reports = sample_copy(tmp_path)
    result = run_workflow(notes, reports, apply=False, out_dir=tmp_path / "traces")
    assert result.status == "drafted"
    assert result.report.round_no == 2
    assert len(result.report.summaries) == 5
    assert all(summary.note_id != "note-006" for summary in result.report.summaries)
    assert list(reports.glob("week_*.md")) == []


def test_workflow_dry_run_does_not_write_report(tmp_path: Path) -> None:
    notes, reports = sample_copy(tmp_path)
    run_workflow(notes, reports, apply=False, out_dir=tmp_path / "traces")
    assert list(reports.glob("week_*.md")) == []


def test_evaluator_rejects_unsupported_conclusion(tmp_path: Path) -> None:
    notes, _ = sample_copy(tmp_path)
    stats_payload = run_stats(notes)
    parsed_notes = [
        Note.model_validate(
            {
                "id": item["id"],
                "title": item["title"],
                "date": item["date"],
                "tags": item["tags"],
                "content": (notes / f"{item['id']}.md").read_text(encoding="utf-8").split("---\n")[-1],
            }
        )
        for item in stats_payload["notes"]
        if item["id"] != "note-006"
    ]
    stats = [NoteStats.model_validate(item) for item in stats_payload["notes"] if item["id"] != "note-006"]
    draft = build_draft(
        parsed_notes,
        stats,
        {"agent": 1},
        start="2026-11-30",
        end="2026-12-06",
        round_no=1,
        include_unsupported=True,
    )
    evaluation = evaluate_draft(parsed_notes, stats, draft)
    assert evaluation.scores["grounding"] == 0
    assert evaluation.passed is False


def test_optimizer_removes_unsupported_conclusion(tmp_path: Path) -> None:
    notes, reports = sample_copy(tmp_path)
    result = run_workflow(notes, reports, apply=False, out_dir=tmp_path / "traces")
    assert result.evaluation.passed is True
    assert all("[note-" in conclusion.text for conclusion in result.report.conclusions)
    assert all(conclusion.note_id != "note-999" for conclusion in result.report.conclusions)


def test_rejected_confirmation_does_not_archive(tmp_path: Path) -> None:
    notes, reports = sample_copy(tmp_path)
    result = run_workflow(
        notes,
        reports,
        apply=True,
        confirmer=lambda report: False,
        out_dir=tmp_path / "traces",
    )
    assert result.status == "pending_confirmation"
    assert list(reports.glob("week_*.md")) == []


def test_apply_archives_report(tmp_path: Path) -> None:
    notes, reports = sample_copy(tmp_path)
    result = run_workflow(
        notes,
        reports,
        apply=True,
        confirmer=lambda report: True,
        out_dir=tmp_path / "traces",
    )
    assert result.status == "archived"
    assert result.archived_path is not None
    archived = Path(result.archived_path)
    assert archived.exists()
    assert "[note-001]" in archived.read_text(encoding="utf-8")


def test_evals_script_passes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    sys.path.insert(0, str(ROOT / "evals"))
    import run_evals

    assert run_evals.main(tmp_path) == 0
    assert "3/3" in capsys.readouterr().out


def test_cli_dry_run(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    notes, reports = sample_copy(tmp_path)
    code = main(
        [
            "--notes",
            str(notes),
            "--reports",
            str(reports),
            "--out",
            str(tmp_path / "traces"),
        ]
    )
    out = capsys.readouterr().out
    assert code == 0
    assert "状态：drafted" in out
    assert "个人笔记周报" in out
