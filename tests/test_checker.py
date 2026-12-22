"""扫描与汇总测试：单文件、目录递归、非 .md 处理、异常路径。"""

from __future__ import annotations

from pathlib import Path

import pytest

from md_report_checker.checker import check_path, collect_markdown_files


def _write(path: Path, text: str = "# T\n\n[]()\n") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_single_file(tmp_path: Path) -> None:
    file = tmp_path / "a.md"
    _write(file)
    issues = check_path(file)
    assert any(item.rule == "empty-link" for item in issues)
    assert all(item.file == str(file) for item in issues)


def test_directory_recursive_scan(tmp_path: Path) -> None:
    _write(tmp_path / "root.md")
    _write(tmp_path / "sub" / "nested.md")
    _write(tmp_path / "sub" / "deep" / "deep.md")
    issues = check_path(tmp_path)
    files = {item.file for item in issues}
    assert str(tmp_path / "root.md") in files
    assert str(tmp_path / "sub" / "nested.md") in files
    assert str(tmp_path / "sub" / "deep" / "deep.md") in files


def test_non_markdown_files_ignored_in_directory(tmp_path: Path) -> None:
    _write(tmp_path / "a.md")
    _write(tmp_path / "note.txt")
    _write(tmp_path / "data.json")
    issues = check_path(tmp_path)
    assert not any(item.file.endswith((".txt", ".json")) for item in issues)


def test_non_markdown_single_file_raises(tmp_path: Path) -> None:
    file = tmp_path / "note.txt"
    _write(file)
    with pytest.raises(ValueError):
        check_path(file)


def test_missing_path_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        check_path(tmp_path / "not-exist.md")


def test_collect_markdown_files_sorted(tmp_path: Path) -> None:
    _write(tmp_path / "b.md")
    _write(tmp_path / "a.md")
    files = collect_markdown_files(tmp_path)
    assert [file.name for file in files] == ["a.md", "b.md"]
