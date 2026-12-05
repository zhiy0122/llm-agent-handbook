#!/usr/bin/env python3
"""把同一份提示词渲染成 OpenAI 兼容接口与 Anthropic Messages API 两种请求体。

默认只打印，不发请求——这样你可以对照字段，而不用先有 Anthropic 账号。

用法：
    python3 anthropic_preview.py
    python3 anthropic_preview.py --live   # 需要 ANTHROPIC_API_KEY
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def build_openai_payload(system: str, user: str, model: str = "deepseek-chat") -> dict:
    return {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0,
        "max_tokens": 800,
    }


def build_anthropic_payload(system: str, user: str, model: str = "claude-sonnet-5-5") -> dict:
    return {
        "model": model,
        "max_tokens": 800,
        "system": system,
        "messages": [
            {"role": "user", "content": [{"type": "text", "text": user}]},
        ],
    }


def build_tool_turn_example() -> dict:
    """展示 Anthropic 协议里 tool_use / tool_result 的成对结构。"""
    return {
        "messages": [
            {"role": "user", "content": "杭州今天天气怎么样？"},
            {
                "role": "assistant",
                "content": [
                    {"type": "text", "text": "我查一下。"},
                    {
                        "type": "tool_use",
                        "id": "toolu_01",
                        "name": "get_weather",
                        "input": {"city": "杭州"},
                    },
                ],
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": "toolu_01",
                        "content": "晴，26 度",
                    }
                ],
            },
        ]
    }


def call_anthropic(system: str, user: str, model: str) -> str:
    import anthropic

    client = anthropic.Anthropic(
        api_key=os.environ["ANTHROPIC_API_KEY"],
        default_headers={"anthropic-version": "2026-10-21"},
    )
    message = client.messages.create(
        model=model,
        max_tokens=800,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    return "".join(block.text for block in message.content if getattr(block, "type", "") == "text")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="双协议请求体对照")
    parser.add_argument("--live", action="store_true", help="真实调用 Anthropic Messages API")
    parser.add_argument("--model", default="claude-sonnet-5-5")
    args = parser.parse_args(argv)

    from compare import load_env_file

    load_env_file(ROOT / ".env")

    system = "你是一个严谨的中文助理。"
    user = "把下面这句话改写成 20 字以内的标题：结构化提示词能显著提升输出稳定性。"

    openai_payload = build_openai_payload(system, user)
    anthropic_payload = build_anthropic_payload(system, user, args.model)

    print("== OpenAI 兼容请求体 ==")
    print(json.dumps(openai_payload, ensure_ascii=False, indent=2))
    print("\n== Anthropic Messages 请求体 ==")
    print(json.dumps(anthropic_payload, ensure_ascii=False, indent=2))

    print("\n== 字段对照 ==")
    print("| 维度 | OpenAI 兼容 | Anthropic Messages |")
    print("| :--- | :--- | :--- |")
    print("| 端点 | `/v1/chat/completions` | `/v1/messages` |")
    print("| 鉴权头 | `Authorization: Bearer <key>` | `Authorization: Bearer <key>`（主推）或 `x-api-key`（旧式兼容），另加 `anthropic-version` |")
    print("| 版本头 | 无 | `anthropic-version`（当前 `2026-10-21`） |")
    print("| system | 放在 messages 里，role=system | 顶层 `system` 字段 |")
    print("| max_tokens | 兼容服务用 `max_tokens`；OpenAI 官方新推理模型要求 `max_completion_tokens` | 必填 |")
    print("| temperature | 支持 | 当前 API 已移除，发送会返回 400 |")

    print("\n== 工具调用回合示例（tool_use / tool_result 成对） ==")
    print(json.dumps(build_tool_turn_example(), ensure_ascii=False, indent=2))

    if args.live:
        try:
            text = call_anthropic(system, user, args.model)
        except Exception as exc:
            print(f"[FAIL] Anthropic 调用失败：{type(exc).__name__}: {exc}", file=sys.stderr)
            return 2
        print(f"\n[OK] Anthropic 返回：{text}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
