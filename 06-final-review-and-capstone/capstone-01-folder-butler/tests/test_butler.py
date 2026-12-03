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

from guardrails import GuardrailError, check_source, check_target
from models import ArchiveAction
from router import classify
from workflow import main, run_workflow

AUDIT = ROOT / "skills" / "folder-naming-auditor" / "scripts" / "audit_names.py"
SERVER = ROOT / "server" / "server.py"


def sample_copy(tmp_path: Path) -> Path:
    target = tmp_path / "sandbox"
    shutil.copytree(ROOT / "sample_data", target)
    return target


def run_audit(root: Path) -> list[dict]:
    import subprocess

    process = subprocess.run(
        [sys.executable, str(AUDIT), "--root", str(root), "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(process.stdout)


def call_tool(sandbox: Path, name: str, arguments: dict) -> tuple[bool, str]:
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER)],
        env={**os.environ, "FOLDER_BUTLER_SANDBOX": str(sandbox)},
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


def test_classify_known_and_unknown() -> None:
    assert classify("notes.md") == "docs"
    assert classify("photo.JPG") == "images"
    assert classify("backup.tar.gz") == "archives"
    assert classify("script.py") == "code"
    assert classify("table.csv") == "data"
    assert classify("mystery.xyz") == "other"


def test_audit_flags_messy_names(tmp_path: Path) -> None:
    (tmp_path / "Bad Name.TXT").write_text("x", encoding="utf-8")
    rows = run_audit(tmp_path)
    assert rows[0]["issues"]
    assert rows[0]["suggested"] == "bad_name.txt"


def test_audit_accepts_clean_name(tmp_path: Path) -> None:
    (tmp_path / "notes.md").write_text("x", encoding="utf-8")
    rows = run_audit(tmp_path)
    assert rows[0]["issues"] == []


def test_guardrail_rejects_traversal(tmp_path: Path) -> None:
    with pytest.raises(GuardrailError):
        check_source(tmp_path, "../outside.txt")
    with pytest.raises(GuardrailError):
        check_target(tmp_path, "archive/../outside.txt")


def test_dry_run_does_not_move(tmp_path: Path) -> None:
    sandbox = sample_copy(tmp_path)
    before = sorted(path.relative_to(sandbox).as_posix() for path in sandbox.rglob("*") if path.is_file())
    result = run_workflow(sandbox, apply=False, out_dir=tmp_path / "traces")
    after = sorted(path.relative_to(sandbox).as_posix() for path in sandbox.rglob("*") if path.is_file())
    assert result.status == "planned"
    assert result.evaluation.passed is True
    assert before == after


def test_rejected_confirmation_does_not_move(tmp_path: Path) -> None:
    sandbox = sample_copy(tmp_path)
    result = run_workflow(
        sandbox,
        apply=True,
        confirmer=lambda action: False,
        out_dir=tmp_path / "traces",
    )
    assert result.status == "pending_confirmation"
    assert result.applied == []


def test_apply_moves_into_archive(tmp_path: Path) -> None:
    sandbox = sample_copy(tmp_path)
    result = run_workflow(
        sandbox,
        apply=True,
        confirmer=lambda action: True,
        out_dir=tmp_path / "traces",
    )
    assert result.status == "applied"
    assert len(result.applied) == len(result.plan.actions)
    for action in result.plan.actions:
        assert (sandbox / action.target).exists()
        assert not (sandbox / action.source).exists()


def test_partial_confirmation_moves_only_approved(tmp_path: Path) -> None:
    sandbox = sample_copy(tmp_path)
    seen: list[str] = []

    def confirm(action) -> bool:
        seen.append(action.source)
        return len(seen) % 2 == 1

    result = run_workflow(
        sandbox,
        apply=True,
        confirmer=confirm,
        out_dir=tmp_path / "traces",
    )
    assert result.status == "partial"
    assert len(result.applied) == 5
    assert len(seen) == 9


def test_second_run_is_idempotent(tmp_path: Path) -> None:
    sandbox = sample_copy(tmp_path)
    run_workflow(sandbox, apply=True, confirmer=lambda action: True, out_dir=tmp_path / "traces")
    result = run_workflow(
        sandbox,
        apply=True,
        confirmer=lambda action: True,
        out_dir=tmp_path / "traces",
    )
    assert result.status == "nothing_to_do"
    assert result.plan.actions == []
    assert result.plan.skipped == []


def test_server_lists_files(tmp_path: Path) -> None:
    sandbox = sample_copy(tmp_path)
    failed, text = call_tool(sandbox, "list_sandbox_files", {})
    assert failed is False
    assert "notes.md" in text


def test_server_archives_file(tmp_path: Path) -> None:
    sandbox = sample_copy(tmp_path)
    failed, text = call_tool(
        sandbox,
        "archive_file",
        {"source": "notes.md", "target": "archive/docs/notes.md"},
    )
    assert failed is False
    assert "moved" in text
    assert (sandbox / "archive/docs/notes.md").exists()


def test_server_rejects_overwrite(tmp_path: Path) -> None:
    sandbox = sample_copy(tmp_path)
    (sandbox / "archive/docs").mkdir(parents=True)
    (sandbox / "archive/docs/notes.md").write_text("existing", encoding="utf-8")
    failed, text = call_tool(
        sandbox,
        "archive_file",
        {"source": "notes.md", "target": "archive/docs/notes.md"},
    )
    assert failed is True
    assert "覆盖" in text


def test_server_rejects_outside_source(tmp_path: Path) -> None:
    sandbox = sample_copy(tmp_path)
    failed, text = call_tool(
        sandbox,
        "archive_file",
        {"source": "../outside.txt", "target": "archive/docs/outside.txt"},
    )
    assert failed is True
    assert ".." in text


def test_cli_dry_run(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    sandbox = sample_copy(tmp_path)
    code = main(["--root", str(sandbox), "--out", str(tmp_path / "traces")])
    out = capsys.readouterr().out
    assert code == 0
    assert "状态：planned" in out


def test_evals_script_passes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    sys.path.insert(0, str(ROOT / "evals"))
    import run_evals

    assert run_evals.main(tmp_path) == 0
    assert "3/3" in capsys.readouterr().out
