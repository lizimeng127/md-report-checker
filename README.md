# md-report-checker

一个 Markdown 文档质量检查 CLI，扫描单个 `.md` 文件或目录，按规则检查常见问题并输出文本 / JSON 报告，可作为本地文档自查或 CI 质量门禁。

## 背景与目标

Markdown 是 README、文档、笔记的常用格式，但空链接、断链、缺少标题、重复标题、过长段落等问题容易积累且人工排查繁琐。本项目提供命令行检查工具，帮助写作者和开发者在提交前自动发现这些问题，并输出机器可读的报告，便于集成到持续集成流程。

## 功能说明

`check` 子命令扫描 `.md` 文件或目录（目录递归），检查以下 5 条规则：

- **空链接**：`[]()` 或 `[text]()` 这类空目标链接；
- **相对链接指向的文件不存在**：忽略 `http://`、`https://`、`mailto:`、`#` 锚点及协议相对 `//` 链接；
- **缺失 H1 标题**：文档没有 `#` 开头的一级标题；
- **重复标题**：相同文本的标题出现多次；
- **过长段落**：连续非空行段落超过阈值，默认 500 字符，可通过 `--max-paragraph-length` 配置。

设计细节：

- 围栏代码块（```）内的链接、标题、长段落不误报；
- 图片语法 `![]()` 不被当作链接；
- 相对链接检查会去掉 title、锚点、查询串并做 URL 解码后再判断本地文件是否存在。

典型使用场景：

- 写作者在提交文档前本地检查 Markdown 规范；
- 项目维护者在 CI 中检查 README / 文档；
- 批量扫描仓库内所有 `.md` 文件并输出 JSON 报告供后续处理。

## 安装与运行

### 环境要求

- Python 3.11+
- [uv](https://docs.astral.sh/uv/)（用于依赖与环境管理）

### 安装

```bash
uv sync
```

该命令会按 `pyproject.toml` 和 `uv.lock` 创建虚拟环境并安装开发依赖；如需以命令行工具方式调用，也可使用 `uv run md-report-checker check <path>`。

### 运行命令

```bash
uv run python -m md_report_checker check <path> [--format text|json] [--max-paragraph-length N]
```

- `path`：单个 `.md` 文件或目录（目录递归扫描 `.md`）；
- `--format`：`text`（默认）或 `json`；
- `--max-paragraph-length`：过长段落阈值，默认 500。

退出码：`0` 无问题、`1` 发现问题、`2` 路径不存在或参数错误（便于 CI 判断是否通过）。

## 使用示例

仓库内 `examples/` 提供了两个示例文件：`examples/bad.md`（含缺失 H1、空链接、断链、重复标题）和 `examples/good.md`（符合规范）。

文本输出：

```bash
uv run python -m md_report_checker check examples --format text
```

```text
examples\bad.md:1: [missing-h1] 文档缺少 H1 一级标题（# 标题）
examples\bad.md:3: [empty-link] 空链接：链接目标为空（[empty]()）
examples\bad.md:5: [broken-link] 相对链接指向的文件不存在：./not-exist.md
examples\bad.md:7: [duplicate-heading] 重复标题：'No H1'（首次出现在第 1 行）
共发现 4 个问题。
```

JSON 输出：

```bash
uv run python -m md_report_checker check examples --format json
```

```json
[
  {
    "file": "examples\\bad.md",
    "line": 1,
    "rule": "missing-h1",
    "message": "文档缺少 H1 一级标题（# 标题）"
  },
  {
    "file": "examples\\bad.md",
    "line": 3,
    "rule": "empty-link",
    "message": "空链接：链接目标为空（[empty]()）"
  },
  {
    "file": "examples\\bad.md",
    "line": 5,
    "rule": "broken-link",
    "message": "相对链接指向的文件不存在：./not-exist.md"
  },
  {
    "file": "examples\\bad.md",
    "line": 7,
    "rule": "duplicate-heading",
    "message": "重复标题：'No H1'（首次出现在第 1 行）"
  }
]
```

检查合规文档或调高段落阈值：

```bash
uv run python -m md_report_checker check examples/good.md --format text
# 未发现问题。

uv run python -m md_report_checker check examples --max-paragraph-length 10000
```

## 开发与测试

自动化测试使用 `pytest` + `pytest-cov`，全部测试用 `tmp_path` 创建临时文件，不依赖外部目录和网络：

```bash
uv run pytest --cov=md_report_checker --cov-branch --cov-report=term-missing
```

代码质量检查：

```bash
uv run ruff check .
uv run ruff format --check .
uv run pre-commit run --all-files
```

项目结构：

```text
src/md_report_checker/
├── rules.py       # 5 条规则 + Issue 数据结构 + 围栏代码块排除
├── checker.py     # 单文件 / 目录递归扫描 .md
├── report.py      # 文本 / JSON 报告输出
├── cli.py         # argparse 入口与退出码
├── __main__.py    # python -m md_report_checker 入口
└── __init__.py
tests/             # pytest 测试
examples/          # 使用示例（bad.md / good.md）
```

## 许可证

MIT，详见 [LICENSE](LICENSE)。
