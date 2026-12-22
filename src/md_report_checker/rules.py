"""Markdown 规则检查函数集合。

每条规则接收文档文本与来源路径，返回 Issue 列表。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

# 内联链接：[text](target)。负向后顾排除图片语法 ![alt](target)。
LINK_RE = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)]*)\)")
# ATX 标题：行首最多 3 个空格，1~6 个 # 后跟空白；尾部带空白的 # 视为闭合标记。
HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)(?:\s+#+\s*)?$")
# 围栏代码块起止标记。
FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")

# 非本地文件、无需校验存在性的链接目标前缀。
IGNORED_TARGET_PREFIXES = ("http://", "https://", "mailto:", "#", "//")


@dataclass(frozen=True)
class Issue:
    """单条检查结果：来源文件、行号、规则名、说明。"""

    file: str
    line: int
    rule: str
    message: str


def _fenced_code_lines(lines: list[str]) -> set[int]:
    """返回处于围栏代码块内的行号（1-based，含围栏标记行本身）。"""
    blocked: set[int] = set()
    fence_char = ""
    fence_len = 0
    in_fence = False

    for line_no, line in enumerate(lines, start=1):
        match = FENCE_RE.match(line)
        if match:
            marker = match.group(1)
            char, length = marker[0], len(marker)
            if not in_fence:
                in_fence, fence_char, fence_len = True, char, length
                blocked.add(line_no)
                continue
            if char == fence_char and length >= fence_len:
                in_fence = False
                blocked.add(line_no)
                continue
        if in_fence:
            blocked.add(line_no)

    return blocked


def check_empty_links(
    text: str, path: str, blocked_lines: set[int] | None = None
) -> list[Issue]:
    """规则：链接目标为空，如 []() 或 [text]()。"""
    issues: list[Issue] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        if blocked_lines and line_no in blocked_lines:
            continue
        for match in LINK_RE.finditer(line):
            if match.group(2).strip() == "":
                issues.append(
                    Issue(
                        file=path,
                        line=line_no,
                        rule="empty-link",
                        message=f"空链接：链接目标为空（{match.group(0)}）",
                    )
                )
    return issues


def check_broken_links(
    text: str, path: str, blocked_lines: set[int] | None = None
) -> list[Issue]:
    """规则：相对链接指向的本地文件不存在。

    忽略 http/https/mailto/协议相对(//)/纯锚点(#) 与空链接；
    支持目标后附 title，以及 file.md#anchor 形式的锚点。
    """
    issues: list[Issue] = []
    base_dir = Path(path).parent

    for line_no, line in enumerate(text.splitlines(), start=1):
        if blocked_lines and line_no in blocked_lines:
            continue
        for match in LINK_RE.finditer(line):
            raw_target = match.group(2).strip()
            if raw_target == "":
                continue  # 空链接交由 empty-link 规则处理

            # 去掉可选的 title：[text](file.md "标题")
            target = re.split(r"\s+", raw_target, maxsplit=1)[0]
            if target.lower().startswith(IGNORED_TARGET_PREFIXES):
                continue

            # 去掉锚点与查询串，并还原 URL 编码。
            target = unquote(target).split("#", 1)[0].split("?", 1)[0].strip()
            if not target or target.lower().startswith(IGNORED_TARGET_PREFIXES):
                continue

            if not (base_dir / target).exists():
                issues.append(
                    Issue(
                        file=path,
                        line=line_no,
                        rule="broken-link",
                        message=f"相对链接指向的文件不存在：{target}",
                    )
                )
    return issues


def check_missing_h1(
    text: str, path: str, blocked_lines: set[int] | None = None
) -> list[Issue]:
    """规则：文档缺少一级标题（# 开头）。"""
    for line_no, line in enumerate(text.splitlines(), start=1):
        if blocked_lines and line_no in blocked_lines:
            continue
        match = HEADING_RE.match(line)
        if match and len(match.group(1)) == 1:
            return []
    return [
        Issue(
            file=path,
            line=1,
            rule="missing-h1",
            message="文档缺少 H1 一级标题（# 标题）",
        )
    ]


def check_duplicate_headings(
    text: str, path: str, blocked_lines: set[int] | None = None
) -> list[Issue]:
    """规则：相同文本的标题出现多次（从第二次起报告）。"""
    issues: list[Issue] = []
    first_seen: dict[str, int] = {}

    for line_no, line in enumerate(text.splitlines(), start=1):
        if blocked_lines and line_no in blocked_lines:
            continue
        match = HEADING_RE.match(line)
        if not match:
            continue
        title = match.group(2).strip()
        if not title:
            continue
        if title in first_seen:
            issues.append(
                Issue(
                    file=path,
                    line=line_no,
                    rule="duplicate-heading",
                    message=f"重复标题：{title!r}（首次出现在第 {first_seen[title]} 行）",
                )
            )
        else:
            first_seen[title] = line_no

    return issues


def check_long_paragraphs(
    text: str,
    path: str,
    max_length: int = 500,
    blocked_lines: set[int] | None = None,
) -> list[Issue]:
    """规则：连续非空行组成的段落超过长度阈值（按字符数计）。"""
    issues: list[Issue] = []
    paragraph: list[str] = []
    start_line = 0

    def flush() -> None:
        if not paragraph:
            return
        length = len("".join(paragraph))
        if length > max_length:
            issues.append(
                Issue(
                    file=path,
                    line=start_line,
                    rule="long-paragraph",
                    message=f"段落过长：{length} 字符，超过阈值 {max_length}",
                )
            )
        paragraph.clear()

    for line_no, line in enumerate(text.splitlines(), start=1):
        in_code = bool(blocked_lines and line_no in blocked_lines)
        if in_code or line.strip() == "":
            flush()
            continue
        if not paragraph:
            start_line = line_no
        paragraph.append(line.strip())

    flush()
    return issues


def check_document(
    text: str, path: str, max_paragraph_length: int = 500
) -> list[Issue]:
    """对单个文档运行全部规则，返回按行号、规则名排序的问题列表。"""
    lines = text.splitlines()
    blocked_lines = _fenced_code_lines(lines)

    issues: list[Issue] = []
    issues.extend(check_empty_links(text, path, blocked_lines))
    issues.extend(check_broken_links(text, path, blocked_lines))
    issues.extend(check_missing_h1(text, path, blocked_lines))
    issues.extend(check_duplicate_headings(text, path, blocked_lines))
    issues.extend(
        check_long_paragraphs(text, path, max_paragraph_length, blocked_lines)
    )
    issues.sort(key=lambda item: (item.line, item.rule))
    return issues
