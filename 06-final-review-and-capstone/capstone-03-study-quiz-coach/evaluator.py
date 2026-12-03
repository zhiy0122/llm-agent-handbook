from __future__ import annotations

import re

from models import Card, ExplanationEvaluation

FILLERS = ("不知道", "差不多", "看心情", "说不太清楚", "随便说说", "don't know", "don't really know", "not sure", "whatever")


def _coverage(card: Card, explanation: str) -> tuple[int, list[str]]:
    text = explanation.lower()
    hits = [keyword for keyword in card.answer_keywords if keyword.lower() in text]
    missing = [keyword for keyword in card.answer_keywords if keyword.lower() not in text]
    if not missing:
        return 10, []
    if len(hits) >= max(1, (len(card.answer_keywords) + 1) // 2):
        return 6, ["缺少关键词：" + "、".join(missing)]
    if hits:
        return 4, ["关键词覆盖不足：" + "、".join(missing)]
    return 0, ["没有命中任何关键词：" + "、".join(missing)]


def _clarity(explanation: str) -> tuple[int, list[str]]:
    length = len(explanation.strip())
    sentences = [item for item in re.split(r"(?<=[。！？!?])", explanation) if item.strip()]
    if 20 <= length <= 300 and len(sentences) <= 4:
        return 10, []
    if length < 20:
        return 4, ["复述太短，缺少展开"]
    if length > 300:
        return 4, ["复述过长，重点不突出"]
    return 6, ["句子数量偏多，建议拆分表达"]


def _focus(explanation: str) -> tuple[int, list[str]]:
    hits = [word for word in FILLERS if word in explanation]
    if hits:
        return 0, ["含糊表述：" + "、".join(hits)]
    return 10, []


def evaluate_explanation(card: Card, explanation: str) -> ExplanationEvaluation:
    coverage, coverage_feedback = _coverage(card, explanation)
    clarity, clarity_feedback = _clarity(explanation)
    focus, focus_feedback = _focus(explanation)
    scores = {"coverage": coverage, "clarity": clarity, "focus": focus}
    total = round(sum(scores.values()) / len(scores), 1)
    passed = coverage >= 7 and total >= 8
    feedback = coverage_feedback + clarity_feedback + focus_feedback
    return ExplanationEvaluation(
        scores=scores,
        total=total,
        passed=passed,
        feedback=feedback,
    )


def quality_from_evaluation(total: float) -> str:
    if total >= 9.5:
        return "excellent"
    if total >= 8:
        return "good"
    if total >= 6:
        return "fair"
    return "poor"
