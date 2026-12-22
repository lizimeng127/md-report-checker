"""报告输出测试：文本与 JSON 格式字段完整。"""

from __future__ import annotations

import json

from md_report_checker.report import format_json, format_text
from md_report_checker.rules import Issue


def _issue() -> Issue:
    return Issue(
        file="docs/a.md", line=12, rule="empty-link", message="空链接：链接目标为空"
    )


def test_format_text_contains_all_fields() -> None:
    output = format_text([_issue()])
    assert "docs/a.md:12: [empty-link] 空链接：链接目标为空" in output


def test_format_text_multiple_issues_summary() -> None:
    issues = [_issue(), Issue("docs/b.md", 3, "missing-h1", "文档缺少 H1")]
    output = format_text(issues)
    assert "共发现 2 个问题。" in output


def test_format_text_no_issues() -> None:
    assert format_text([]) == "未发现问题。"


def test_format_json_fields() -> None:
    data = json.loads(format_json([_issue()]))
    assert isinstance(data, list)
    assert len(data) == 1
    assert data[0] == {
        "file": "docs/a.md",
        "line": 12,
        "rule": "empty-link",
        "message": "空链接：链接目标为空",
    }


def test_format_json_empty() -> None:
    assert json.loads(format_json([])) == []


def test_format_json_keeps_unicode() -> None:
    assert "空链接" in format_json([_issue()])
