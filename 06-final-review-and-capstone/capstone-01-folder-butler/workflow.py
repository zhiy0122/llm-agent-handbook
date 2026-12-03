from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable

from pydantic import ValidationError

from evaluator import evaluate_plan
from guardrails import GuardrailError
from mcp_client import archive_via_mcp
from models import ArchiveAction, FileInfo, NameAudit, RunResult
from planner import build_plan
from router import route_files

ROOT = Path(__file__).resolve().parent
DEFAULT_ROOT = ROOT / "sample_data"
DEFAULT_OUT = ROOT / "traces"
AUDIT_SCRIPT = ROOT / "skills" / "folder-naming-auditor" / "scripts" / "audit_names.py"


def run_audit(root: Path) -> list[NameAudit]:
    process = subprocess.run(
        [sys.executable, str(AUDIT_SCRIPT), "--root", str(root), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    if process.returncode != 0:
        raise RuntimeError(process.stderr.strip() or "命名审计脚本执行失败")
    rows = json.loads(process.stdout)
    return [NameAudit.model_validate(row) for row in rows]


def _write_trace(path: Path, events: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(item, ensure_ascii=False) for item in events) + "\n",
        encoding="utf-8",
    )


def run_workflow(
    root: Path,
    *,
    apply: bool = False,
    confirmer: Callable[[ArchiveAction], bool] | None = None,
    out_dir: Path | None = None,
) -> RunResult:
    root = root.resolve()
    if not root.is_dir():
        raise GuardrailError(f"沙盒目录不存在：{root}")

    started = time.monotonic()
    files = [FileInfo.model_validate(row) for row in route_files(root)]
    audits = run_audit(root)
    plan = build_plan(root, files, audits)
    evaluation = evaluate_plan(root, plan)

    events: list[dict] = [
        {"stage": "scan", "root": str(root), "files": len(files), "elapsed_ms": 0.0},
        {
            "stage": "audit",
            "issues": sum(1 for item in audits if item.issues),
            "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
        },
        {
            "stage": "plan",
            "actions": len(plan.actions),
            "skipped": len(plan.skipped),
            "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
        },
        {
            "stage": "evaluation",
            "scores": evaluation.scores,
            "passed": evaluation.passed,
            "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
        },
    ]

    applied: list[str] = []
    status: str
    if not apply:
        status = "planned"
        events.append({"stage": "human_gate", "status": "skipped_dry_run"})
    elif not evaluation.passed:
        status = "blocked"
        events.append(
            {"stage": "human_gate", "status": "blocked", "feedback": evaluation.feedback}
        )
    elif not plan.actions:
        status = "nothing_to_do"
        events.append({"stage": "human_gate", "status": "nothing_to_do"})
    else:
        callback = confirmer or (lambda action: False)
        approved = [action for action in plan.actions if callback(action)]
        rejected = len(plan.actions) - len(approved)
        events.append(
            {
                "stage": "human_gate",
                "status": "confirmed" if approved else "rejected",
                "approved": len(approved),
                "rejected": rejected,
            }
        )
        if approved:
            applied, failures = archive_via_mcp(root, approved)
            if failures:
                status = "partial"
                events.append(
                    {
                        "stage": "apply",
                        "moved": len(applied),
                        "failed": len(failures),
                        "failures": failures,
                    }
                )
            else:
                status = "applied" if not rejected else "partial"
                events.append({"stage": "apply", "moved": len(applied)})
        else:
            status = "pending_confirmation"

    trace_path = (out_dir or DEFAULT_OUT) / "run.jsonl"
    events.append(
        {
            "stage": "done",
            "status": status,
            "applied": len(applied),
            "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
        }
    )
    _write_trace(trace_path, events)

    return RunResult(
        root=str(root),
        plan=plan,
        evaluation=evaluation,
        status=status,  # type: ignore[arg-type]
        applied=applied,
        trace_path=str(trace_path),
    )


def _interactive_confirmer(action: ArchiveAction) -> bool:
    answer = input(
        f"归档 {action.source} -> {action.target}\n"
        f"  原因：{action.reason}\n  确认？(y/N) "
    )
    return answer.strip().lower() in {"y", "yes"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="沙盒文件夹体检与归档管家")
    parser.add_argument("--root", default=str(DEFAULT_ROOT), help="沙盒目录，默认 sample_data")
    parser.add_argument("--apply", action="store_true", help="确认后通过 MCP 执行归档")
    parser.add_argument("--yes", action="store_true", help="非交互自动确认（仅限沙盒演示）")
    parser.add_argument("--json", action="store_true", help="输出 JSON 结果")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Trace 输出目录")
    args = parser.parse_args(argv)

    if args.yes and not args.apply:
        parser.error("--yes 只能与 --apply 一起使用")
    if args.apply and not args.yes and not sys.stdin.isatty():
        parser.error("非交互环境执行 --apply 必须显式加 --yes")

    confirmer = (lambda action: True) if args.yes else _interactive_confirmer
    try:
        result = run_workflow(
            Path(args.root),
            apply=args.apply,
            confirmer=confirmer,
            out_dir=Path(args.out),
        )
    except (GuardrailError, RuntimeError, ValidationError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2

    if args.json:
        print(result.model_dump_json(indent=2))
        return 1 if result.status == "blocked" else 0

    print(f"{'源文件':<34}{'分类':<10}{'目标':<50}原因")
    for action in result.plan.actions:
        print(f"{action.source:<34}{action.category:<10}{action.target:<50}{action.reason}")
    for item in result.plan.skipped:
        print(f"{item.path:<36}{'跳过':<10}{'-':<40}{item.reason}")

    print(
        f"\n评估：{result.evaluation.total}/10 "
        f"scores={result.evaluation.scores} passed={result.evaluation.passed}"
    )
    print(f"状态：{result.status}；已归档：{len(result.applied)}；Trace：{result.trace_path}")
    if result.evaluation.feedback:
        print("反馈：" + "；".join(result.evaluation.feedback))
    return 1 if result.status == "blocked" else 0


if __name__ == "__main__":
    raise SystemExit(main())
