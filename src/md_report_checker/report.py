"""文本 / JSON 报告输出。"""

from __future__ import annotations

import json

from .rules import Issue


def format_text(issues: list[Issue]) -> str:
    """生成人读文本报告：每行包含文件、行号、规则名、说明。"""
    if not issues:
        return "未发现问题。"
    lines = [
        f"{item.file}:{item.line}: [{item.rule}] {item.message}" for item in issues
    ]
    lines.append(f"共发现 {len(issues)} 个问题。")
    return "\n".join(lines)


def format_json(issues: list[Issue]) -> str:
    """生成 JSON 数组报告，每项包含 file / line / rule / message。"""
    return json.dumps(
        [
            {
                "file": item.file,
                "line": item.line,
                "rule": item.rule,
                "message": item.message,
            }
            for item in issues
        ],
        ensure_ascii=False,
        indent=2,
    )
