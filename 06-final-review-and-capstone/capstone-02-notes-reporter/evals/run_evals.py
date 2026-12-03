from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from workflow import run_workflow

NOTES = ROOT / "sample_data" / "notes"
REPORTS = ROOT / "sample_data" / "reports"


def main(out_dir: Path | None = None) -> int:
    cases = json.loads((ROOT / "evals" / "cases.json").read_text(encoding="utf-8"))
    target = out_dir or Path(tempfile.mkdtemp(prefix="notes-eval-"))
    failures = 0

    print(f"{'用例':<22}{'笔记':>4}{'结论':>4}{'轮次':>4}  结果")
    for case in cases:
        result = run_workflow(
            NOTES,
            REPORTS,
            apply=False,
            out_dir=target,
        )
        checks: list[bool] = []
        if "expected_week_notes" in case:
            checks.append(len(result.report.summaries) == case["expected_week_notes"])
        if "expected_conclusions" in case:
            checks.append(len(result.report.conclusions) == case["expected_conclusions"])
        if "expected_rounds" in case:
            checks.append(result.report.round_no == case["expected_rounds"])
        if "expected_status" in case:
            checks.append(result.status == case["expected_status"])
        if "excluded_note" in case:
            ids = {summary.note_id for summary in result.report.summaries}
            checks.append(case["excluded_note"] not in ids)
        if "require_citations" in case:
            checks.append(all("[note-" in conclusion.text for conclusion in result.report.conclusions))
        if "forbidden_note" in case:
            ids = {conclusion.note_id for conclusion in result.report.conclusions}
            checks.append(case["forbidden_note"] not in ids)

        ok = all(checks)
        failures += 0 if ok else 1
        print(
            f"{case['name']:<22}{len(result.report.summaries):>4}"
            f"{len(result.report.conclusions):>4}{result.report.round_no:>4}  "
            f"{'PASS' if ok else 'FAIL'}"
        )

    print(f"\n结果：{len(cases) - failures}/{len(cases)} 通过")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
