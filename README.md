# DevWeekly

## 项目简介

一周内在几个仓库间切换，写周报时很容易遗漏小修复，也容易把还在试验的改动算作成果。DevWeekly 是一个 Codex Skill，用本地 Git 记录生成中文日报、周报或阶段总结。每个项目都保留可回查的提交依据，未完成事项单独列出。

## 功能展示

周报按项目和变更类型分组，每条记录都附上日期和提交短哈希。下图用测试数据展示 HTML 版的排版，待核实事项单独列在末尾。

![HTML 周报中的项目分组、提交记录和待核实事项](docs/images/html.jpg)

**真实周报示例**（2026 年 12 月 14 日至 17 日）

这次汇总了 `repo-reader` 的 11 条提交和 `dev-weekly-skill` 的 8 条提交，仅使用 Git 记录。

[阅读 Markdown 周报](examples/开发周报-2026-12-14-2026-12-17.md) · [查看 HTML 文件](examples/开发周报-2026-12-14-2026-12-17.html)（下载后可离线打开）

<details>
<summary>查看 Codex CLI 调用记录</summary>

两个仓库放在同一目录下，从 `dev-weekly-skill` 根目录执行。

```powershell
codex exec --ephemeral --sandbox workspace-write '用 DevWeekly 汇总 ../repo-reader 和当前仓库中 Chen-yl6 本周的 Git 提交，导出 Markdown 和 HTML 到 weekly 目录。只返回相对路径。'
```

```text
weekly/开发周报-2026-12-14-2026-12-17.md
weekly/开发周报-2026-12-14-2026-12-17.html
```

上方链接指向 `examples` 中的副本，内容与这次导出一致。

</details>

## 核心功能

- 汇总一个或多个本地 Git 仓库，按作者姓名、邮箱和本地日期过滤。
- 按项目和变更类型分组，合并同类同标题记录，保留日期与短哈希。
- 生成 Markdown 或可离线打开的单文件 HTML，支持自定义模板。
- 仅在明确授权后，从指定的 Codex JSONL 文件补充待核实线索。

## 快速开始

Windows PowerShell，需安装 Git 和 uv。项目默认使用 Python 3.12，运行脚本只依赖标准库和 Git。

```powershell
git clone https://github.com/Chen-yl6/dev-weekly-skill.git
Set-Location dev-weekly-skill
uv sync --locked
.\install.ps1
```

安装脚本将技能说明、报告与采集脚本、模板和许可证复制到 `$CODEX_HOME/skills/dev-weekly`，未设置时使用 `~/.codex/skills/dev-weekly`。遇到已有安装会停止，更新时请先核对本地修改，再同步上述文件和整个 `templates` 目录。

新开 Codex 会话，进入目标 Git 仓库，输入“帮我生成本周开发周报，导出 Markdown 和 HTML”。也可用 `$dev-weekly` 显式调用。无需额外的模型 API Key。

## 使用示例

**自然语言**　“汇总当前仓库和同级 api 仓库中 Demo 最近七天的进展，列出尚未完成的工作。”

**单独运行**　在本项目根目录执行。第二条命令需要将同级目录和作者换成实际值。

```powershell
uv run scripts/report.py . --period day
uv run scripts/report.py . ..\api --period last7 --author Demo --format both
uv run scripts/report.py . --start 2026-03-02 --end 2026-03-08 --template templates/default.md
```

没有合适的 Git 历史时，可运行 `uv run scripts/demo.py` 刷新[模拟 Markdown](examples/demo.md) 和 [HTML 文件](examples/demo.html)。这组固定样例与截图中的临时 Git 仓库是两套独立数据。

## 技术架构

```mermaid
flowchart TD
    A[自然语言请求] --> B[Codex 按 SKILL.md 确定仓库、时间和作者]
    B --> C[report.py]
    D[命令行参数] --> C
    C --> E[activity.py 读取本地 Git 历史和变更统计]
    C -->|明确授权指定文件| F[提取用户请求首行]
    E --> G[过滤、脱敏、分类与合并]
    F --> H[待核实线索]
    G --> I[填充 Markdown 模板]
    H --> I
    I -->|md 或 both| J[Markdown 文件]
    I -->|html 或 both| K[转义正文并套用 HTML 模板]
    K --> L[单文件 HTML]
```

脚本保留脱敏后的提交标题。Codex 在对话中归纳相关工作，脚本输出的文件保留原始依据。默认流程不需要扫描对话或上传源码，脚本本身不访问模型服务。

## 配置说明

| 选项 | 行为 |
| --- | --- |
| `--period` | `day` 为今天，默认 `week` 为本周一至今天，`last7` 为含今天的最近七天 |
| `--start` 与 `--end` | 同时指定 `YYYY-MM-DD`，包含两端，优先于预设周期 |
| `--author` | 按完整姓名或邮箱匹配，忽略大小写。脚本省略时统计全部作者，个人 Skill 请求优先确定本人身份 |
| `--format` 与 `--out` | 默认在 `reports` 写入 `md`，也可选 `html` 或 `both`。同名文件自动编号 |
| `--template` | UTF-8 模板，可用 `$title`、`$start`、`$end`、`$projects`、`$pending`，字面美元符号写成 `$$` |
| `--session` | 每次指定一个已授权的 JSONL 文件，可重复。缺失时提示并继续处理 Git |

会话只从日期匹配的 `event_msg` 读取用户请求首行，支持 `user_message` 和 `item_completed` 中的 `UserMessage`。忽略原始 `response_item`、助手回复和工具输出。每个文件最多保留 20 条去重记录，每条最多 90 字，不按 Git 作者筛选。默认不搜索会话目录。常见密钥、邮箱、长号码、网址和路径会过滤，无法保证识别所有内部信息。使用 Codex 时报告摘要可能进入宿主上下文，敏感项目建议仅在本机运行脚本并审阅输出。

## 项目目录

| 路径 | 职责 |
| --- | --- |
| [SKILL.md](SKILL.md) · [install.ps1](install.ps1) | 技能触发、执行规则和安装 |
| [scripts/activity.py](scripts/activity.py) | Git 采集、时间与身份过滤、会话线索 |
| [scripts/report.py](scripts/report.py) | 分类、合并和文件导出 |
| [templates/default.md](templates/default.md) · [report.html](templates/report.html) | Markdown 结构和 HTML 样式 |
| [scripts/demo.py](scripts/demo.py) · [examples](examples) | 离线模拟数据和示例报告 |
| [tests](tests) | 临时 Git 仓库与回归测试 |

## 测试说明

```powershell
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
```

- **自动化测试**用临时仓库执行真实 Git 命令，检查多仓库、日期、作者、去重、待办分类、模板、转义和重复导出。自动化用例使用合成 JSONL，覆盖两种用户事件和非用户事件过滤。
- **脚本验证**用安装版脚本处理演示仓库，核对 Markdown、HTML 和 Git 短哈希。另用新建的 Codex CLI 测试会话验证 `--session`，确认请求在两种格式的待核实部分各出现一次，日期范围外的请求被排除。
- **端到端验证**在 Windows 和 Python 3.12 下复现安装。在新的 Codex CLI 临时会话中用自然语言触发技能，生成的两份报告分别与同参数直接运行的结果逐字节一致。

## 已知限制

- 只统计当前 HEAD 可达的非合并提交，使用本地时区的作者日期。未提交改动、评审状态和部署结果不会自动纳入。
- 文件变更按提交累加，重命名按删除和新增处理，二进制只计文件。行数不能衡量工作量。
- 分类依赖提交标题。WIP、待办和会话请求不能证明任务已完成。大型仓库可能触发单次 Git 命令的 45 秒超时。
- HTML 支持三级标题、短横列表和纯文本，不支持完整 Markdown 语法。

## 开源协议

[MIT](LICENSE)。使用 Python 标准库和系统 Git，未捆绑其二进制文件。开发工具 pytest、Ruff 采用 MIT，其他依赖版本见 [uv.lock](uv.lock)，许可见各发行包。
