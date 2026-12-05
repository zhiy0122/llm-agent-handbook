#!/usr/bin/env python3
"""结构化提示词 vs 普通提示词的离线对比工具。

用法：
    python3 compare.py                       # 离线模式，用固定样本，不联网、不花钱
    python3 compare.py --dry-run             # 显式声明离线模式（与默认行为一致）
    python3 compare.py --scenario meeting    # 只跑一个场景
    python3 compare.py --live                # 真实调用 OpenAI 兼容接口
    python3 compare.py --live --model deepseek-chat

离线模式的意义：先验证提示词结构、指标口径和报告流程，再接真实模型。
这样你调试提示词时不会把「脚本写错了」误判成「模型不行」。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
HEADING_RE = re.compile(r"^#{1,6}\s+", re.MULTILINE)
BULLET_RE = re.compile(r"^\s*(?:[-*]|\d+\.)\s+\S", re.MULTILINE)
PLACEHOLDER = "{{SOURCE}}"


@dataclass
class Measurement:
    chars: int
    headings: int
    bullets: int
    sections_hit: list[str]
    missing: list[str]
    estimated_tokens: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "chars": self.chars,
            "headings": self.headings,
            "bullets": self.bullets,
            "sections_hit": self.sections_hit,
            "missing": self.missing,
            "estimated_tokens": self.estimated_tokens,
        }


def estimate_tokens(text: str) -> int:
    """粗估 Token：中文约 1.6 字符/Token，只用于横向比较，不作为计费依据。"""
    return max(1, int(len(text) / 1.6))


def measure(text: str, required: list[str]) -> Measurement:
    hit = [item for item in required if item in text]
    missing = [item for item in required if item not in text]
    return Measurement(
        chars=len(text),
        headings=len(HEADING_RE.findall(text)),
        bullets=len(BULLET_RE.findall(text)),
        sections_hit=hit,
        missing=missing,
        estimated_tokens=estimate_tokens(text),
    )


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_scenarios(root: Path) -> dict[str, dict[str, Any]]:
    return load_json(root / "scenarios.json")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()


def build_user_prompt(prompt_path: Path, input_path: Path) -> str:
    template = read_text(prompt_path)
    source = read_text(input_path)
    if PLACEHOLDER in template:
        return template.replace(PLACEHOLDER, source)
    return f"{template}\n\n<source>\n{source}\n</source>"


def load_env_file(path: Path) -> None:
    """极简 .env 读取：只处理 KEY=VALUE 与 # 注释，避免为离线模式引入依赖。"""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def call_openai(system: str, user: str, model: str) -> tuple[str, dict[str, int | None]]:
    from openai import OpenAI

    client = OpenAI(
        api_key=os.environ["OPENAI_API_KEY"],
        base_url=os.environ.get("OPENAI_BASE_URL", "https://api.deepseek.com/v1"),
    )
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0,
        max_tokens=1200,
    )
    usage = getattr(response, "usage", None)
    usage_dict = {
        "prompt_tokens": getattr(usage, "prompt_tokens", None),
        "completion_tokens": getattr(usage, "completion_tokens", None),
    }
    return response.choices[0].message.content or "", usage_dict


def render_report(
    rows: list[dict[str, Any]],
    mode: str,
    model: str,
) -> str:
    lines = [
        "# 结构化提示词对比报告",
        "",
        f"> 运行模式：{mode}",
        f"> 模型：{model if mode == '真实接口' else '离线固定样本（不调用模型）'}",
        "> 指标口径：字数=字符数；小标题=`#` 开头行；条目=列表项；章节覆盖=命中必需章节数。",
        "",
        "| 场景 | 版本 | 字数 | 小标题 | 条目 | 章节覆盖 | 估算 Token |",
        "| :--- | :--- | ---: | ---: | ---: | :---: | ---: |",
    ]
    for row in rows:
        m = row["measurement"]
        lines.append(
            f"| {row['title']} | {row['variant']} | {m['chars']} | {m['headings']} | "
            f"{m['bullets']} | {len(m['sections_hit'])}/{row['required_total']} | {m['estimated_tokens']} |"
        )

    lines.extend(["", "## 逐场景差距", ""])
    by_scenario: dict[str, dict[str, dict[str, Any]]] = {}
    for row in rows:
        by_scenario.setdefault(row["scenario"], {})[row["variant_key"]] = row

    for name, variants in by_scenario.items():
        plain = variants.get("plain")
        structured = variants.get("structured")
        if not plain or not structured:
            continue
        delta = len(structured["measurement"]["sections_hit"]) - len(plain["measurement"]["sections_hit"])
        lines.append(
            f"- **{plain['title']}**：章节覆盖 "
            f"{len(plain['measurement']['sections_hit'])}/{plain['required_total']} → "
            f"{len(structured['measurement']['sections_hit'])}/{structured['required_total']}"
            f"（{delta:+d}），字数 {plain['measurement']['chars']} → {structured['measurement']['chars']}"
        )
        if structured["measurement"]["missing"]:
            lines.append(f"  - 结构化版本仍缺：{', '.join(structured['measurement']['missing'])}")
        if plain["measurement"]["missing"]:
            lines.append(f"  - 普通版本缺失：{', '.join(plain['measurement']['missing'])}")

    lines.extend(
        [
            "",
            "## 怎么读这份报告",
            "",
            "1. **章节覆盖**最能说明「结构约束有没有生效」；普通提示词通常一个章节都不命中。",
            "2. **字数变多不一定是好事**，要结合覆盖率和条目质量看；结构化提示词的收益是「该有的都有」，不是「越长越好」。",
        ]
    )
    if "离线" in mode:
        lines.append("3. 离线模式的数据是固定样本，只能验证流程与指标；要比较模型真实表现，必须用 `--live` 跑同一组输入。")
    lines.append("")
    return "\n".join(lines)


def run(argv: list[str] | None = None, root: Path | None = None) -> int:
    base = root or ROOT
    load_env_file(base / ".env")

    parser = argparse.ArgumentParser(description="结构化提示词 vs 普通提示词对比")
    parser.add_argument("--scenario", action="append", metavar="SCENARIO", help="只跑指定场景，可重复；合法值以 scenarios.json 的键为准")
    parser.add_argument("--live", action="store_true", help="真实调用 OpenAI 兼容接口")
    parser.add_argument("--dry-run", action="store_true", help="离线模式（默认行为，显式写出便于脚本标注）")
    parser.add_argument("--model", default=os.environ.get("OPENAI_MODEL", "deepseek-chat"))
    parser.add_argument("--out", default="out", help="报告输出目录，默认 out/")
    args = parser.parse_args(argv)
    if args.live and args.dry_run:
        parser.error("--live 与 --dry-run 不能同时使用")

    scenarios = load_scenarios(base)
    selected = args.scenario or list(scenarios)
    unknown = [name for name in (args.scenario or []) if name not in scenarios]
    if unknown:
        parser.error(f"未知场景：{', '.join(unknown)}；可用场景见 scenarios.json：{', '.join(scenarios)}")
    mock = load_json(base / "mock_responses.json")

    rows: list[dict[str, Any]] = []
    mode = "真实接口" if args.live else "离线固定样本"

    for name in selected:
        spec = scenarios[name]
        input_path = base / spec["input"]
        required: list[str] = spec["required"]
        inputs = {
            "plain": build_user_prompt(base / spec["plain"], input_path),
            "structured": build_user_prompt(base / spec["structured"], input_path),
        }

        for variant_key, label in (("plain", "普通提示词"), ("structured", "结构化提示词")):
            usage: dict[str, int | None] | None = None
            if args.live:
                try:
                    output, usage = call_openai("你是一个严谨的中文助理。", inputs[variant_key], args.model)
                except Exception as exc:  # 网络、鉴权、额度都可能失败，统一给出可读提示
                    print(f"[FAIL] {name}/{variant_key} 调用失败：{type(exc).__name__}: {exc}", file=sys.stderr)
                    return 2
            else:
                output = mock[name][variant_key]

            measurement = measure(output, required)
            rows.append(
                {
                    "scenario": name,
                    "title": spec["title"],
                    "variant_key": variant_key,
                    "variant": label,
                    "required_total": len(required),
                    "measurement": measurement.as_dict(),
                    "input_estimated_tokens": estimate_tokens(inputs[variant_key]),
                    "usage": usage,
                    "output": output,
                }
            )
            print(
                f"[trace] scenario={name} variant={variant_key} "
                f"chars={measurement.chars} sections={len(measurement.sections_hit)}/{len(required)}"
            )

    report = render_report(rows, mode, args.model)
    out_dir = base / args.out
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "report.md").write_text(report, encoding="utf-8")
    (out_dir / "result.json").write_text(
        json.dumps({"mode": mode, "rows": rows}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print()
    print(report)
    print(f"[OK] 报告已写入 {out_dir / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
