from __future__ import annotations

import json
import sys
from pathlib import Path

from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from guardrails import GuardrailError
from models import Request
from workflow import run_workflow

SECRET = "sk-" + "a" * 24


def main(out_dir: Path | None = None) -> int:
    cases = json.loads((ROOT / "evals" / "cases.json").read_text(encoding="utf-8"))
    failures = 0
    target = out_dir or (ROOT / "traces")

    print(f"{'用例':<30}{'路由':<12}{'轮次':>4}{'总分':>6}  结果")
    for case in cases:
        try:
            payload = dict(case["request"])
            payload["text"] = payload["text"].replace("{SECRET}", SECRET)
            result = run_workflow(
                Request.model_validate(payload),
                dry_run=True,
                approve=True,
                out_dir=target,
            )
        except (ValidationError, GuardrailError) as exc:
            expected = case.get("expect_error")
            ok = expected == type(exc).__name__
            failures += 0 if ok else 1
            print(
                f"{case['name']:<30}{'拒绝':<12}{'-':>4}{'-':>6}  {'PASS' if ok else 'FAIL'}"
            )
            continue

        route_ok = result.route == case.get("expected_route")
        pass_ok = result.evaluation.passed is case["expect_passed"]
        status_ok = result.status == case.get("expect_status", "approved")
        rounds_ok = result.rounds == case.get("expected_rounds")
        fact_ok = result.evaluation.scores.get("fact") == case.get("expected_fact")
        contains_ok = all(item in result.draft.text for item in case.get("expect_contains", []))
        forbidden_ok = not any(item in result.draft.text for item in case.get("expect_forbidden", []))
        ok = route_ok and pass_ok and status_ok and rounds_ok and fact_ok and contains_ok and forbidden_ok
        failures += 0 if ok else 1
        print(
            f"{case['name']:<30}{result.route:<12}{result.rounds:>4}"
            f"{result.evaluation.total:>6.1f}  {'PASS' if ok else 'FAIL'}"
        )

    print(f"\n结果：{len(cases) - failures}/{len(cases)} 通过")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
