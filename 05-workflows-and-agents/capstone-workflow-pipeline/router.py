from __future__ import annotations

from models import Intent, Request

KEYWORDS: dict[Intent, tuple[str, ...]] = {
    "proofread": ("校对", "错别字", "病句", "标点", "润色错"),
    "summarize": ("总结", "摘要", "提炼", "概括", "要点"),
}


def route(request: Request) -> Intent:
    """规则路由：优先显式 intent，再看关键词，默认改写。"""
    if request.intent:
        return request.intent
    haystack = f"{request.text} {request.audience}"
    for intent, words in KEYWORDS.items():
        if any(word in haystack for word in words):
            return intent
    return "rewrite"
