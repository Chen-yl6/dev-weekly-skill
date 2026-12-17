"""Read local history without emitting authors, diffs or raw session bodies."""

import json
import re
import subprocess
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path


@dataclass(frozen=True)
class Change:
    sha: str
    day: date
    subject: str
    files: int
    added: int
    removed: int


def clean(value):
    text = " ".join(value.split())
    if re.search(
        r"(?i)(password|passwd|secret|api[_ -]?key|token|bearer|private key|authorization|密钥|密码|凭据|sk-\w{8}|gh[pousr]_|github_pat_|://\S+@)",
        text,
    ):
        return "已隐藏敏感记录"
    text = re.sub(
        r"[\w.+-]+@[\w.-]+|https?://\S+|(?:[A-Za-z]:[\\/]|\\\\|/)\S+|(?<!\d)\d{7,}(?!\d)|[\w-]{32,}",
        "…",
        text,
    )
    return text[:160]


def period(kind, start=None, end=None, today=None):
    now = today or date.today()
    if start or end:
        if not start or not end or start > end:
            raise ValueError("请同时指定起止日期，结束日不能早于开始日")
        return start, end, "阶段总结"
    if kind == "day":
        return now, now, "开发日报"
    return now - timedelta(days=now.weekday() if kind == "week" else 6), now, "开发周报"


def git(repo, *args):
    try:
        return subprocess.run(
            ["git", "--no-pager", "-C", str(repo), "-c", "log.showSignature=false", *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=45,
        ).stdout.decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError):
        raise ValueError("无法读取 Git 历史，请检查 Git 安装、目录及访问权限") from None


def history(repo, start, end, author=None):
    if git(repo, "rev-parse", "--is-inside-work-tree").strip() != "true":
        raise ValueError("需要 Git 工作区")
    if not git(repo, "rev-parse", "--revs-only", "HEAD").strip():
        return []
    # Filtering after reading avoids Git's committer-date cutoffs on rebases.
    data = git(
        repo,
        "log",
        "--no-merges",
        "--no-ext-diff",
        "--no-textconv",
        "--no-renames",
        "--format=%x00%H%x00%at%x00%an%x00%ae%x00%s%x00",
        "--numstat",
        "-z",
        "HEAD",
        "--",
    )
    changes = []
    for block in re.split(r"\0(?=[0-9a-f]{40,64}\0\d+\0)", data):
        fields = block.strip("\0").split("\0")
        if len(fields) < 5:
            continue
        sha, stamp, name, email, subject, *stats = fields
        day = datetime.fromtimestamp(int(stamp)).date()
        if (
            not start <= day <= end
            or author
            and author.casefold() not in (name.casefold(), email.casefold())
        ):
            continue
        rows = [s.lstrip("\n").split("\t", 2) for s in stats if s.count("\t") >= 2]
        added, removed = (sum(int(row[i]) for row in rows if row[i].isdigit()) for i in (0, 1))
        changes.append(Change(sha[:9], day, clean(subject), len(rows), added, removed))
    return changes


def collect(repos, start, end, author=None):
    result = {}
    seen = set()
    for folder in repos:
        root = Path(git(folder, "rev-parse", "--show-toplevel").strip()).resolve()
        if root in seen:
            continue
        seen.add(root)
        label = clean(root.name)
        alias = label
        n = 1
        while alias in result:
            n += 1
            alias = f"{label} ({n})"
        result[alias] = history(root, start, end, author)
    return result


def user_request(payload):
    """Only explicit user events. Raw response items may include host instructions."""
    match payload:
        case {"type": "user_message", "message": str(message)}:
            return message
        case {"type": "item_completed", "item": {"type": "UserMessage", "content": list(parts)}}:
            for part in parts:
                match part:
                    case {"type": "text", "text": str(text)} if text.strip():
                        return text
    return ""


def session_notes(path, start, end):
    notes = []
    try:
        with path.open(encoding="utf-8-sig") as stream:
            for line in stream:
                try:
                    event = json.loads(line)
                    if event["type"] != "event_msg":
                        continue
                    day = datetime.fromisoformat(event["timestamp"]).astimezone().date()
                    message = user_request(event["payload"])
                    if start <= day <= end and message.strip():
                        notes.append(clean(message.strip().splitlines()[0])[:90])
                except (ValueError, KeyError, TypeError, OverflowError):
                    continue
    except (OSError, UnicodeError):
        return [], "会话不可用，已跳过"
    return list(dict.fromkeys(notes))[:20], ""
