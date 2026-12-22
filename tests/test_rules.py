"""规则检查测试：5 条规则命中、代码块排除、图片与链接忽略逻辑。"""

from __future__ import annotations

from pathlib import Path

from md_report_checker.rules import check_document


def test_empty_link_detected(tmp_path: Path) -> None:
    path = tmp_path / "empty.md"
    path.write_text("# Title\n\n[]() 和 [text]()\n", encoding="utf-8")
    issues = check_document(path.read_text(encoding="utf-8"), str(path))
    empty = [item for item in issues if item.rule == "empty-link"]
    assert len(empty) == 2
    assert all(item.line == 3 for item in empty)


def test_broken_link_detected(tmp_path: Path) -> None:
    path = tmp_path / "broken.md"
    path.write_text("# Title\n\n[missing](missing.md)\n", encoding="utf-8")
    issues = check_document(path.read_text(encoding="utf-8"), str(path))
    broken = [item for item in issues if item.rule == "broken-link"]
    assert len(broken) == 1
    assert broken[0].line == 3
    assert "missing.md" in broken[0].message


def test_missing_h1_detected(tmp_path: Path) -> None:
    path = tmp_path / "noh1.md"
    path.write_text("## H2\n\n正文\n", encoding="utf-8")
    issues = check_document(path.read_text(encoding="utf-8"), str(path))
    missing = [item for item in issues if item.rule == "missing-h1"]
    assert len(missing) == 1
    assert missing[0].line == 1


def test_duplicate_heading_detected(tmp_path: Path) -> None:
    path = tmp_path / "dup.md"
    path.write_text("# Title\n\n## Title\n\n### Other\n", encoding="utf-8")
    issues = check_document(path.read_text(encoding="utf-8"), str(path))
    duplicate = [item for item in issues if item.rule == "duplicate-heading"]
    assert len(duplicate) == 1
    assert duplicate[0].line == 3
    assert "Title" in duplicate[0].message


def test_long_paragraph_detected_and_configurable(tmp_path: Path) -> None:
    path = tmp_path / "long.md"
    path.write_text("# Title\n\n" + "长" * 600 + "\n", encoding="utf-8")
    text = path.read_text(encoding="utf-8")

    default = [i for i in check_document(text, str(path)) if i.rule == "long-paragraph"]
    assert len(default) == 1
    assert default[0].line == 3

    relaxed = check_document(text, str(path), max_paragraph_length=1000)
    assert not [i for i in relaxed if i.rule == "long-paragraph"]


def test_fenced_code_block_not_false_positive(tmp_path: Path) -> None:
    path = tmp_path / "code.md"
    content = (
        "# Title\n\n"
        "```markdown\n"
        "[]()\n"
        "## Title\n"
        + "长" * 600
        + "\n```\n"
    )
    path.write_text(content, encoding="utf-8")
    issues = check_document(content, str(path))
    assert not [
        i for i in issues
        if i.rule in {"empty-link", "duplicate-heading", "long-paragraph"}
    ]


def test_h1_inside_code_block_does_not_count(tmp_path: Path) -> None:
    path = tmp_path / "codeh1.md"
    content = "```markdown\n# Fake H1\n```\n\n正文\n"
    path.write_text(content, encoding="utf-8")
    issues = check_document(content, str(path))
    assert [i.rule for i in issues].count("missing-h1") == 1


def test_image_syntax_not_treated_as_link(tmp_path: Path) -> None:
    path = tmp_path / "image.md"
    path.write_text("# Title\n\n![]() 和 ![alt](missing.png)\n", encoding="utf-8")
    issues = check_document(path.read_text(encoding="utf-8"), str(path))
    assert not [i for i in issues if i.rule in {"empty-link", "broken-link"}]


def test_ignored_link_targets(tmp_path: Path) -> None:
    path = tmp_path / "ignored.md"
    content = (
        "# Title\n\n"
        "[a](http://example.com) [b](https://example.com) "
        "[c](mailto:a@example.com) [d](#anchor) [e](//cdn.example.com/x) [f]()\n"
    )
    path.write_text(content, encoding="utf-8")
    issues = check_document(content, str(path))
    assert not [i for i in issues if i.rule == "broken-link"]
    assert [i.rule for i in issues].count("empty-link") == 1


def test_target_with_anchor_and_title_ok(tmp_path: Path) -> None:
    (tmp_path / "target.md").write_text("# T\n", encoding="utf-8")
    path = tmp_path / "link.md"
    content = '# Title\n\n[ok](target.md#section "标题")\n'
    path.write_text(content, encoding="utf-8")
    issues = check_document(content, str(path))
    assert not [i for i in issues if i.rule == "broken-link"]


def test_clean_document_has_no_issues(tmp_path: Path) -> None:
    path = tmp_path / "clean.md"
    path.write_text("# Title\n\n正常正文。\n", encoding="utf-8")
    assert check_document(path.read_text(encoding="utf-8"), str(path)) == []
