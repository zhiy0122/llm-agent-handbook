from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable

from pydantic import ValidationError

from evaluator import evaluate_draft
from generator import build_draft, render_report
from mcp_client import retrieve_notes, save_report
from models import Conclusion, Evaluation, Note, NoteStats, ReportDraft, RunResult

ROOT = Path(__file__).resolve().parent
DEFAULT_NOTES = ROOT / "sample_data" / "notes"
DEFAULT_REPORTS = ROOT / "sample_data" / "reports"
DEFAULT_OUT = ROOT / "traces"
STATS_SCRIPT = ROOT / "skills" / "note-stats" / "scripts" / "stats.py"
DEFAULT_START = "2026-11-30"
DEFAULT_END = "2026-12-06"
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def run_stats(notes_dir: Path) -> tuple[list[NoteStats], dict[str, int]]:
    process = subprocess.run(
        [sys.executable, str(STATS_SCRIPT), "--root", str(notes_dir), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    if process.returncode != 0:
        raise RuntimeError(process.stderr.strip() or "统计脚本执行失败")
    payload = json.loads(process.stdout)
    stats = [NoteStats.model_validate(item) for item in payload["notes"]]
    return stats, payload["tag_counts"]


def filter_week(notes: list[Note], start: str, end: str) -> list[Note]:
    return [note for note in notes if start <= note.date <= end]


def week_tag_counts(stats: list[NoteStats]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in stats:
        for tag in item.tags:
            counts[tag] = counts.get(tag, 0) + 1
    return counts


def _write_trace(path: Path, events: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(item, ensure_ascii=False) for item in events) + "\n",
        encoding="utf-8",
    )


def _confirm_text(report: ReportDraft) -> str:
    top_tags = "、".join(f"{tag}（{count}）" for tag, count in report.tag_counts.items())
    return (
        f"{report.title}\n"
        f"笔记：{len(report.summaries)} 篇；结论：{len(report.conclusions)} 条\n"
        f"关注点：{top_tags or '无'}\n"
        "确认归档这份周报？(y/N) "
    )


def run_workflow(
    notes_dir: Path,
    reports_dir: Path,
    *,
    start: str = DEFAULT_START,
    end: str = DEFAULT_END,
    apply: bool = False,
    confirmer: Callable[[ReportDraft], bool] | None = None,
    out_dir: Path | None = None,
) -> RunResult:
    if not DATE.match(start) or not DATE.match(end) or start > end:
        raise ValueError("日期必须是 YYYY-MM-DD，且 start 不能晚于 end")

    started = time.monotonic()
    all_notes = [Note.model_validate(item) for item in retrieve_notes(notes_dir, reports_dir)]
    notes = filter_week(all_notes, start, end)
    all_stats, _ = run_stats(notes_dir)
    stats = [item for item in all_stats if item.id in {note.id for note in notes}]
    tag_counts = week_tag_counts(stats)

    report = build_draft(
        notes,
        stats,
        tag_counts,
        start=start,
        end=end,
        round_no=1,
        include_unsupported=True,
    )
    evaluation: Evaluation = evaluate_draft(notes, stats, report)

    events: list[dict] = [
        {
            "stage": "retrieve",
            "notes": len(all_notes),
            "week_notes": len(notes),
            "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
        },
        {
            "stage": "stats",
            "stats": len(stats),
            "tags": len(tag_counts),
            "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
        },
        {
            "stage": "draft",
            "round": report.round_no,
            "conclusions": len(report.conclusions),
            "score": evaluation.total,
            "passed": evaluation.passed,
            "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
        },
    ]

    if not evaluation.passed:
        events.append(
            {
                "stage": "optimize",
                "round": 1,
                "feedback": evaluation.feedback,
                "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
            }
        )
        report = build_draft(
            notes,
            stats,
            tag_counts,
            start=start,
            end=end,
            round_no=2,
            include_unsupported=False,
        )
        evaluation = evaluate_draft(notes, stats, report)
        events.append(
            {
                "stage": "draft",
                "round": report.round_no,
                "conclusions": len(report.conclusions),
                "score": evaluation.total,
                "passed": evaluation.passed,
                "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
            }
        )

    content = render_report(report)
    archived_path: str | None = None

    if not evaluation.passed:
        status = "needs_review"
        events.append({"stage": "human_gate", "status": "blocked", "feedback": evaluation.feedback})
    elif not apply:
        status = "drafted"
        events.append({"stage": "human_gate", "status": "skipped_dry_run"})
    else:
        callback = confirmer or (lambda draft: False)
        confirmed = callback(report)
        events.append({"stage": "human_gate", "status": "confirmed" if confirmed else "rejected"})
        if confirmed:
            saved = save_report(end, content, notes_dir, reports_dir)
            archived_path = str(saved.get("path"))
            status = "archived"
            events.append({"stage": "archive", "week": end, "path": archived_path})
        else:
            status = "pending_confirmation"

    trace_path = (out_dir or DEFAULT_OUT) / "run.jsonl"
    events.append(
        {
            "stage": "done",
            "status": status,
            "rounds": report.round_no,
            "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
        }
    )
    _write_trace(trace_path, events)

    return RunResult(
        start=start,
        end=end,
        report=report,
        content=content,
        evaluation=evaluation,
        status=status,  # type: ignore[arg-type]
        archived_path=archived_path,
        trace_path=str(trace_path),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="本地笔记周报生成与归档流水线")
    parser.add_argument("--start", default=DEFAULT_START)
    parser.add_argument("--end", default=DEFAULT_END)
    parser.add_argument("--notes", default=str(DEFAULT_NOTES))
    parser.add_argument("--reports", default=str(DEFAULT_REPORTS))
    parser.add_argument("--apply", action="store_true", help="确认后通过 MCP 归档周报")
    parser.add_argument("--yes", action="store_true", help="非交互自动确认（仅限沙盒演示）")
    parser.add_argument("--json", action="store_true", help="输出 JSON 结果")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Trace 输出目录")
    args = parser.parse_args(argv)

    if args.yes and not args.apply:
        parser.error("--yes 只能与 --apply 一起使用")
    if args.apply and not args.yes and not sys.stdin.isatty():
        parser.error("非交互环境执行 --apply 必须显式加 --yes")

    def confirm(report: ReportDraft) -> bool:
        if args.yes:
            return True
        return input(_confirm_text(report)).strip().lower() in {"y", "yes"}

    try:
        result = run_workflow(
            Path(args.notes),
            Path(args.reports),
            start=args.start,
            end=args.end,
            apply=args.apply,
            confirmer=confirm,
            out_dir=Path(args.out),
        )
    except (ValueError, RuntimeError, ValidationError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2

    if args.json:
        print(result.model_dump_json(indent=2))
        return 1 if result.status == "needs_review" else 0

    print(result.content)
    print(
        f"\n评估：{result.evaluation.total}/10 scores={result.evaluation.scores} "
        f"passed={result.evaluation.passed}"
    )
    print(
        f"状态：{result.status}；轮次：{result.report.round_no}；"
        f"归档：{result.archived_path or '未归档'}；Trace：{result.trace_path}"
    )
    if result.evaluation.feedback:
        print("反馈：" + "；".join(result.evaluation.feedback))
    return 1 if result.status == "needs_review" else 0


if __name__ == "__main__":
    raise SystemExit(main())
