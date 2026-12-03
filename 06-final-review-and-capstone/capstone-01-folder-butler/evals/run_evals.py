from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from workflow import run_workflow

NORMALIZED = re.compile(r"^[a-z0-9][a-z0-9._-]*$")


def main(out_dir: Path | None = None) -> int:
    cases = json.loads((ROOT / "evals" / "cases.json").read_text(encoding="utf-8"))
    failures = 0
    target = out_dir or Path(tempfile.mkdtemp(prefix="butler-eval-"))

    print(f"{'用例':<26}{'文件':>4}{'动作':>4}{'问题':>4}  结果")
    for case in cases:
        result = run_workflow(ROOT / "sample_data", apply=False, out_dir=target)
        checks: list[bool] = []
        if "expected_files" in case:
            checks.append(len(result.plan.files) == case["expected_files"])
        if "expected_actions" in case:
            checks.append(len(result.plan.actions) == case["expected_actions"])
        if "expected_issues" in case:
            checks.append(sum(1 for item in result.plan.audits if item.issues) == case["expected_issues"])
        if "expected_skipped" in case:
            checks.append(len(result.plan.skipped) == case["expected_skipped"])
        if "expected_status" in case:
            checks.append(result.status == case["expected_status"])
        if case.get("require_archive_prefix"):
            checks.append(all(action.target.startswith("archive/") for action in result.plan.actions))
        if case.get("preserve_suffix"):
            suffix_ok = all(
                Path(action.source).suffix.lower() == Path(action.target).suffix.lower()
                for action in result.plan.actions
            )
            checks.append(suffix_ok)
        if case.get("require_normalized_names"):
            checks.append(
                all(NORMALIZED.match(Path(action.target).name) for action in result.plan.actions)
            )
        ok = all(checks)
        failures += 0 if ok else 1
        issues = sum(1 for item in result.plan.audits if item.issues)
        print(
            f"{case['name']:<26}{len(result.plan.files):>4}{len(result.plan.actions):>4}"
            f"{issues:>4}  {'PASS' if ok else 'FAIL'}"
        )

    print(f"\n结果：{len(cases) - failures}/{len(cases)} 通过")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
