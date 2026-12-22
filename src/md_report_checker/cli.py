"""argparse 命令行入口。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .checker import check_path
from .report import format_json, format_text

EXIT_OK = 0
EXIT_ISSUES = 1
EXIT_ERROR = 2


def build_parser() -> argparse.ArgumentParser:
    """构造命令行解析器。"""
    parser = argparse.ArgumentParser(
        prog="md-report-checker",
        description="Markdown 文档质量检查 CLI",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    check = subparsers.add_parser("check", help="检查 Markdown 文件或目录")
    check.add_argument("path", help="单个 .md 文件或目录（目录递归扫描 .md）")
    check.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="输出格式，默认 text",
    )
    check.add_argument(
        "--max-paragraph-length",
        type=int,
        default=500,
        metavar="N",
        help="段落长度阈值（字符），默认 500",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """程序入口：返回进程退出码。"""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.max_paragraph_length <= 0:
        parser.error("--max-paragraph-length 必须为正整数")  # argparse 以退出码 2 结束

    try:
        issues = check_path(Path(args.path), args.max_paragraph_length)
    except (FileNotFoundError, ValueError, OSError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return EXIT_ERROR

    output = format_json(issues) if args.format == "json" else format_text(issues)
    print(output)
    return EXIT_ISSUES if issues else EXIT_OK
