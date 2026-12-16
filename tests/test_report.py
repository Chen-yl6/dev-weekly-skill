from string import Template

import pytest
from test_activity import DAY, make_repo

from scripts.activity import Change
from scripts.report import classify, main, render, webpage


@pytest.mark.parametrize(
    "text,kind",
    [
        ("feat(api): hook", "新功能"),
        ("fix: bad", "修复"),
        ("refactor: go", "重构"),
        ("优化查询", "优化"),
        ("docs: x", "文档"),
        ("test: y", "测试"),
        ("WIP: x", "待核实"),
    ],
)
def test_category(text, kind):
    assert classify(text) == kind


def test_group():
    row = Change("abc", DAY, "feat: <script>", 1, 2, 3)
    report = render({"A": [row, row]}, DAY, DAY, "日报", ["未做"], Template("$projects\n$pending"))
    assert report.count("feat") == 1 and report.count("abc") == 2
    assert "<script>" not in webpage(report)


def test_export(tmp_path):
    repo = make_repo(tmp_path / "demo")
    out = tmp_path / "out"
    args = [
        str(repo),
        "--start",
        "2026-04-07",
        "--end",
        "2026-04-08",
        "--format",
        "both",
        "--out",
        str(out),
        "--session",
        "missing.jsonl",
    ]
    main(args)
    main(args)
    assert len(list(out.iterdir())) == 4
    for path in out.iterdir():
        assert "item 2" in path.read_text(encoding="utf-8")
