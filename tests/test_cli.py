"""CLI 测试：退出码 0/1/2 与实际输出内容。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from md_report_checker.cli import main


def _write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def test_clean_file_returns_0(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    file = tmp_path / "clean.md"
    _write(file, "# Title\n\n正文。\n")
    assert main(["check", str(file)]) == 0
    assert "未发现问题" in capsys.readouterr().out


def test_issues_return_1(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    file = tmp_path / "bad.md"
    _write(file, "# Title\n\n[]()\n")
    assert main(["check", str(file)]) == 1
    assert "[empty-link]" in capsys.readouterr().out


def test_missing_path_returns_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["check", str(tmp_path / "not-exist.md")]) == 2
    assert "错误" in capsys.readouterr().err


def test_invalid_format_returns_2(tmp_path: Path) -> None:
    file = tmp_path / "clean.md"
    _write(file, "# T\n")
    with pytest.raises(SystemExit) as exc:
        main(["check", str(file), "--format", "yaml"])
    assert exc.value.code == 2


def test_negative_threshold_returns_2(tmp_path: Path) -> None:
    file = tmp_path / "clean.md"
    _write(file, "# T\n")
    with pytest.raises(SystemExit) as exc:
        main(["check", str(file), "--max-paragraph-length=-1"])
    assert exc.value.code == 2


def test_json_output_fields(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    file = tmp_path / "bad.md"
    _write(file, "# Title\n\n[]()\n")
    assert main(["check", str(file), "--format", "json"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert len(data) == 1
    assert {"file", "line", "rule", "message"} <= set(data[0])
    assert data[0]["rule"] == "empty-link"


def test_threshold_configurable(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    file = tmp_path / "long.md"
    _write(file, "# T\n\n" + "长" * 600 + "\n")
    assert main(["check", str(file)]) == 1
    capsys.readouterr()
    assert main(["check", str(file), "--max-paragraph-length", "1000"]) == 0
    assert "未发现问题" in capsys.readouterr().out


def test_text_output_has_file_line_rule_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    file = tmp_path / "bad.md"
    _write(file, "# Title\n\n[missing](missing.md)\n")
    assert main(["check", str(file)]) == 1
    output = capsys.readouterr().out
    assert f"{file}:3: [broken-link]" in output
    assert "相对链接指向的文件不存在" in output


def test_python_m_entrypoint(tmp_path: Path) -> None:
    import subprocess
    import sys

    file = tmp_path / "bad.md"
    _write(file, "# Title\n\n[]()\n")
    proc = subprocess.run(
        [sys.executable, "-m", "md_report_checker", "check", str(file)],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1
    assert "[empty-link]" in proc.stdout
