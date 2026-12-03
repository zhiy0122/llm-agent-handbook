from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))

import anthropic_preview
import compare


@pytest.fixture()
def scenarios() -> dict:
    return compare.load_scenarios(KIT)


def test_three_scenarios_with_all_files(scenarios: dict) -> None:
    assert set(scenarios) == {"meeting", "contract", "study"}
    for spec in scenarios.values():
        for key in ("input", "plain", "structured"):
            assert (KIT / spec[key]).exists()
        assert len(spec["required"]) >= 3


def test_measure_counts_sections() -> None:
    text = "## 结论\n- 一\n\n## 行动项\n- 二\n"
    result = compare.measure(text, ["结论", "行动项", "待确认"])
    assert result.headings == 2
    assert result.bullets == 2
    assert result.sections_hit == ["结论", "行动项"]
    assert result.missing == ["待确认"]


def test_build_prompt_injects_source() -> None:
    prompt = compare.build_user_prompt(
        KIT / "prompts" / "meeting_structured.md",
        KIT / "sample_data" / "meeting_transcript.md",
    )
    assert "{{SOURCE}}" not in prompt
    assert "支付联调" in prompt
    assert "<transcript>" in prompt


def test_dry_run_report_and_json(tmp_path: Path) -> None:
    out = tmp_path / "out"
    code = compare.run(["--out", str(out)], root=KIT)
    assert code == 0

    report = (out / "report.md").read_text(encoding="utf-8")
    assert "结构化提示词对比报告" in report
    assert "离线固定样本" in report
    assert "章节覆盖" in report

    payload = json.loads((out / "result.json").read_text(encoding="utf-8"))
    assert payload["mode"] == "离线固定样本"
    assert len(payload["rows"]) == 6

    for scenario in ("meeting", "contract", "study"):
        rows = [row for row in payload["rows"] if row["scenario"] == scenario]
        plain = next(row for row in rows if row["variant_key"] == "plain")
        structured = next(row for row in rows if row["variant_key"] == "structured")
        assert not plain["measurement"]["sections_hit"]
        assert not structured["measurement"]["missing"]


def test_explicit_dry_run_flag(tmp_path: Path) -> None:
    out = tmp_path / "dry"
    assert compare.run(["--dry-run", "--scenario", "meeting", "--out", str(out)], root=KIT) == 0
    assert (out / "report.md").exists()


def test_anthropic_system_is_top_level() -> None:
    payload = anthropic_preview.build_anthropic_payload("规则", "任务")
    assert payload["system"] == "规则"
    assert all(message["role"] != "system" for message in payload["messages"])
    assert payload["messages"][0]["content"][0]["type"] == "text"
    assert "temperature" not in payload


def test_openai_system_is_a_message() -> None:
    payload = anthropic_preview.build_openai_payload("规则", "任务")
    assert payload["messages"][0] == {"role": "system", "content": "规则"}


def test_tool_turn_pairs_ids() -> None:
    messages = anthropic_preview.build_tool_turn_example()["messages"]
    tool_use = messages[1]["content"][1]
    tool_result = messages[2]["content"][0]
    assert tool_use["type"] == "tool_use"
    assert tool_result["type"] == "tool_result"
    assert tool_use["id"] == tool_result["tool_use_id"]


def test_preview_cli_does_not_network(capsys: pytest.CaptureFixture[str]) -> None:
    assert anthropic_preview.main([]) == 0
    output = capsys.readouterr().out
    assert "x-api-key" in output
    assert "messages" in output
