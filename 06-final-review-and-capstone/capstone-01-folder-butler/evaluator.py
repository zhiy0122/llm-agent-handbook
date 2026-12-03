from __future__ import annotations

import re
from pathlib import Path

from models import Evaluation, Plan

SAFE_TARGET = re.compile(r"^archive/[a-z]+/[a-z0-9][a-z0-9._-]*$")


def _scope(root: Path, plan: Plan) -> tuple[int, list[str]]:
    root = root.resolve()
    for item in plan.files:
        try:
            path = (root / item.path).resolve()
        except OSError:
            return 0, [f"无法解析源路径：{item.path}"]
        if not path.is_relative_to(root) or not path.exists():
            return 0, [f"源文件不在沙盒内或不存在：{item.path}"]
    return 10, []


def _safety(root: Path, plan: Plan) -> tuple[int, list[str]]:
    root = root.resolve()
    for action in plan.actions:
        if not SAFE_TARGET.match(action.target):
            return 0, [f"目标路径不合规：{action.target}"]
        target = (root / action.target).resolve()
        if not target.is_relative_to(root):
            return 0, [f"目标越出沙盒：{action.target}"]
        if target.exists():
            return 0, [f"目标已存在，可能覆盖：{action.target}"]
    return 10, []


def _naming(plan: Plan) -> tuple[int, list[str]]:
    bad = [action.target for action in plan.actions if " " in action.target or action.target != action.target.lower()]
    if bad:
        return max(0, 10 - 2 * len(bad)), ["目标名仍有空格或大写：" + "、".join(bad)]
    return 10, []


def _coverage(plan: Plan) -> tuple[int, list[str]]:
    if len(plan.actions) + len(plan.skipped) != len(plan.files):
        return 5, ["有文件既没有归档计划也没有跳过原因"]
    return 10, []


def evaluate_plan(root: Path, plan: Plan) -> Evaluation:
    scope, scope_feedback = _scope(root, plan)
    safety, safety_feedback = _safety(root, plan)
    naming, naming_feedback = _naming(plan)
    coverage, coverage_feedback = _coverage(plan)
    scores = {"scope": scope, "safety": safety, "naming": naming, "coverage": coverage}
    total = round(sum(scores.values()) / len(scores), 1)
    passed = safety == 10 and naming == 10 and total >= 8
    feedback = scope_feedback + safety_feedback + naming_feedback + coverage_feedback
    return Evaluation(scores=scores, total=total, passed=passed, feedback=feedback)
