from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable

from pydantic import ValidationError

from evaluator import evaluate_explanation, quality_from_evaluation
from mcp_client import apply_record_updates, retrieve_due_cards
from models import Card, CardSession, ExplanationEvaluation, RecordUpdate, RoundResult, SessionResult

ROOT = Path(__file__).resolve().parent
DEFAULT_CARDS = ROOT / "sample_data" / "cards.json"
DEFAULT_RECORDS = ROOT / "sample_data" / "records.json"
DEFAULT_RESPONSES = ROOT / "sample_data" / "responses.json"
DEFAULT_OUT = ROOT / "traces"
SKILL_SCRIPT = ROOT / "skills" / "ebbinghaus-planner" / "scripts" / "next_review.py"
DEFAULT_TODAY = "2026-12-04"

MASTERY_DELTA = {"excellent": 25, "good": 15, "fair": 5, "poor": -10}


def load_responses(path: Path) -> dict[str, dict]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    return {row["card_id"]: row for row in rows}


def run_interval_skill(today: str, quality: str, streak: int) -> str:
    process = subprocess.run(
        [
            sys.executable,
            str(SKILL_SCRIPT),
            "--last",
            today,
            "--quality",
            quality,
            "--streak",
            str(streak),
            "--json",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if process.returncode != 0:
        raise RuntimeError(process.stderr.strip() or "复习间隔脚本执行失败")
    return str(json.loads(process.stdout)["next_review"])


def _new_record(card_id: str) -> dict:
    return {
        "card_id": card_id,
        "mastery": 0,
        "streak": 0,
        "last_review": "1970-01-01",
        "next_review": "1970-01-01",
        "attempts": 0,
        "status": "new",
    }


def _build_session(
    card: dict,
    record: dict | None,
    response: dict,
    *,
    today: str,
    max_rounds: int,
) -> tuple[CardSession, RecordUpdate]:
    rounds: list[RoundResult] = []
    explanation = response.get("explanation", "")
    evaluation: ExplanationEvaluation = evaluate_explanation(
        Card.model_validate(card), explanation
    )
    rounds.append(
        RoundResult(
            card_id=card["id"],
            round_no=1,
            kind="question",
            explanation=explanation,
            evaluation=evaluation,
        )
    )

    if not evaluation.passed and max_rounds > 1:
        followup = response.get("followup", "")
        evaluation = evaluate_explanation(Card.model_validate(card), followup)
        rounds.append(
            RoundResult(
                card_id=card["id"],
                round_no=2,
                kind="followup",
                explanation=followup,
                evaluation=evaluation,
            )
        )

    quality = quality_from_evaluation(evaluation.total)
    previous = record or _new_record(card["id"])
    mastery = max(0, min(100, previous["mastery"] + MASTERY_DELTA[quality]))
    streak = previous["streak"] + 1 if quality in {"good", "excellent"} else 0
    attempts = previous["attempts"] + 1
    next_review = run_interval_skill(today, quality, streak)
    status = "mastered" if mastery >= 80 and quality in {"good", "excellent"} else "learning"

    session = CardSession(
        card_id=card["id"],
        topic=card["topic"],
        question=card["question"],
        rounds=rounds,
        quality=quality,
        mastery=mastery,
        streak=streak,
        next_review=next_review,
        status=status,
    )
    update = RecordUpdate(
        card_id=card["id"],
        mastery=mastery,
        streak=streak,
        quality=quality,
        last_review=today,
        next_review=next_review,
        attempts=attempts,
        status=status,
    )
    return session, update


def _write_trace(path: Path, events: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(item, ensure_ascii=False) for item in events) + "\n",
        encoding="utf-8",
    )


def run_workflow(
    cards_file: Path,
    records_file: Path,
    responses_file: Path,
    *,
    today: str = DEFAULT_TODAY,
    limit: int = 4,
    apply: bool = False,
    confirmer: Callable[[list[CardSession]], bool] | None = None,
    out_dir: Path | None = None,
) -> SessionResult:
    started = time.monotonic()
    due = retrieve_due_cards(today, limit, cards_file, records_file)
    responses = load_responses(responses_file)
    events: list[dict] = [
        {
            "stage": "select",
            "today": today,
            "due": len(due),
            "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
        }
    ]

    sessions: list[CardSession] = []
    updates: list[RecordUpdate] = []
    for item in due:
        card = item["card"]
        record = item.get("record")
        response = responses.get(card["id"])
        if response is None:
            raise ValueError(f"缺少模拟复述样本：{card['id']}")
        session, update = _build_session(
            card, record, response, today=today, max_rounds=2
        )
        sessions.append(session)
        updates.append(update)
        for round_result in session.rounds:
            events.append(
                {
                    "stage": "round",
                    "card_id": session.card_id,
                    "round": round_result.round_no,
                    "kind": round_result.kind,
                    "score": round_result.evaluation.total,
                    "passed": round_result.evaluation.passed,
                    "explanation_len": len(round_result.explanation),
                    "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
                }
            )
        events.append(
            {
                "stage": "next_review",
                "card_id": session.card_id,
                "quality": session.quality,
                "mastery": session.mastery,
                "next_review": session.next_review,
                "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
            }
        )

    applied: list[str] = []
    if not sessions:
        status = "needs_review"
        events.append({"stage": "human_gate", "status": "no_cards"})
    elif not apply:
        status = "planned"
        events.append({"stage": "human_gate", "status": "skipped_dry_run"})
    else:
        callback = confirmer or (lambda items: False)
        confirmed = callback(sessions)
        events.append({"stage": "human_gate", "status": "confirmed" if confirmed else "rejected"})
        if confirmed:
            saved = apply_record_updates(updates, cards_file, records_file)
            applied = [str(item.get("card_id")) for item in saved]
            status = "applied"
            events.append({"stage": "apply", "updated": len(applied)})
        else:
            status = "pending_confirmation"

    trace_path = (out_dir or DEFAULT_OUT) / "run.jsonl"
    events.append(
        {
            "stage": "done",
            "status": status,
            "cards": len(sessions),
            "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
        }
    )
    _write_trace(trace_path, events)

    return SessionResult(
        today=today,
        cards=sessions,
        status=status,  # type: ignore[arg-type]
        applied=applied,
        trace_path=str(trace_path),
    )


def _confirm_text(sessions: list[CardSession]) -> str:
    qualities = "、".join(item.quality for item in sessions)
    return (
        f"今日复习 {len(sessions)} 张卡片；质量：{qualities}\n"
        "确认把以上掌握度与下次复习时间写入记忆记录？(y/N) "
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="错题本智能出题与费曼复盘教练")
    parser.add_argument("--today", default=DEFAULT_TODAY)
    parser.add_argument("--limit", type=int, default=4)
    parser.add_argument("--cards", default=str(DEFAULT_CARDS))
    parser.add_argument("--records", default=str(DEFAULT_RECORDS))
    parser.add_argument("--responses", default=str(DEFAULT_RESPONSES))
    parser.add_argument("--apply", action="store_true", help="确认后通过 MCP 更新记忆")
    parser.add_argument("--yes", action="store_true", help="非交互自动确认（仅限沙盒演示）")
    parser.add_argument("--json", action="store_true", help="输出 JSON 结果")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Trace 输出目录")
    args = parser.parse_args(argv)

    if args.limit < 1 or args.limit > 10:
        parser.error("--limit 必须在 1~10 之间")
    if args.yes and not args.apply:
        parser.error("--yes 只能与 --apply 一起使用")
    if args.apply and not args.yes and not sys.stdin.isatty():
        parser.error("非交互环境执行 --apply 必须显式加 --yes")

    def confirm(sessions: list[CardSession]) -> bool:
        if args.yes:
            return True
        return input(_confirm_text(sessions)).strip().lower() in {"y", "yes"}

    try:
        result = run_workflow(
            Path(args.cards),
            Path(args.records),
            Path(args.responses),
            today=args.today,
            limit=args.limit,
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

    print(f"{'卡片':<12}{'轮次':>4}  {'质量':<12}{'掌握度':>6}  下次复习")
    for item in result.cards:
        print(
            f"{item.card_id:<12}{len(item.rounds):>4}  {item.quality:<12}"
            f"{item.mastery:>6}  {item.next_review}"
        )
    print(f"\n状态：{result.status}；已更新：{len(result.applied)}；Trace：{result.trace_path}")
    return 1 if result.status == "needs_review" else 0


if __name__ == "__main__":
    raise SystemExit(main())
