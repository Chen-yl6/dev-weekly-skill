"""Generate evidence summaries locally."""

import argparse
import html
import re
import sys
from datetime import date
from pathlib import Path
from string import Template

if __package__:
    from .activity import collect, period, session_notes
else:
    from activity import collect, period, session_notes

DEFAULT = Path(__file__).resolve().parents[1] / "templates/default.md"
KINDS = {
    "feat": "新功能",
    "fix": "修复",
    "refactor": "重构",
    "perf": "优化",
    "test": "测试",
    "docs": "文档",
}
KEYWORDS = {
    "新功能": "新增|实现|add",
    "修复": "修复|修正|fix",
    "重构": "重构|refactor",
    "优化": "优化|optimize",
    "测试": "测试|tests?",
    "文档": "文档|readme|docs?",
}


def classify(subject):
    lowered = subject.lower()
    if re.search(r"^(wip|todo|待办|未完成)\b|尚未完成|进行中", lowered):
        return "待核实"
    prefix = re.match(r"^(\w+)(?:\([^)]+\))?!?[:：]", lowered)
    if prefix and prefix[1] in KINDS:
        return KINDS[prefix[1]]
    return next(
        (kind for kind, pattern in KEYWORDS.items() if re.match(pattern, lowered)), "其他变更"
    )


def literal(text):
    return re.sub(r"[\\\x60*_\[\]<>!|]", lambda match: "\\" + match[0], text)


def render(projects, start, end, title, notes, template):
    body = []
    pending = []
    for project, changes in projects.items():
        label = literal(project)
        files = sum(c.files for c in changes)
        added = sum(c.added for c in changes)
        removed = sum(c.removed for c in changes)
        body.extend(
            [
                f"## {label}",
                "",
                f"{len(changes)} 条非合并提交，文件变更共 {files} 次，新增 {added} 行，删除 {removed} 行。",
                "",
            ]
        )
        groups = {}
        for item in changes:
            kind = classify(item.subject)
            groups.setdefault(kind, {}).setdefault(item.subject.casefold(), []).append(item)
        for kind, items in groups.items():
            if kind != "待核实":
                body.append(f"### {kind}\n")
            for rows in items.values():
                ids = "、".join(f"{r.day:%m-%d} {r.sha}" for r in rows)
                subject = literal(rows[0].subject)
                if kind == "待核实":
                    pending.append(f"- {label} · {subject}（{ids}）")
                else:
                    body.append(f"- {subject}（{ids}）")
            body.append("")
    pending.extend("- 会话请求 · " + literal(note) for note in dict.fromkeys(notes))
    return (
        template.substitute(
            title=title,
            start=start,
            end=end,
            projects="\n".join(body).strip(),
            pending="\n".join(pending) or "没有明确的未完成线索，实际状态仍需确认。",
        ).strip()
        + "\n"
    )


def webpage(markdown):
    lines = []
    for line in markdown.splitlines():
        if not line.strip():
            continue
        tag = "p"
        for prefix, heading in [("# ", "h1"), ("## ", "h2"), ("### ", "h3"), ("- ", "div")]:
            if line.startswith(prefix):
                tag = heading
                line = ("• " if tag == "div" else "") + line[len(prefix) :]
                break
        value = html.escape(re.sub(r"\\(.)", r"\1", line))
        lines.append(f"<{tag}>{value}</{tag}>")
    return (
        """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>DevWeekly</title>
<style>body{margin:0;background:#f4f6f9;color:#172c42;font:16px/1.7 system-ui}
main{max-width:740px;margin:4vw auto;padding:5vw;background:white;border-top:6px solid #087568;overflow-wrap:anywhere}
h1{margin:0;font-size:2rem}h2{border-top:1px solid #dae4e9;padding-top:1em;margin-top:1.6em}
h3{color:#087568;font-size:1rem;margin-bottom:.4em}p{color:#4a6172}div{margin:.4em 0}
@media print{main{padding:0}h2,h3{break-after:avoid}}</style><main>"""
        + "\n".join(lines)
        + "</main></html>\n"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description="从本地 Git 生成可追溯的中文开发报告")
    parser.add_argument("repos", nargs="+", type=Path)
    parser.add_argument("--period", choices=["day", "week", "last7"], default="week")
    parser.add_argument("--start", type=date.fromisoformat)
    parser.add_argument("--end", type=date.fromisoformat)
    parser.add_argument("--author")
    parser.add_argument(
        "--session", type=Path, action="append", default=[], help="仅指定已获授权的 Codex JSONL"
    )
    parser.add_argument("--template", type=Path, default=DEFAULT)
    parser.add_argument("--format", choices=["md", "html", "both"], default="md")
    parser.add_argument("--out", type=Path, default=Path("reports"))
    args = parser.parse_args(argv)
    try:
        start, end, title = period(args.period, args.start, args.end)
        projects = collect(args.repos, start, end, args.author)
        notes = []
        for path in args.session:
            items, warning = session_notes(path, start, end)
            if warning:
                print(warning)
            notes.extend(items)
        template = Template(args.template.read_text(encoding="utf-8-sig"))
        scope = "指定作者" if args.author else "全部作者"
        md = render(projects, start, end, f"{title} · {scope}", notes, template)
        args.out.mkdir(parents=True, exist_ok=True)
        formats = ["md", "html"] if args.format == "both" else [args.format]
        for ext in formats:
            base = f"{title}-{start}-{end}"
            for i in range(1000):
                target = args.out / f"{base}{'-' + str(i) if i else ''}.{ext}"
                try:
                    with target.open("x", encoding="utf-8") as output:
                        output.write(md if ext == "md" else webpage(md))
                    print(target)
                    break
                except FileExistsError:
                    continue
            else:
                raise ValueError("同名报告过多，请更换输出目录")
    except (ValueError, OSError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
