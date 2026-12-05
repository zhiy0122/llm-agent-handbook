from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "markdown-doc-auditor"
sys.path.insert(0, str(SKILL / "scripts"))

import audit_markdown as audit


def write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_good_sample_passes() -> None:
    issues = audit.scan_file(SKILL / "sample_data" / "good.md")
    assert issues == []


def test_bad_sample_reports_jump_and_duplicate_h1() -> None:
    issues = audit.scan_file(SKILL / "sample_data" / "bad-structure.md")
    rules = {item.rule for item in issues}
    assert "heading-jump" in rules
    assert "multiple-h1" in rules
    assert "placeholder" in rules


def test_broken_link_detected(tmp_path: Path) -> None:
    path = write(tmp_path, "doc.md", "# 标题\n\n[缺失](missing.md)\n")
    issues = audit.scan_file(path)
    assert any(item.rule == "broken-link" for item in issues)


def test_existing_link_passes(tmp_path: Path) -> None:
    write(tmp_path, "target.md", "# 目标\n")
    path = write(tmp_path, "doc.md", "# 标题\n\n[目标](target.md)\n")
    assert audit.scan_file(path) == []


def test_link_with_title_passes(tmp_path: Path) -> None:
    write(tmp_path, "target.md", "# 目标\n")
    path = write(tmp_path, "doc.md", "# 标题\n\n[指南](target.md \"Optional Title\")\n")
    assert audit.scan_file(path) == []


def test_angle_bracket_link_passes(tmp_path: Path) -> None:
    write(tmp_path, "target.md", "# 目标\n")
    path = write(tmp_path, "doc.md", "# 标题\n\n[指南](<target.md>)\n")
    assert audit.scan_file(path) == []


def test_unclosed_fence_detected(tmp_path: Path) -> None:
    path = write(tmp_path, "doc.md", "# 标题\n\n```bash\necho hi\n")
    issues = audit.scan_file(path)
    assert any(item.rule == "unclosed-fence" for item in issues)


def test_link_inside_fence_is_ignored(tmp_path: Path) -> None:
    path = write(tmp_path, "doc.md", "# 标题\n\n```markdown\n[缺失](missing.md)\n```\n")
    assert audit.scan_file(path) == []


def test_cli_json_and_exit_code(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write(tmp_path, "doc.md", "# 标题\n\n[缺失](missing.md)\n")
    code = audit.main([str(tmp_path), "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 1
    assert payload["total"] == 1
    assert payload["files"][0]["issues"][0]["rule"] == "broken-link"


def test_cli_missing_path_returns_2(tmp_path: Path) -> None:
    assert audit.main([str(tmp_path / "nope.md")]) == 2


def test_cli_clean_exit_0(tmp_path: Path) -> None:
    write(tmp_path, "doc.md", "# 标题\n\n## 小节\n\n内容。\n")
    assert audit.main([str(tmp_path)]) == 0
