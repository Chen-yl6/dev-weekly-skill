"""Generate an offline illustration with invented commit labels."""

from datetime import date
from pathlib import Path
from string import Template

from activity import Change
from report import DEFAULT, render, webpage

if __name__ == "__main__":
    day = date(2026, 3, 4)
    sample = {
        "note-demo": [
            Change("demo001", day, "feat: 增加笔记按标签筛选", 3, 42, 8),
            Change("demo002", day, "test: 覆盖空标签", 1, 12, 0),
        ],
        "sync-demo": [
            Change("demo003", day, "fix: 忽略重复事件", 2, 9, 4),
            Change("demo004", day, "wip: 离线重试策略", 1, 6, 0),
        ],
    }
    md = render(
        sample,
        date(2026, 3, 2),
        day,
        "开发周报 · 模拟数据",
        [],
        Template(DEFAULT.read_text(encoding="utf-8")),
    )
    folder = Path("examples")
    folder.mkdir(exist_ok=True)
    for name, content in [("demo.md", md), ("demo.html", webpage(md))]:
        (folder / name).write_text(content, encoding="utf-8")
