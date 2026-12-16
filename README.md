# DevWeekly

把本地 Git 记录整理成带提交依据的中文日报、周报和阶段总结。适合下班前回顾个人变更、汇总多个项目或准备周会。Codex Skill 负责理解时间范围和归纳进展，Python 脚本生成可复核的文件。无需额外 API Key。

[模拟周报](examples/demo.md) · [单文件 HTML](examples/demo.html) · [技能规则](SKILL.md)

## Windows 快速开始

安装 Git 和 uv，在 PowerShell 执行。如果当前终端还找不到已安装的 uv，可先执行 `$env:Path = "$HOME\.local\bin;$env:Path"`。

```powershell
git clone https://github.com/Chen-yl6/dev-weekly-skill.git
Set-Location dev-weekly-skill
uv sync --locked
uv run scripts/demo.py
uv run scripts/report.py . --period week --format both
uv run pytest -q
.\install.ps1
```

安装脚本仅复制 Skill、采集和报告脚本、模板及许可证到 CODEX_HOME 下的 skills/dev-weekly，缺省为 ~/.codex/skills/dev-weekly，遇到已有安装会停止。也可手动复制上述文件，保留子目录。新开 Codex 会话，进入目标 Git 仓库，输入“帮我生成本周开发周报”或“$dev-weekly 总结我今天完成的开发任务”。多项目示例为“汇总 D:\work\api 和 D:\work\web 最近七天我的开发进展，导出 HTML”。

## 单独使用

```powershell
uv run scripts/report.py . --period day --author Chen-yl6
uv run scripts/report.py D:\work\api D:\work\web --period last7 --format both
uv run scripts/report.py . --start 2026-03-02 --end 2026-03-08 --out reports --template templates/default.md
```

- 默认当前周的周一至今天。日期范围包含两端，按本机时区换算 Git 作者时间。命令行省略 --author 会统计所有作者，指定时按完整姓名或邮箱匹配，忽略大小写。Skill 会优先确定个人身份。
- 默认在 reports 写 Markdown，同名文件自动编号。--format 可选 md、html、both。复制 [模板](templates/default.md) 可调整布局，用 $title、$start、$end、$projects、$pending 占位，字面美元符号写 $$。HTML 支持三级标题、短横列表和纯文本，内容会转义。
- 可选 --session 跟一个明确授权的 Codex JSONL 文件，可重复传入。只识别 event_msg 中的 user_message，提取日期范围内去重后的前 20 条请求首行，每条最多 90 字。缺失文件会提示，格式不匹配的行跳过。会话不按 Git 作者过滤。
- 默认不读取对话或源码正文。脚本不访问模型或外部平台。使用 Codex 归纳时，进入会话上下文的报告摘要会由宿主处理。敏感项目建议仅在本地运行脚本。常见密钥、邮箱、长号码、网址和路径会过滤，内部代号和人名可能保留，分享前请审阅输出。

## 统计口径与验证

[scripts/activity.py](scripts/activity.py) 读取 HEAD 可达的非合并提交与 numstat，跳过工作区改动。重复传入同一仓库只计一次。文件变更按提交累加，重命名按删除和新增处理，二进制只计文件。没有把行数换算成工作量。

[scripts/report.py](scripts/report.py) 识别 Conventional Commits 和部分中文前缀。同项目同类同标题合并，保留短哈希。WIP 和会话请求仅作线索。导出保留原始语言的脱敏标题，Codex 在对话中归纳相关事项。提交标题过于笼统时无法验证具体成果。大仓库会扫描全部历史，45 秒超时，可进一步按仓库增量缓存。

Windows、CPython 3.12、Git 实测。pytest 使用临时 Git 仓库覆盖日期、身份、聚合、缺失会话、双格式及重复导出。运行 `uv run ruff check .` 做静态检查。模拟示例由 scripts/demo.py 生成，运行该命令会刷新 examples/demo.*。

MIT 许可，见 [LICENSE](LICENSE)。运行时使用 Python 标准库和系统 Git，无捆绑二进制。开发工具 pytest、Ruff 均为 MIT，间接依赖以 uv.lock 和各发行包的许可为准。
