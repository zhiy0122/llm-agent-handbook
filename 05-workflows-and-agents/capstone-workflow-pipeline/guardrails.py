from __future__ import annotations

import re

SECRET_PATTERNS = (
    re.compile(r"\bsk-[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"),
)
BANNED_OUTPUT = ("保证赚钱", "绝对安全", "百分之百有效")


class GuardrailError(ValueError):
    pass


def check_input(text: str) -> None:
    for pattern in SECRET_PATTERNS:
        if pattern.search(text):
            raise GuardrailError("输入疑似包含密钥，已停止处理；请删除后再试")


def check_output(text: str) -> None:
    if not text.strip():
        raise GuardrailError("生成结果为空，请检查输入")
    for phrase in BANNED_OUTPUT:
        if phrase in text:
            raise GuardrailError(f"输出包含高风险承诺：{phrase}")
