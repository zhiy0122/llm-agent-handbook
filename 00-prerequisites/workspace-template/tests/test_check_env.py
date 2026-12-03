from __future__ import annotations

import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_env


def test_valid_settings_pass() -> None:
    settings = check_env.Settings(openai_api_key="sk-local-demo-0001")
    assert settings.app_env == "dev"
    assert settings.openai_base_url.startswith("https://")


def test_placeholder_key_is_rejected() -> None:
    with pytest.raises(ValidationError) as exc_info:
        check_env.Settings(openai_api_key="sk-replace-me")
    assert "占位值" in str(exc_info.value)


def test_bad_base_url_is_rejected() -> None:
    with pytest.raises(ValidationError):
        check_env.Settings(openai_api_key="sk-local-demo-0001", openai_base_url="api.deepseek.com")


def test_dry_run_creates_nothing(tmp_path: Path) -> None:
    actions = check_env.ensure_dirs(tmp_path, dry_run=True)
    assert len(actions) == len(check_env.SUBDIRS)
    assert not (tmp_path / "sandbox").exists()


def test_init_creates_all_dirs(tmp_path: Path) -> None:
    check_env.ensure_dirs(tmp_path, dry_run=False)
    for name in check_env.SUBDIRS:
        assert (tmp_path / name).is_dir()


def test_main_fails_without_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert check_env.main([], root=tmp_path) == 1


def test_main_passes_with_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    (tmp_path / ".env").write_text('OPENAI_API_KEY=sk-local-demo-0001\nAPP_ENV=dev\n', encoding="utf-8")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    monkeypatch.delenv("WORKSPACE_DIR", raising=False)
    assert check_env.main(["--init"], root=tmp_path) == 0
    assert (tmp_path / "sandbox").is_dir()


def test_workspace_dir_outside_root_is_rejected(tmp_path: Path) -> None:
    settings = check_env.Settings(openai_api_key="sk-local-demo-0001", workspace_dir=Path("/etc"))
    statuses = [item.status for item in check_env.check_dirs(tmp_path, settings)]
    assert "FAIL" in statuses


def test_ensure_dirs_skips_existing_file(tmp_path: Path) -> None:
    (tmp_path / "sandbox").write_text("占位文件", encoding="utf-8")
    actions = check_env.ensure_dirs(tmp_path, dry_run=False)
    assert any("跳过" in action for action in actions)
    assert (tmp_path / "sandbox").is_file()


def test_workspace_dir_as_file_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "sandbox").write_text("占位文件", encoding="utf-8")
    settings = check_env.Settings(openai_api_key="sk-local-demo-0001")
    results = check_env.check_dirs(tmp_path, settings)
    workspace = next(item for item in results if item.name == "工作目录")
    assert workspace.status == "FAIL"
