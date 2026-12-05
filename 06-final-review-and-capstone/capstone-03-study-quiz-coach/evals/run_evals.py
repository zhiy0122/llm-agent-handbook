from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from workflow import run_workflow


def main(out_dir: Path | None = None) -> int:
    cases = json.loads((ROOT / "evals" / "cases.json").read_text(encoding="utf-8"))
    target = out_dir or Path(tempfile.mkdtemp(prefix="quiz-eval-"))
    work = Path(tempfile.mkdtemp(prefix="quiz-eval-data-"))
    cards = work / "cards.json"
    records = work / "records.json"
    responses = work / "responses.json"
    shutil.copy(ROOT / "sample_data/cards.json", cards)
    shutil.copy(ROOT / "sample_data/records.json", records)
    shutil.copy(ROOT / "sample_data/responses.json", responses)

    failures = 0
    print(f"{'用例':<24}{'卡片':>4}{'轮次':>4}  结果")
    for case in cases:
        result = run_workflow(
            cards,
            records,
            responses,
            apply=False,
            out_dir=target,
        )
        checks: list[bool] = []
        if "expected_cards" in case:
            checks.append(len(result.cards) == case["expected_cards"])
        if "expected_order" in case:
            checks.append([item.card_id for item in result.cards] == case["expected_order"])
        if "expected_status" in case and "card_id" not in case:
            checks.append(result.status == case["expected_status"])
        if "card_id" in case:
            item = next(row for row in result.cards if row.card_id == case["card_id"])
            if "expected_rounds" in case:
                checks.append(len(item.rounds) == case["expected_rounds"])
            if "first_passed" in case:
                checks.append(item.rounds[0].evaluation.passed is case["first_passed"])
            if "second_passed" in case:
                checks.append(item.rounds[1].evaluation.passed is case["second_passed"])
            if "expected_next_review" in case:
                checks.append(item.next_review == case["expected_next_review"])
            if "expected_mastery" in case:
                checks.append(item.mastery == case["expected_mastery"])
            if "expected_status" in case and "card_id" in case:
                checks.append(item.status == case["expected_status"])
        if "expected_mastery" in case and "card_id" not in case:
            actual = {item.card_id: item.mastery for item in result.cards}
            checks.append(actual == case["expected_mastery"])

        ok = all(checks)
        failures += 0 if ok else 1
        # 轮次列取本次会话各卡的最大轮次：恒取第一张卡会把四条用例都显示成 1，
        # 掩盖 card-001/card-003 的两轮追问；最大值能直接反映追问循环是否触发。
        rounds = max((len(item.rounds) for item in result.cards), default=0)
        print(
            f"{case['name']:<24}{len(result.cards):>4}{rounds:>4}  {'PASS' if ok else 'FAIL'}"
        )

    shutil.rmtree(work, ignore_errors=True)
    print(f"\n结果：{len(cases) - failures}/{len(cases)} 通过")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
