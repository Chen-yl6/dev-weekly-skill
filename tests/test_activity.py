import json
import os
import subprocess
from datetime import date

import pytest

from scripts.activity import clean, collect, period, session_notes

DAY = date(2026, 4, 8)


def make_repo(path):
    path.mkdir()

    def run(*args, who="Alex", day="08"):
        env = dict(
            os.environ,
            GIT_AUTHOR_NAME=who,
            GIT_COMMITTER_NAME=who,
            GIT_AUTHOR_EMAIL=who + "@example.invalid",
            GIT_COMMITTER_EMAIL=who + "@example.invalid",
            GIT_AUTHOR_DATE=f"2026-04-{day}T12:00:00",
            GIT_COMMITTER_DATE=f"2026-04-{day}T12:00:00",
        )
        subprocess.run(
            ["git", "-C", str(path), "-c", "commit.gpgsign=false", *args], check=True, env=env
        )

    run("init", "-b", "main")
    assert collect([path], DAY, DAY) == {path.name: []}
    for i, (who, day) in enumerate([("Alex", "07"), ("Kim", "08"), ("Alex", "08")]):
        (path / "demo.txt").write_text(f"{i}\n")
        run("add", ".")
        run("commit", "-m", f"feat: item {i}", who=who, day=day)
    return path


def test_history(tmp_path):
    one = make_repo(tmp_path / "one")
    two = make_repo(tmp_path / "two")
    assert len(collect([one], DAY, DAY)["one"]) == 2
    data = collect([one, two, one], DAY, DAY, "alex@example.invalid")
    assert list(data) == ["one", "two"]
    for (change,) in data.values():
        assert change.subject == "feat: item 2"
        assert (change.files, change.added, change.removed) == (1, 1, 1)
    assert len(collect([one], date(2026, 4, 7), DAY, "Alex")["one"]) == 2


def test_bounds(tmp_path):
    assert period("day", today=DAY)[:2] == (DAY, DAY)
    assert period("week", today=DAY)[0].day == 6
    assert period("last7", today=DAY)[0].day == 2
    with pytest.raises(ValueError):
        period("day", DAY, date(2025, 1, 1))
    with pytest.raises(ValueError):
        collect([tmp_path / "missing"], DAY, DAY)


def test_session(tmp_path):
    path = tmp_path / "events.jsonl"
    assert session_notes(path, DAY, DAY)[1]
    event = {
        "timestamp": "2026-04-08T12:00:00",
        "type": "event_msg",
        "payload": {"type": "user_message", "message": "TODO fix demo\nprivate"},
    }
    path.write_text(
        "bad\n" + json.dumps(event) + "\n" + json.dumps(event).replace("user_message", "tool")
    )
    assert session_notes(path, DAY, DAY) == (["TODO fix demo"], "")
    assert "hidden" not in clean("api_key=hidden")
    assert "@" not in clean("fix demo@example.invalid")


def test_completed_session_requests(tmp_path):
    path = tmp_path / "events.jsonl"

    def event(kind, text, day="08", event_type="event_msg"):
        item = {"type": kind, "content": [{"type": "text", "text": text}]}
        return json.dumps(
            {
                "type": event_type,
                "timestamp": f"2026-04-{day}T12:00:00",
                "payload": {"type": "item_completed", "item": item},
            }
        )

    rows = [
        event("UserMessage", "Check tags\nsecond line"),
        event("UserMessage", "Check tags"),
        event("UserMessage", "Fix demo@example.invalid"),
        event("UserMessage", "other day", "07"),
        event("AgentMessage", "reply"),
        event("CommandExecution", "output"),
        event("UserMessage", "host context", event_type="response_item"),
        event("UserMessage", None),
    ]
    path.write_text("\n".join(rows), encoding="utf-8")
    assert session_notes(path, DAY, DAY) == (["Check tags", "Fix …"], "")


def test_hide_network_path():
    assert clean(r"fix: 更新 \\demo\share\log.txt") == "fix: 更新 …"
