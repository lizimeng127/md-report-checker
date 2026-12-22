"""扫描 Markdown 文件/目录并汇总检查结果。"""

from __future__ import annotations

from pathlib import Path

from .rules import Issue, check_document


def collect_markdown_files(path: Path) -> list[Path]:
    """收集待检查的 .md 文件：单文件直接返回，目录递归扫描。"""
    if not path.exists():
        raise FileNotFoundError(f"路径不存在：{path}")

    if path.is_file():
        if path.suffix.lower() != ".md":
            raise ValueError(f"不是 Markdown 文件：{path}")
        return [path]

    if path.is_dir():
        return sorted(
            p for p in path.rglob("*") if p.is_file() and p.suffix.lower() == ".md"
        )

    raise ValueError(f"不支持的路径类型：{path}")


def check_path(path: Path, max_paragraph_length: int = 500) -> list[Issue]:
    """扫描单个 .md 文件或目录，返回全部问题。"""
    issues: list[Issue] = []
    for file in collect_markdown_files(path):
        text = file.read_text(encoding="utf-8")
        issues.extend(check_document(text, str(file), max_paragraph_length))
    return issues
