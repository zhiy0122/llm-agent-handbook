from __future__ import annotations

import re

from models import Evaluation, Request

COLLOQUIAL = ("挺", "超级", "小伙伴", "啦", "!", "！")
WARM = ("希望", "欢迎", "感谢")


def _style_score(text: str, style: str) -> tuple[int, list[str]]:
    feedback: list[str] = []
    score = 10
    if style == "formal":
        hits = [word for word in COLLOQUIAL if word in text]
        if hits:
            score -= min(6, 3 * len(hits))
            feedback.append("正式风格仍有口语词：" + "、".join(hits))
    elif style == "concise":
        if len(text) > 180:
            score = max(4, 10 - (len(text) - 180) // 40)
            feedback.append("简洁风格篇幅偏长")
    else:
        if not any(word in text for word in WARM):
            score = 7
            feedback.append("友好风格缺少收束语")
    return max(0, score), feedback


def _clarity_score(text: str) -> tuple[int, list[str]]:
    sentences = [item for item in re.split(r"(?<=[。！？!?])", text) if item.strip()]
    average = len(text) / max(1, len(sentences))
    if 1 <= len(sentences) <= 8 and average <= 60:
        return 10, []
    return 6, ["句子数量或平均长度不理想"]


def _fact_score(text: str, tokens: list[str]) -> tuple[int, list[str]]:
    missing = [token for token in tokens if token not in text]
    if missing:
        return 0, ["丢失必须保留的信息：" + "、".join(missing)]
    return 10, []


def _length_score(text: str) -> tuple[int, list[str]]:
    if 20 <= len(text) <= 260:
        return 10, []
    return 5, ["篇幅不在 20~260 字之间"]


def evaluate(request: Request, text: str) -> Evaluation:
    style, style_feedback = _style_score(text, request.style)
    clarity, clarity_feedback = _clarity_score(text)
    fact, fact_feedback = _fact_score(text, request.must_keep)
    length, length_feedback = _length_score(text)

    scores = {"style": style, "clarity": clarity, "fact": fact, "length": length}
    total = round(sum(scores.values()) / len(scores), 1)
    passed = fact == 10 and total >= 8
    feedback = style_feedback + clarity_feedback + fact_feedback + length_feedback
    return Evaluation(scores=scores, total=total, passed=passed, feedback=feedback)
