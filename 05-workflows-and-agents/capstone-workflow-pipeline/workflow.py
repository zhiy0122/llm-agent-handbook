from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
from pathlib import Path

from pydantic import ValidationError

from evaluator import evaluate
from generator import generate
from guardrails import GuardrailError, check_input, check_output
from models import Request, Result
from router import route

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / "traces"

# 与 models.Request.id 同一套字符集白名单：校验失败的行拿不到这份保证，写 Trace 前要再验一次
SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,40}$")


def _safe_trace_stem(raw_id: str) -> str:
    """把未经 Pydantic 校验的行 id 变成安全的文件名主干，防止路径逃逸。"""
    if SAFE_ID.fullmatch(raw_id):
        return raw_id
    return "rejected-" + hashlib.sha256(raw_id.encode("utf-8")).hexdigest()[:8]


def _write_trace(trace_path: Path, events: list[dict]) -> None:
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    trace_path.write_text(
        "\n".join(json.dumps(item, ensure_ascii=False) for item in events) + "\n",
        encoding="utf-8",
    )


def run_workflow(
    request: Request,
    *,
    dry_run: bool = True,
    approve: bool = False,
    max_rounds: int = 2,
    out_dir: Path | None = None,
) -> Result:
    target_dir = out_dir or DEFAULT_OUT
    target_dir.mkdir(parents=True, exist_ok=True)
    trace_path = target_dir / f"{request.id}.jsonl"

    started = time.monotonic()
    combined = f"{request.text} {request.audience} {' '.join(request.must_keep)}"
    events: list[dict] = [
        {
            "stage": "input_guardrail",
            "status": "pending",
            "input_len": len(combined),
            "input_sha256": hashlib.sha256(combined.encode("utf-8")).hexdigest()[:12],
        }
    ]
    try:
        check_input(combined)
    except GuardrailError as exc:
        events[-1].update(
            status="rejected",
            reason=type(exc).__name__,
            elapsed_ms=round((time.monotonic() - started) * 1000, 1),
        )
        _write_trace(trace_path, events)
        raise
    events[-1]["status"] = "passed"
    events[-1]["elapsed_ms"] = round((time.monotonic() - started) * 1000, 1)

    intent = route(request)
    events.append(
        {
            "stage": "route",
            "intent": intent,
            "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
        }
    )

    draft = None
    evaluation = None
    for round_no in range(1, max_rounds + 1):
        feedback = evaluation.feedback if evaluation is not None else []
        draft = generate(request, intent, round_no=round_no, live=not dry_run, feedback=feedback)
        try:
            check_output(draft.text)
        except GuardrailError as exc:
            events.append(
                {
                    "stage": "output_guardrail",
                    "status": "rejected",
                    "reason": type(exc).__name__,
                    "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
                }
            )
            _write_trace(trace_path, events)
            raise
        evaluation = evaluate(request, draft.text)
        events.append(
            {
                "stage": "generate",
                "round": round_no,
                "generator": draft.generator,
                "score": evaluation.total,
                "passed": evaluation.passed,
                "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
            }
        )
        if evaluation.passed:
            break
        if round_no < max_rounds:
            events.append(
                {
                    "stage": "optimize",
                    "round": round_no,
                    "feedback": evaluation.feedback,
                    "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
                }
            )

    assert draft is not None and evaluation is not None
    if not evaluation.passed:
        status = "needs_review"
    else:
        status = "approved" if approve else "pending_approval"
    events.append(
        {
            "stage": "human_gate",
            "status": status,
            "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
        }
    )

    _write_trace(trace_path, events)

    return Result(
        task_id=request.id,
        route=intent,
        rounds=draft.round,
        draft=draft,
        evaluation=evaluation,
        status=status,
        trace_path=str(trace_path),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="多风格文章审校与改写流水线")
    parser.add_argument("--input", default=str(ROOT / "sample_data" / "requests.json"))
    parser.add_argument("--live", action="store_true", help="真实调用 OpenAI 兼容接口（默认离线）")
    parser.add_argument("--dry-run", action="store_true", help="显式声明离线演练（默认已是离线）")
    parser.add_argument("--approve", action="store_true", help="模拟人工确认通过")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--json", action="store_true", help="输出 JSON 结果")
    args = parser.parse_args(argv)
    if args.live and args.dry_run:
        parser.error("--live 与 --dry-run 不能同时使用")
    dry_run = not args.live

    if args.live:
        try:
            from dotenv import load_dotenv
        except ImportError:
            pass
        else:
            load_dotenv(ROOT / ".env")

    rows = json.loads(Path(args.input).read_text(encoding="utf-8"))
    results: list[Result] = []
    rejected: list[dict[str, str]] = []
    for row in rows:
        try:
            results.append(
                run_workflow(
                    Request.model_validate(row),
                    dry_run=dry_run,
                    approve=args.approve,
                    out_dir=Path(args.out),
                )
            )
        except (ValidationError, GuardrailError) as exc:
            row_id = str(row.get("id", "unknown")) if isinstance(row, dict) else "unknown"
            if isinstance(exc, ValidationError):
                raw_len = len(json.dumps(row, ensure_ascii=False)) if isinstance(row, dict) else 0
                _write_trace(
                    Path(args.out) / f"{_safe_trace_stem(row_id)}.jsonl",
                    [
                        {
                            "stage": "validation_rejected",
                            "reason": "ValidationError",
                            "input_len": raw_len,
                            "elapsed_ms": 0.0,
                        }
                    ],
                )
            rejected.append(
                {
                    "id": row_id,
                    "error": str(exc).splitlines()[0][:120],
                }
            )

    if args.json:
        payload = {
            "results": [item.model_dump(mode="json") for item in results],
            "rejected": rejected,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if results else 1

    print(f"{'任务':<12}{'路由':<12}{'轮次':>4}{'总分':>6}  {'状态':<18}结果")
    for item in results:
        head = item.draft.text.replace("\n", " ")[:30]
        print(
            f"{item.task_id:<12}{item.route:<12}{item.rounds:>4}{item.evaluation.total:>6.1f}  "
            f"{item.status:<18}{head}"
        )
    for item in rejected:
        print(f"拒绝 {item['id']:<12}{item['error']}")
    if rejected:
        print(f"\n共 {len(results)} 个任务通过入口；{len(rejected)} 条被入口校验拒绝（含结构化校验与输入护栏），已跳过")
    else:
        print(f"\n共 {len(results)} 个任务；追踪文件写入 {args.out}")
    return 0 if results else 1


if __name__ == "__main__":
    raise SystemExit(main())
