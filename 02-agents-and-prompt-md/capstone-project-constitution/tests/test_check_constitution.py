from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import check_constitution as cc

AGENTS_TEMPLATE = """# 测试仓库

## 1. 项目定位

## 2. 开工顺序

## 3. 目录与命名

## 4. 写作与审校规范

## 5. 常用命令

## 6. 边界

## 7. 交付格式

## 8. 什么时候停下来问

## 9. 验证标准

## 10. 维护
"""

PROMPT_TEMPLATE = """# 任务

## 目标

## 输入

## 约束

## 交付物

## 验收标准

## 不做什么
"""


def make_repo(tmp_path: Path) -> Path:
    (tmp_path / "AGENTS.md").write_text(AGENTS_TEMPLATE, encoding="utf-8")
    (tmp_path / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "style-guide.md").write_text("# 规范\n\n## 术语表\n", encoding="utf-8")
    (tmp_path / "prompts").mkdir()
    for name in ("review.md", "fix.md"):
        (tmp_path / "prompts" / name).write_text(PROMPT_TEMPLATE, encoding="utf-8")
    (tmp_path / "sample_blog").mkdir()
    for name in ("a.md", "b.md"):
        (tmp_path / "sample_blog" / name).write_text("# 文章\n", encoding="utf-8")
    return tmp_path


def test_valid_repo_passes(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    report = cc.run_checks(root)
    assert report.failures == 0


def test_missing_agents_fails(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    (root / "AGENTS.md").unlink()
    report = cc.run_checks(root)
    assert report.failures >= 1


def test_claude_without_import_fails(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    (root / "CLAUDE.md").write_text("# Claude\n", encoding="utf-8")
    report = cc.run_checks(root)
    assert any(item.name == "CLAUDE.md 兼容入口" and item.status == "FAIL" for item in report.checks)


def test_prompt_missing_section_fails(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    (root / "prompts" / "review.md").write_text("# 任务\n\n## 目标\n", encoding="utf-8")
    report = cc.run_checks(root)
    assert any(item.name == "任务单 review.md" and item.status == "FAIL" for item in report.checks)


def test_renaming_required_section_fails(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    path = root / "AGENTS.md"
    text = path.read_text(encoding="utf-8").replace("## 6. 边界", "## 4. 注意事项")
    path.write_text(text, encoding="utf-8")
    report = cc.run_checks(root)
    assert any(item.name == "AGENTS.md 必备章节" and item.status == "FAIL" for item in report.checks)


def test_removing_required_section_fails(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    path = root / "AGENTS.md"
    text = path.read_text(encoding="utf-8").replace("## 6. 边界\n", "")
    path.write_text(text, encoding="utf-8")
    report = cc.run_checks(root)
    assert any(item.name == "AGENTS.md 必备章节" and item.status == "FAIL" for item in report.checks)


def test_oversize_agents_fails(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    (root / "AGENTS.md").write_text(AGENTS_TEMPLATE + "填充" * 20000, encoding="utf-8")
    report = cc.run_checks(root)
    assert any(item.name == "AGENTS.md 体积" and item.status == "FAIL" for item in report.checks)


def test_secret_scan_fails(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    fake_key = "sk-" + "a" * 24
    (root / "sample_blog" / "a.md").write_text(f"# 文章\n\n{fake_key}\n", encoding="utf-8")
    report = cc.run_checks(root)
    assert any(item.name == "密钥扫描" and item.status == "FAIL" for item in report.checks)


def test_env_secret_is_detected(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    fake_key = "sk-" + "b" * 24
    (root / ".env").write_text(f"OPENAI_API_KEY={fake_key}\n", encoding="utf-8")
    report = cc.run_checks(root)
    assert any(item.name == "密钥扫描" and item.status == "FAIL" for item in report.checks)


def test_too_few_prompts_fails(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    (root / "prompts" / "fix.md").unlink()
    report = cc.run_checks(root)
    assert any(item.name == "任务单数量" and item.status == "FAIL" for item in report.checks)


def test_missing_sample_dir_is_skipped(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    shutil.rmtree(root / "sample_blog")
    report = cc.run_checks(root)
    assert report.failures == 0


def test_missing_style_guide_fails(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    (root / "docs" / "style-guide.md").unlink()
    report = cc.run_checks(root)
    assert any(item.name == "写作规范" and item.status == "FAIL" for item in report.checks)


def test_json_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_repo(tmp_path)
    assert cc.main(["--json"], root=root) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["verdict"] == "PASS"
    assert payload["failures"] == 0
