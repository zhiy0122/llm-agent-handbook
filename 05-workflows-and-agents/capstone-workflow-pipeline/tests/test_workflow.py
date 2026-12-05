from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evaluator import evaluate
from generator import generate
from guardrails import GuardrailError, check_input, check_output
from models import Draft, Request
from router import route
from workflow import main, run_workflow


LONG_TEXT = (
    "本周完成了登录页改版，转化率从 3.1% 提升到 3.6%，支付联调已经启动，测试报告预计下周二产出，"
    "退款回调文档可能延迟，团队已经安排专人跟进商户号审核，预计本周五给出第一版说明，后续如有变更会在项目群同步，"
    "请各位留意项目群通知并提前准备回归材料，同时把异常截图和日志一起归档到共享目录，便于后续复盘与追踪问题来源。"
    "登录页改版还包含错误提示优化，支付联调需要商户号与回调地址，测试报告会覆盖主流程与异常分支，"
    "退款文档由财务与客服共同确认，任何时间点变化都会在项目群更新，请相关同事在周五前完成自测并提交结果，"
    "测试环境账号由值班同学统一发放，遇到阻塞先在项目群说明影响范围再约会议。"
)


def make_request(**kwargs) -> Request:
    base = {
        "id": "t",
        "text": "我觉得这个方案挺不错的，大家周末加个班就能搞定。",
        "style": "formal",
        "must_keep": ["周末", "方案"],
    }
    base.update(kwargs)
    return Request(**base)


def test_route_explicit_intent() -> None:
    assert route(make_request(intent="summarize")) == "summarize"


def test_route_keywords() -> None:
    request = make_request(text="请帮我提炼这份材料的要点，做一份摘要。")
    assert route(request) == "summarize"


def test_route_default_rewrite() -> None:
    assert route(make_request()) == "rewrite"


def test_guardrail_rejects_secret() -> None:
    with pytest.raises(GuardrailError):
        check_input("key: sk-" + "a" * 24)


def test_guardrail_rejects_banned_output() -> None:
    with pytest.raises(GuardrailError):
        check_output("这个产品保证赚钱")


def test_evaluate_missing_fact_fails() -> None:
    request = make_request(must_keep=["退款"])
    result = evaluate(request, "只有方案和周末。")
    assert result.scores["fact"] == 0
    assert result.passed is False


def test_workflow_optimizes_until_pass(tmp_path: Path) -> None:
    request = make_request(
        text="本周完成登录页改版。支付联调周五启动。退款文档可能延迟。",
        intent="summarize",
        style="concise",
        must_keep=["登录页", "周五", "退款"],
    )
    result = run_workflow(request, approve=True, out_dir=tmp_path)
    assert result.rounds == 2
    assert result.evaluation.passed is True


def test_human_gate_pending_and_approved(tmp_path: Path) -> None:
    request = make_request()
    pending = run_workflow(request, approve=False, out_dir=tmp_path)
    approved = run_workflow(request, approve=True, out_dir=tmp_path)
    assert pending.status == "pending_approval"
    assert approved.status == "approved"


def test_failed_draft_needs_review_even_with_approve(tmp_path: Path) -> None:
    request = make_request(
        text=LONG_TEXT,
        intent="summarize",
        style="concise",
        must_keep=["退款到账时间需财务确认后另行通知客户", "测试报告需覆盖退款回调异常分支"],
    )
    result = run_workflow(request, approve=True, out_dir=tmp_path)
    assert result.evaluation.passed is False
    assert result.status == "needs_review"
    events = [
        json.loads(line)
        for line in Path(result.trace_path).read_text(encoding="utf-8").splitlines()
    ]
    scores = [item["score"] for item in events if item["stage"] == "generate"]
    assert scores[0] < scores[1]
    optimize_rounds = [item["round"] for item in events if item["stage"] == "optimize"]
    assert optimize_rounds == [1]


def test_trace_contains_stages(tmp_path: Path) -> None:
    result = run_workflow(make_request(), approve=True, out_dir=tmp_path)
    events = [json.loads(line) for line in Path(result.trace_path).read_text(encoding="utf-8").splitlines()]
    stages = [item["stage"] for item in events]
    assert stages[0] == "input_guardrail"
    assert "route" in stages
    assert "generate" in stages
    assert stages[-1] == "human_gate"


def test_input_guardrail_writes_trace(tmp_path: Path) -> None:
    request = make_request(text="请处理密钥 sk-" + "a" * 24)
    with pytest.raises(GuardrailError):
        run_workflow(request, out_dir=tmp_path)
    events = [
        json.loads(line)
        for line in (tmp_path / "t.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert events[0]["stage"] == "input_guardrail"
    assert events[0]["status"] == "rejected"


def test_formal_style_removes_exclamation() -> None:
    request = make_request(text="我觉得这个方案挺不错的，大家周末加个班就能搞定！")
    draft = generate(request, "rewrite", round_no=1)
    assert "！" not in draft.text
    assert "!" not in draft.text


def test_clarity_feedback_changes_text() -> None:
    request = make_request(
        text="本周完成登录页改版转化率提升支付联调启动测试报告下周产出团队已经安排专人跟进商户号审核预计周五给出说明请各位留意",
        must_keep=[],
    )
    first = generate(request, "rewrite", round_no=1)
    second = generate(request, "rewrite", round_no=2, feedback=["句子数量或平均长度不理想"])
    assert first.text != second.text


def test_output_guardrail_writes_trace(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def fake_generate(request, intent, round_no=1, live=False, feedback=None):
        return Draft(text="这个产品保证赚钱", round=round_no, generator="fake")

    monkeypatch.setattr("workflow.generate", fake_generate)
    with pytest.raises(GuardrailError):
        run_workflow(make_request(), out_dir=tmp_path)
    events = [
        json.loads(line)
        for line in (tmp_path / "t.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert any(item["stage"] == "output_guardrail" for item in events)


def test_validation_rejection_writes_trace(tmp_path: Path) -> None:
    input_path = tmp_path / "bad.json"
    input_path.write_text(
        json.dumps([{"id": "bad", "text": "短"}], ensure_ascii=False),
        encoding="utf-8",
    )
    code = main(["--input", str(input_path), "--out", str(tmp_path / "traces")])
    assert code == 1
    events = [
        json.loads(line)
        for line in (tmp_path / "traces" / "bad.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert events[0]["stage"] == "validation_rejected"


def test_live_without_key_fails(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        run_workflow(make_request(), dry_run=False, out_dir=tmp_path)


def test_request_validation() -> None:
    with pytest.raises(ValidationError):
        Request(id="x", text="太短")


def test_request_id_rejects_path_characters() -> None:
    # id 会被拼进 Trace 文件路径，"../escape" 可写出目录之外、"sub/escape" 会创建子目录，必须在入口拒绝
    for bad_id in ("../escape", "sub/escape"):
        with pytest.raises(ValidationError):
            make_request(id=bad_id)


def test_evals_script_passes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    sys.path.insert(0, str(ROOT / "evals"))
    import run_evals

    assert run_evals.main(tmp_path) == 0
    assert "5/5" in capsys.readouterr().out


def test_main_skips_rejected_rows(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rows = [
        {
            "id": "a",
            "text": "我觉得这个方案挺不错的，大家周末加个班就能搞定。",
            "style": "formal",
            "must_keep": ["周末", "方案"],
        },
        {
            "id": "b",
            "text": "请处理这个密钥 sk-" + "a" * 24 + " 对应的订单。",
            "style": "formal",
            "must_keep": [],
        },
        {
            "id": "c",
            "text": "本周完成登录页改版，转化率从 3.1% 提升到 3.6%。",
            "style": "concise",
            "must_keep": ["登录页"],
        },
    ]
    input_path = tmp_path / "requests.json"
    input_path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    code = main(["--input", str(input_path), "--out", str(tmp_path / "traces")])
    out = capsys.readouterr().out
    assert code == 0
    assert "2 个任务通过入口" in out
    assert "1 条被入口校验拒绝" in out


def test_main_handles_malformed_row(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    input_path = tmp_path / "bad.json"
    input_path.write_text(json.dumps(["not-an-object"], ensure_ascii=False), encoding="utf-8")
    code = main(["--input", str(input_path), "--out", str(tmp_path / "traces")])
    out = capsys.readouterr().out
    assert code == 1
    assert "unknown" in out
