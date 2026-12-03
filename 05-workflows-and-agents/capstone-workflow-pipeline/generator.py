from __future__ import annotations

import os
import re

from models import Draft, Intent, Request

COLLOQUIAL = {
    "挺": "较为",
    "超级": "非常",
    "小伙伴": "各位",
    "我觉得": "我认为",
    "大家": "各位",
}


def _clean(text: str) -> str:
    for old, new in COLLOQUIAL.items():
        text = text.replace(old, new)
    text = text.replace("各位们", "各位")
    text = re.sub(r"[!！]+", "。", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _sentences(text: str) -> list[str]:
    return [item.strip() for item in re.split(r"(?<=[。！？!?])", text) if item.strip()]


def _ensure_tokens(text: str, tokens: list[str]) -> str:
    missing = [token for token in tokens if token not in text]
    if missing:
        text = text.rstrip("。") + "。" + "补充说明：" + "、".join(missing) + "。"
    return text


def _apply_feedback(text: str, request: Request, feedback: list[str]) -> str:
    joined = " ".join(feedback)
    if "篇幅" in joined or "长度" in joined:
        text = text[:240].rstrip("。") + "。"
    if "丢失必须保留的信息" in joined:
        text = _ensure_tokens(text, request.must_keep)
    if "口语词" in joined:
        for word in ("啦", "嘛", "哦", "！", "!"):
            text = text.replace(word, "。")
    if ("句子数量" in joined or "平均长度" in joined) and "篇幅" not in joined:
        parts = [item for item in re.split(r"(?<=[。！？])", text) if item]
        rebuilt: list[str] = []
        for part in parts:
            if len(part) <= 60:
                rebuilt.append(part)
                continue
            cut = part.find("，", 50)
            if cut == -1:
                cut = 60
            if part[cut] == "，":
                rebuilt.extend([part[: cut + 1], part[cut + 1 :]])
            else:
                rebuilt.extend([part[:cut] + "。", part[cut:]])
        text = "".join(rebuilt)
    return text


def _mock_generate(
    request: Request,
    intent: Intent,
    round_no: int,
    feedback: list[str] | None = None,
) -> str:
    base = _clean(request.text)
    sentences = _sentences(base)

    if intent == "summarize":
        text = "".join(sentences[:2])
    elif intent == "proofread":
        text = base
    elif request.style == "concise":
        text = "".join(sentence[:40] for sentence in sentences[:3])
    elif request.style == "friendly":
        text = base + "希望能帮到你。"
    else:
        text = base + "以上内容供参考。"

    if feedback:
        text = _apply_feedback(text, request, feedback)
    elif round_no > 1:
        text = _ensure_tokens(text, request.must_keep)

    return text


def generate(
    request: Request,
    intent: Intent,
    round_no: int = 1,
    live: bool = False,
    feedback: list[str] | None = None,
) -> Draft:
    if live:
        text = _live_generate(request, intent, feedback or [])
        return Draft(text=text, round=round_no, generator="openai-compatible")
    return Draft(
        text=_mock_generate(request, intent, round_no, feedback),
        round=round_no,
        generator="mock",
    )


def _live_generate(request: Request, intent: Intent, feedback: list[str]) -> str:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "--live 需要 OPENAI_API_KEY（或安装 python-dotenv 并在项目根目录放 .env）；"
            "离线演示请用默认 --dry-run"
        )

    from openai import OpenAI

    client = OpenAI(
        api_key=api_key,
        base_url=os.environ.get("OPENAI_BASE_URL", "https://api.deepseek.com/v1"),
        timeout=float(os.environ.get("OPENAI_TIMEOUT", "30")),
    )
    feedback_block = ""
    if feedback:
        feedback_block = "\n上一轮未通过的原因：\n- " + "\n- ".join(feedback)
    prompt = (
        f"任务：{intent}；风格：{request.style}；读者：{request.audience}。\n"
        f"必须保留：{', '.join(request.must_keep) or '无'}。\n"
        f"原文：{request.text}{feedback_block}\n只输出改写后的正文。"
    )
    response = client.chat.completions.create(
        model=os.environ.get("OPENAI_MODEL", "deepseek-chat"),
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
        max_tokens=600,
    )
    return (response.choices[0].message.content or "").strip()
